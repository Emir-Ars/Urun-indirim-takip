"""Satıcı portföyü ve uyarı uçları.

Yazma yalnız satıcı rolüyle (`SELLER_DATABASE_URL`) yapılır; adres tanımlı
değilse bu uçlar 503 döner, salt okunur uçlar etkilenmez. Kayıtlar alış
maliyeti içerdiği için okuma da yalnız yerel adresten kabul edilir.
"""

from dataclasses import replace
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from starlette.responses import JSONResponse, Response

from app.api.portfolio_schemas import (
    AlertStatus,
    SellerAlertResponse,
    SellerAlertsResponse,
    SellerAlertUpdate,
    SellerListingCreate,
    SellerListingResponse,
    SellerListingsResponse,
    SellerListingUpdate,
)
from app.api.routers.deps import (
    APIProblem,
    ExpectedVersion,
    invalid_request,
    problem_responses,
    require_local_origin,
    seller_connection,
)
from app.database import seller_store as store
from app.seller.pricing import resolve_tariff

TAG = "Satıcı Portföyü"
LISTINGS_PATH = "/api/v1/seller/listings"

router = APIRouter(
    tags=[TAG],
    dependencies=[Depends(require_local_origin)],
    responses=problem_responses(403),
)

RecordId = Annotated[int, Path(ge=1, lt=2**63, description="Kayıt numarası")]


def _check_tariff(terms: store.ListingTerms) -> None:
    """Fiyat önerisinin reddedeceği tarife portföye de yazılmaz (ValueError)."""
    resolve_tariff(
        terms.platform,
        commission_rate=terms.commission_rate_override,
        commission_includes_vat=terms.commission_includes_vat,
        shipping_kurus=terms.shipping_inc_vat_kurus,
        service_fee_kurus=terms.service_fee_inc_vat_kurus,
        is_same_day_ship=terms.is_same_day_ship,
        return_risk_rate=terms.return_risk_rate,
        min_net_margin=terms.min_net_margin,
    )


def _new_terms(body: SellerListingCreate) -> store.ListingTerms:
    tariff = resolve_tariff(
        body.platform,
        commission_rate=body.commission_rate_override,
        commission_includes_vat=body.commission_includes_vat,
        shipping_kurus=body.shipping_inc_vat_kurus,
        service_fee_kurus=body.service_fee_inc_vat_kurus,
        is_same_day_ship=body.is_same_day_ship,
        return_risk_rate=body.return_risk_rate,
        min_net_margin=body.min_net_margin,
    )
    return store.ListingTerms(
        platform=body.platform,
        target_price_kurus=body.target_price_kurus,
        cost_inc_vat_kurus=body.cost_inc_vat_kurus,
        commission_rate_override=body.commission_rate_override,
        commission_includes_vat=tariff.commission_includes_vat,
        shipping_inc_vat_kurus=tariff.shipping_kurus,
        service_fee_inc_vat_kurus=tariff.service_fee_kurus,
        is_same_day_ship=body.is_same_day_ship,
        return_risk_rate=body.return_risk_rate,
        min_net_margin=body.min_net_margin,
        strategy_mode=body.strategy_mode,
        is_refurbished=body.is_refurbished,
    )


def _listing_not_found() -> APIProblem:
    return APIProblem(404, "listing_not_found", "Portföy kaydı bulunamadı.")


def _version_conflict() -> APIProblem:
    return APIProblem(
        412,
        "version_conflict",
        "Kayıt bu arada değişti; sayfayı yenileyip yeniden deneyin.",
    )


def _unknown_platform() -> APIProblem:
    return APIProblem(422, "unknown_platform", "Platform tanınmıyor.")


@router.get(
    LISTINGS_PATH,
    response_model=SellerListingsResponse,
    summary="Portföydeki ürünler",
)
def list_listings(request: Request) -> SellerListingsResponse:
    with seller_connection(request) as conn:
        items = store.list_listings(conn)
    return SellerListingsResponse(
        items=tuple(SellerListingResponse.model_validate(item) for item in items)
    )


@router.get(
    LISTINGS_PATH + "/{listing_id}",
    response_model=SellerListingResponse,
    summary="Tek portföy kaydı",
)
def read_listing(request: Request, listing_id: RecordId) -> SellerListingResponse:
    try:
        with seller_connection(request) as conn:
            item = store.read_listing(conn, listing_id)
    except store.ListingNotFound:
        raise _listing_not_found() from None
    return SellerListingResponse.model_validate(item)


