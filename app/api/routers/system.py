"""Sağlık, teslim, ölçüm ve toplama turu uçları."""

from fastapi import APIRouter, Request

from app.api.models import delivery_response, runs_response
from app.api.routers.deps import RunLimit, ready_connection, request_time
from app.api.schemas import (
    DeliveryResponse,
    HealthResponse,
    LivenessResponse,
    MetricsResponse,
    RunsResponse,
    StatusResponse,
)
from app.database import read
from app.delivery.state import load_configured_state

TAG = "Sağlık ve Sistem"

router = APIRouter(tags=[TAG])


@router.get(
    "/livez",
    response_model=LivenessResponse,
    summary="Süreç canlılığı (liveness)",
    description="Veritabanına gitmeden API sürecinin ayakta olduğunu doğrular.",
)
def livez() -> LivenessResponse:
    return LivenessResponse()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Veritabanı ve şema hazırlığı (readiness)",
    description="Salt okunur rol, 8 zorunlu nesne ve migration durumunu denetler.",
)
def health(request: Request) -> HealthResponse:
    with ready_connection(request):
        return HealthResponse()


@router.get(
    "/api/v1/delivery",
    response_model=DeliveryResponse,
    summary="Docker teslim kopyası bilgisi",
    description=(
        "Veritabanına gitmeden, ayarlanmışsa teslim kaydını okur: veri aktarım "
        "ve hazırlama zamanı, kod commit'i ve kısa paket özeti. Normal "
        "kurulumda mode=local; kayıt okunamazsa verified=false döner."
    ),
)
def delivery(request: Request) -> DeliveryResponse:
    configured, state = load_configured_state()
    return delivery_response(configured, state, request_time(request))


@router.get(
    "/api/v1/metrics",
    response_model=MetricsResponse,
    summary="API istek ölçümleri",
    description=(
        "Veritabanına gitmeden, bu API süreci açıldığından beri istek sayısı, "
        "durum sınıfları, 304 oranı ve uç şablonu bazında son "
        "istekler için ortalama/p95 süre (ms). Bellekte tutulur; süreç "
        "yeniden başlayınca sıfırlanır. IP, sorgu parametresi veya ürün "
        "anahtarı tutulmaz; bu ucun kendi istekleri sayılmaz."
    ),
)
def metrics(request: Request) -> MetricsResponse:
    return request.app.state.metrics.snapshot(request_time(request))


@router.get(
    "/api/v1/status",
    response_model=StatusResponse,
    summary="Küresel tur durumu",
    description="Çalışan ve son tamamlanan küresel toplama turunu döndürür.",
)
def status(request: Request) -> StatusResponse:
    with ready_connection(request) as conn:
        return StatusResponse.model_validate(read.read_run_status(conn))


@router.get(
    "/api/v1/runs",
    response_model=RunsResponse,
    summary="Son toplama turları özeti",
    description=(
        "Son turların teklif/tükendi/hata sayıları ve hata kodu dağılımını "
        "döndürür; iç notlar ve ham hata metinleri dahil edilmez."
    ),
)
def recent_runs(request: Request, limit: RunLimit = 20) -> RunsResponse:
    with ready_connection(request) as conn:
        rows = read.read_recent_runs(conn, limit)
    return runs_response(rows, request_time(request))
