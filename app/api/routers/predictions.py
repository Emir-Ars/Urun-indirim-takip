"""Kayıtlı ve onaylı tahmin ile gölge ön izleme uçları."""

from fastapi import APIRouter, Request
from starlette.responses import JSONResponse

from app.api import shadow_preview as preview
from app.api.routers.deps import (
    ProductKey,
    _log_server_error,
    _request_id,
    error_response,
    product_not_found,
    ready_connection,
)
from app.api.schemas import PredictionResponse, ShadowPreviewResponse
from app.database import read
from app.ml import shadow_display

TAG = "Tahmin"

router = APIRouter(tags=[TAG])


def _prediction_unavailable(request: Request, exc: Exception) -> JSONResponse:
    _log_server_error(request, 503, "prediction_unavailable", exc)
    return error_response(
        503,
        "prediction_unavailable",
        "Tahmin kaydı şu anda doğrulanamıyor.",
        request_id=_request_id(request),
    )


@router.get(
    "/api/v1/products/{product_key}/prediction",
    response_model=PredictionResponse,
    summary="Kayıtlı ve onaylı indirim tahmini",
    description=(
        "Seçili telefonun onaylı güncel gölge tahmin durumunu döndürür; "
        "istek sırasında model yüklenmez veya eğitim yapılmaz."
    ),
)
def prediction(
    request: Request,
    product_key: ProductKey,
) -> PredictionResponse | JSONResponse:
    with ready_connection(request) as conn:
        identity = read.read_product_identity(conn, product_key)
    if identity is None:
        return product_not_found(request)
    try:
        result = shadow_display.prediction_for(identity)
        return PredictionResponse.model_validate(result)
    except shadow_display.READ_ERRORS as exc:
        return _prediction_unavailable(request, exc)


@router.get(
    "/api/v1/products/{product_key}/shadow-preview",
    response_model=ShadowPreviewResponse,
    summary="Gölge tahmin ön izlemesi (kesin değerlendirme öncesi)",
    description=(
        "Seçili telefonun resmî gölge kayıtlarındaki en son gününü salt "
        "okunur ön izleme olarak döndürür. Resmî gösterim onayı yerine "
        "geçmez; istek sırasında model yüklenmez veya eğitim yapılmaz."
    ),
)
def shadow_preview(
    request: Request,
    product_key: ProductKey,
) -> ShadowPreviewResponse | JSONResponse:
    with ready_connection(request) as conn:
        identity = read.read_product_identity(conn, product_key)
    if identity is None:
        return product_not_found(request)
    try:
        result = preview.preview_for(identity)
        return ShadowPreviewResponse.model_validate(result)
    except shadow_display.READ_ERRORS as exc:
        return _prediction_unavailable(request, exc)
