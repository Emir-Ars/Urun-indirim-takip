"""Satıcı karar destek uçları: toplu özet ve ürün bazlı fiyat önerisi.

Uçlar salt okunurdur; istek sırasında model yüklenmez veya eğitim yapılmaz.
Düşüş olasılığı gölge ön izlemeden gelir; kayıt okunamazsa öneri yine
hesaplanır ve olasılık boş bırakılır (503 dönülmez).
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Query, Request
from starlette.responses import JSONResponse

from app.api import shadow_preview as preview
from app.api.models import (
    SellerQuery,
    seller_overview_response,
    seller_pricing_advice_response,
)
from app.api.routers.deps import (
    PlatformFilter,
    ProductKey,
    _request_id,
    invalid_request,
    product_not_found,
    ready_connection,
    request_time,
)
from app.api.schemas import (
    SellerOverviewResponse,
    SellerPricingAdviceResponse,
    ShadowPreviewResponse,
)
from app.database import read
from app.ml import shadow_display

TAG = "Satıcı"

router = APIRouter(tags=[TAG])
logger = logging.getLogger("app.api")

SellerPrice = Annotated[
    int | None,
    Query(ge=1, le=10**12, description="TRY kuruş, KDV dahil"),
]
SellerFee = Annotated[
    int | None,
    Query(
        ge=0,
        le=10_000_000,
        description="TRY kuruş, KDV dahil; verilmezse platform varsayılanı",
    ),
]


def _shadow_warning(request: Request, exc: Exception) -> None:
    # Gölge kaydı okunamadı: öneri yine verilir; sorun yalnız günlüğe yazılır.
    logger.warning(
        "seller_shadow_unavailable request_id=%s error=%s",
        _request_id(request),
        type(exc).__name__,
    )


@router.get(
    "/api/v1/seller/overview",
    response_model=SellerOverviewResponse,
    summary="Satıcı özeti: piyasa, öneri bandı ve risk",
    description=(
        "Bütün etkin ürünler için en ucuz ve medyan temiz rakip fiyatı, "
        "varsayılan tarifeyle maliyetsiz üç fiyat bandı, kıtlık, güven skoru, "
        "gölge ön izleme düşüş olasılığı ve uyarı kodlarını tek veri anından "
        "döndürür. Gölge kaydı okunamazsa olasılıklar null olur."
    ),
)
def seller_overview(request: Request) -> SellerOverviewResponse:
    generated_at = request_time(request)
    with ready_connection(request) as conn:
        rows = read.read_seller_overview(conn)
    previews: dict[int, ShadowPreviewResponse] | None
    try:
        raw = preview.preview_for_products(
            (data.snapshot.product for data in rows), now=generated_at
        )
        previews = {
            product_id: ShadowPreviewResponse.model_validate(result)
            for product_id, result in raw.items()
        }
    except shadow_display.READ_ERRORS as exc:
        _shadow_warning(request, exc)
        previews = None
    return seller_overview_response(rows, previews, generated_at)


@router.get(
    "/api/v1/seller/products/{product_key}/pricing-advice",
    response_model=SellerPricingAdviceResponse,
    summary="Çift başabaş ve üç bantlı fiyat önerisi",
    description=(
        "Seçili telefon için platform tarifesiyle ekonomik ve nakit başabaşı, "
        "hızlı/dengeli/marj fiyat bantlarını, katkı kırılımını, piyasa "
        "konumunu, güven skorunu, gölge ön izleme risk sinyalini ve uyarıları "
        "döndürür. Tarife alanları verilmezse platform varsayılanı kullanılır."
    ),
)
def seller_pricing_advice(
    request: Request,
    product_key: ProductKey,
    platform: PlatformFilter = None,
    target_price_kurus: SellerPrice = None,
    cost_inc_vat_kurus: SellerPrice = None,
    shipping_inc_vat_kurus: SellerFee = None,
    service_fee_inc_vat_kurus: SellerFee = None,
    commission_rate: Annotated[
        float | None,
        Query(ge=0.0, le=0.5, description="Komisyon oranı (0,07 = %7)"),
    ] = None,
    commission_includes_vat: Annotated[
        bool, Query(description="Komisyon oranı KDV dahil fiyata mı uygulanır")
    ] = True,
    is_same_day_ship: Annotated[
        bool, Query(description="Aynı gün kargo (Trendyol hizmet bedeli indirimi)")
    ] = False,
    return_risk_rate: Annotated[
        float, Query(ge=0.0, le=0.3, description="İade riski oranı")
    ] = 0.0,
    min_net_margin: Annotated[
        float, Query(ge=0.0, le=0.5, description="İstenen en düşük net marj")
    ] = 0.0,
    is_refurbished: Annotated[
        bool, Query(description="Yenilenmiş ürün (kredi eşiği uyarısı verilmez)")
    ] = False,
) -> SellerPricingAdviceResponse | JSONResponse:
    generated_at = request_time(request)
    with ready_connection(request) as conn:
        data = read.read_product_statistics(conn, product_key)
    if data is None:
        return product_not_found(request)
    query = SellerQuery(
        platform=platform,
        target_price_kurus=target_price_kurus,
        cost_inc_vat_kurus=cost_inc_vat_kurus,
        shipping_inc_vat_kurus=shipping_inc_vat_kurus,
        service_fee_inc_vat_kurus=service_fee_inc_vat_kurus,
        commission_rate=commission_rate,
        commission_includes_vat=commission_includes_vat,
        is_same_day_ship=is_same_day_ship,
        return_risk_rate=return_risk_rate,
        min_net_margin=min_net_margin,
        is_refurbished=is_refurbished,
    )
    try:
        # Tarife, ürün okunmadan önce de doğrulanabilirdi; burada yapılması
        # bilinmeyen ürünün 422 yerine 404 almasını sağlar.
        query.tariff()
    except ValueError:
        return invalid_request(request)
    shadow: ShadowPreviewResponse | None
    try:
        shadow = ShadowPreviewResponse.model_validate(
            preview.preview_for(data.snapshot.product, now=generated_at)
        )
    except shadow_display.READ_ERRORS as exc:
        _shadow_warning(request, exc)
        shadow = None
    return seller_pricing_advice_response(data, shadow, generated_at, query)