@router.post(
    LISTINGS_PATH,
    status_code=201,
    response_model=SellerListingResponse,
    responses=problem_responses(409),
    summary="Ürünü portföye ekle",
    description=(
        "Katalogdaki bir telefonu maliyet ve hedef fiyatıyla kaydeder. Verilmeyen "
        "kargo ve hizmet bedeli platform tarifesinden doldurulur. Telefon zaten "
        "portföydeyse 409 döner."
    ),
)
def create_listing(
    request: Request, response: Response, body: SellerListingCreate
) -> SellerListingResponse | JSONResponse:
    try:
        terms = _new_terms(body)
    except ValueError:
        return invalid_request(request)
    try:
        with seller_connection(request) as conn:
            item = store.create_listing(conn, body.product_key, terms)
    except store.ProductNotFound:
        raise APIProblem(404, "product_not_found", "Telefon bulunamadı.") from None
    except store.UnknownPlatform:
        raise _unknown_platform() from None
    except store.ListingExists:
        raise APIProblem(
            409, "listing_exists", "Bu telefon zaten portföyünüzde."
        ) from None
    response.headers["Location"] = f"{LISTINGS_PATH}/{item.id}"
    return SellerListingResponse.model_validate(item)


@router.patch(
    LISTINGS_PATH + "/{listing_id}",
    response_model=SellerListingResponse,
    responses=problem_responses(412, 428),
    summary="Portföy kaydını değiştir",
    description=(
        "Yalnız gönderilen alanları değiştirir. `If-Match` başlığında kaydın "
        "`version` değeri istenir; kayıt bu arada değiştiyse 412 döner ve hiçbir "
        "şey yazılmaz."
    ),
)
def update_listing(
    request: Request,
    listing_id: RecordId,
    version: ExpectedVersion,
    body: SellerListingUpdate,
) -> SellerListingResponse | JSONResponse:
    changes = body.changes()
    try:
        with seller_connection(request) as conn:
            current = store.read_listing(conn, listing_id)
            if current.version != version:
                raise store.VersionConflict(listing_id)
            # Tarife, saklı alanlarla birleşmiş hâliyle geçerli olmalı. Araya giren
            # değişiklik sürümü artırdığı için aşağıdaki yazma onu ezemez.
            try:
                _check_tariff(replace(current, **changes))
            except ValueError:
                return invalid_request(request)
            item = store.update_listing(conn, listing_id, version, changes)
    except store.ListingNotFound:
        raise _listing_not_found() from None
    except store.VersionConflict:
        raise _version_conflict() from None
    except store.UnknownPlatform:
        raise _unknown_platform() from None
    return SellerListingResponse.model_validate(item)


@router.delete(
    LISTINGS_PATH + "/{listing_id}",
    status_code=204,
    responses=problem_responses(412, 428),
    summary="Ürünü portföyden çıkar",
    description=(
        "Kaydı gizler ve açık uyarılarını kapatır; telefon sonra yeniden "
        "eklenebilir. `If-Match` kuralı değiştirmedekiyle aynıdır."
    ),
)
def delete_listing(
    request: Request, listing_id: RecordId, version: ExpectedVersion
) -> Response:
    try:
        with seller_connection(request) as conn:
            store.delete_listing(conn, listing_id, version)
    except store.ListingNotFound:
        raise _listing_not_found() from None
    except store.VersionConflict:
        raise _version_conflict() from None
    return Response(status_code=204)


@router.get(
    "/api/v1/seller/alerts",
    response_model=SellerAlertsResponse,
    summary="Satıcı uyarıları",
)
def list_alerts(
    request: Request,
    status: Annotated[AlertStatus, Query(description="Uyarı durumu")] = "open",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> SellerAlertsResponse:
    with seller_connection(request) as conn:
        items = store.list_alerts(conn, status, limit)
    return SellerAlertsResponse(
        items=tuple(SellerAlertResponse.model_validate(item) for item in items)
    )


@router.patch(
    "/api/v1/seller/alerts/{alert_id}",
    response_model=SellerAlertResponse,
    responses=problem_responses(409),
    summary="Uyarıyı kapat",
)
def dismiss_alert(
    request: Request, alert_id: RecordId, body: SellerAlertUpdate
) -> SellerAlertResponse:
    try:
        with seller_connection(request) as conn:
            alert = store.dismiss_alert(conn, alert_id)
    except store.AlertNotFound:
        raise APIProblem(404, "alert_not_found", "Uyarı bulunamadı.") from None
    except store.AlertClosed:
        raise APIProblem(
            409, "alert_closed", "Uyarının nedeni ortadan kalkmış; zaten kapalı."
        ) from None
    return SellerAlertResponse.model_validate(alert)
