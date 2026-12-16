"""Yerel, salt okunur FastAPI uygulamasının oluşturulması."""

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
import logging
import re
import time
from typing import Annotated
import uuid

import psycopg
from fastapi import FastAPI, Path, Query, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from pydantic import ValidationError
from psycopg_pool import PoolClosed, PoolTimeout, TooManyRequests
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response

from app.api import caching, database
from app.api import shadow_preview as preview
from app.api.metrics import RequestMetrics
from app.api.models import (
    SummaryQuery,
    compare_response,
    delivery_response,
    overview_response,
    product_response,
    products_summary_response,
    runs_response,
)
from app.api.schemas import (
    CompareResponse,
    DeliveryResponse,
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    LivenessResponse,
    MetricsResponse,
    OverviewResponse,
    PredictionResponse,
    ProductResponse,
    ProductSummaryResponse,
    RunsResponse,
    ShadowPreviewResponse,
    StatusResponse,
    SummarySort,
    SummaryState,
)
from app.contracts import Product, utc_now
from app.database import read
from app.delivery.state import load_configured_state
from app.ml import shadow_display

logger = logging.getLogger("app.api")

Days = Annotated[
    int,
    Query(ge=1, le=366, description="Son kayıtlı veriden geriye gün aralığı (1–366)"),
]
RunLimit = Annotated[
    int,
    Query(ge=1, le=100, description="Listelenecek en son toplama turu sayısı (1–100)"),
]
SearchText = Annotated[
    str | None,
    Query(
        min_length=1,
        max_length=64,
        description=(
            "Marka, model ve kapasitede arama; boşlukla ayrılan her kelime "
            "bulunmalı (büyük/küçük harf ve Türkçe I/İ/ı farkı yok sayılır)"
        ),
    ),
]
BrandFilter = Annotated[
    str | None,
    Query(min_length=1, max_length=64, description="Marka (büyük/küçük harf duyarsız)"),
]
StorageFilter = Annotated[
    int | None,
    Query(ge=1, le=65536, description="Depolama kapasitesi (GB)"),
]
StateFilter = Annotated[
    SummaryState | None,
    Query(description="Ürünün son tur durumu"),
]
PlatformFilter = Annotated[
    str | None,
    Query(
        pattern=r"^[a-z][a-z0-9_]*$",
        max_length=32,
        description="En ucuz teklifin platform anahtarı (ör. trendyol, hepsiburada)",
    ),
]
PriceFilter = Annotated[
    int | None,
    Query(
        ge=1,
        le=10**12,
        description="En ucuz fiyat sınırı, TRY kuruş (fiyatı olmayan ürün dışlanır)",
    ),
]
SortOrder = Annotated[
    SummarySort | None,
    Query(
        description=(
            "Sıralama: price_asc/price_desc (en ucuz fiyat), drop_pct "
            "(karşılaştırılabilir değişim, en çok düşen önce), near_low_30d "
            "(30 günlük dibe oranla en yakın önce), name (marka, model, kapasite). "
            "Verilmezse katalog sırası; değeri olmayanlar sona gider."
        )
    ),
]
PageLimit = Annotated[
    int | None,
    Query(ge=1, le=100, description="Sayfadaki en çok ürün (1–100); verilmezse tümü"),
]
PageOffset = Annotated[
    int,
    Query(ge=0, le=10000, description="Atlanacak ürün sayısı (sayfalama)"),
]
PRODUCT_KEY_PATTERN = r"^[a-z][a-z0-9_]*$"
CompareKeys = Annotated[
    str,
    Query(
        min_length=3,
        max_length=4 * 128 + 3,
        description=(
            "Virgülle ayrılmış 2–4 farklı ürün anahtarı "
            "(ör. apple_iphone_15_128gb,samsung_galaxy_s24_256gb)"
        ),
    ),
]
ProductKey = Annotated[
    str,
    Path(
        pattern=PRODUCT_KEY_PATTERN,
        max_length=128,
        description="Ürün anahtarı (ör. apple_iphone_15_128gb)",
    ),
]

SECURITY_HEADERS: dict[str, str] = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}

OPENAPI_TAGS = [
    {
        "name": "Sağlık ve Sistem",
        "description": "Süreç canlılığı, veritabanı hazırlığı ve toplama turu durumu.",
    },
    {
        "name": "Ürünler",
        "description": (
            "Etkin akıllı telefonlar, katalog özeti, fiyat geçmişi ve istatistikler. "
            "Bütün fiyat alanları TRY kuruş cinsinden tam sayıdır."
        ),
    },
    {
        "name": "Tahmin",
        "description": (
            "Kayıtlı ve onaylı gölge tahmin durumu; istek sırasında model eğitimi "
            "veya yeniden tahmin yapılmaz."
        ),
    },
]


def _request_id(request: Request | None) -> str:
    if request is not None:
        existing = getattr(request.state, "request_id", None)
        if isinstance(existing, str) and existing:
            return existing
    return uuid.uuid4().hex[:12]


def error_response(
    status: int, code: str, message: str, *, request_id: str | None = None
) -> JSONResponse:
    body = ErrorResponse(detail=ErrorDetail(code=code, message=message))
    headers = dict(SECURITY_HEADERS)
    if request_id:
        headers["X-Request-ID"] = request_id
    return JSONResponse(
        status_code=status,
        content=body.model_dump(mode="json"),
        headers=headers,
    )


@contextmanager
def ready_connection(request: Request) -> Iterator[psycopg.Connection]:
    """Havuzdan bağlantı alır, salt okunur rol/şema hazırlığını doğrular ve bırakır."""
    with request.app.state.pool.connection() as conn:
        database.validate_readiness(conn)
        yield conn


def parse_compare_keys(text: str) -> tuple[str, ...] | None:
    """Karşılaştırma anahtarlarını ayırır; kural dışıysa None döner."""
    keys = tuple(text.split(","))
    if (
        not 2 <= len(keys) <= 4
        or len(set(keys)) != len(keys)
        or any(
            len(key) > 128 or not re.fullmatch(PRODUCT_KEY_PATTERN, key) for key in keys
        )
    ):
        return None
    return keys


def _log_server_error(request: Request, status: int, code: str, exc: Exception) -> None:
    logger.warning(
        "api_error request_id=%s method=%s path=%s status=%d code=%s error_type=%s",
        _request_id(request),
        request.method,
        request.url.path,
        status,
        code,
        type(exc).__name__,
    )


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        pool = database.create_pool()
        app.state.pool = pool
        try:
            pool.open(wait=False)
            yield
        finally:
            pool.close()

    app = FastAPI(
        title="Telefon Fiyat Takibi",
        version="1.0.0",
        description=(
            "Trendyol ve Hepsiburada'dan toplanmış akıllı telefon fiyat geçmişini, "
            "istatistikleri ve onaylı tahmin kayıtlarını sunan yerel, salt okunur API. "
            "Bütün parasal değerler TRY kuruş cinsinden tam sayıdır "
            "(ör. 5724900 = 57.249,00 TL); zaman damgaları UTC'dir. "
            "Başarılı `GET /api/v1/*` cevapları zayıf `ETag` ve "
            "`Cache-Control: no-cache` taşır; aynı değer `If-None-Match` ile "
            "gönderilirse veri değişmediyse gövdesiz `304` döner."
        ),
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
        responses={
            status: {"model": ErrorResponse} for status in (404, 405, 422, 500, 503)
        },
    )
    app.state.metrics = RequestMetrics(utc_now())

    @app.middleware("http")
    async def security_and_timing(request: Request, call_next) -> Response:
        req_id = uuid.uuid4().hex[:12]
        request.state.request_id = req_id
        started = time.perf_counter()

        def observe(status: int, has_etag: bool) -> float:
            elapsed_ms = (time.perf_counter() - started) * 1000
            route = getattr(request.scope.get("route"), "path", None)
            app.state.metrics.record(
                request.method, route, status, elapsed_ms, has_etag
            )
            return elapsed_ms

        try:
            response = await caching.revalidate(request, await call_next(request))
        except Exception:
            # Beklenmeyen hata en dış katmanda 500'e çevrilir; yine de sayılır.
            observe(500, False)
            raise
        duration_ms = round(
            observe(response.status_code, "etag" in response.headers), 1
        )
        for header, value in SECURITY_HEADERS.items():
            response.headers[header] = value
        if "etag" in response.headers:
            # Tarayıcı kopyayı saklayabilir ama her kullanımdan önce sormak zorundadır.
            response.headers["Cache-Control"] = caching.REVALIDATE
        response.headers["X-Request-ID"] = req_id
        logger.info(
            "api_request request_id=%s method=%s path=%s status=%d duration_ms=%.1f",
            req_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    @app.exception_handler(database.UnavailableError)
    async def unavailable(
        request: Request, exc: database.UnavailableError
    ) -> JSONResponse:
        _log_server_error(request, 503, exc.code, exc)
        return error_response(
            503, exc.code, exc.message, request_id=_request_id(request)
        )

    @app.exception_handler(PoolTimeout)
    @app.exception_handler(PoolClosed)
    @app.exception_handler(TooManyRequests)
    async def pool_error(request: Request, exc: Exception) -> JSONResponse:
        _log_server_error(request, 503, "pool_unavailable", exc)
        return error_response(
            503,
            "pool_unavailable",
            "Veritabanı bağlantısı şu anda alınamıyor.",
            request_id=_request_id(request),
        )

    @app.exception_handler(psycopg.Error)
    async def database_error(request: Request, exc: psycopg.Error) -> JSONResponse:
        _log_server_error(request, 503, "database_unavailable", exc)
        return error_response(
            503,
            "database_unavailable",
            "Veritabanı şu anda okunamıyor.",
            request_id=_request_id(request),
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return error_response(
            422,
            "invalid_request",
            "İstek parametreleri geçersiz.",
            request_id=_request_id(request),
        )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        code, message = {
            404: ("not_found", "İstenen adres bulunamadı."),
            405: ("method_not_allowed", "Bu adreste yalnız GET isteği kullanılabilir."),
        }.get(exc.status_code, ("http_error", "İstek tamamlanamadı."))
        return error_response(
            exc.status_code, code, message, request_id=_request_id(request)
        )

    @app.exception_handler(ValidationError)
    @app.exception_handler(ResponseValidationError)
    @app.exception_handler(Exception)
    async def internal_error(request: Request, exc: Exception) -> JSONResponse:
        _log_server_error(request, 500, "internal_error", exc)
        return error_response(
            500,
            "internal_error",
            "API cevabı hazırlanamadı.",
            request_id=_request_id(request),
        )

    @app.get(
        "/livez",
        response_model=LivenessResponse,
        tags=["Sağlık ve Sistem"],
        summary="Süreç canlılığı (liveness)",
        description="Veritabanına gitmeden API sürecinin ayakta olduğunu doğrular.",
    )
    def livez() -> LivenessResponse:
        return LivenessResponse()

    @app.get(
        "/health",
        response_model=HealthResponse,
        tags=["Sağlık ve Sistem"],
        summary="Veritabanı ve şema hazırlığı (readiness)",
        description="Salt okunur rol, 8 zorunlu nesne ve migration durumunu denetler.",
    )
    def health(request: Request) -> HealthResponse:
        with ready_connection(request):
            return HealthResponse()

    @app.get(
        "/api/v1/delivery",
        response_model=DeliveryResponse,
        tags=["Sağlık ve Sistem"],
        summary="Docker teslim kopyası bilgisi",
        description=(
            "Veritabanına gitmeden, ayarlanmışsa teslim kaydını okur: veri aktarım "
            "ve hazırlama zamanı, kod commit'i ve kısa paket özeti. Normal "
            "kurulumda mode=local; kayıt okunamazsa verified=false döner."
        ),
    )
    def delivery() -> DeliveryResponse:
        configured, state = load_configured_state()
        return delivery_response(configured, state, utc_now())

    @app.get(
        "/api/v1/metrics",
        response_model=MetricsResponse,
        tags=["Sağlık ve Sistem"],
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
        return request.app.state.metrics.snapshot(utc_now())

    @app.get(
        "/api/v1/status",
        response_model=StatusResponse,
        tags=["Sağlık ve Sistem"],
        summary="Küresel tur durumu",
        description="Çalışan ve son tamamlanan küresel toplama turunu döndürür.",
    )
    def status(request: Request) -> StatusResponse:
        with ready_connection(request) as conn:
            return StatusResponse.model_validate(read.read_run_status(conn))

    @app.get(
        "/api/v1/products",
        response_model=tuple[Product, ...],
        tags=["Ürünler"],
        summary="Etkin telefon listesi",
        description="Katalogdaki etkin telefonları kimlik sırasıyla döndürür.",
    )
    def products(request: Request) -> tuple[Product, ...]:
        with ready_connection(request) as conn:
            return read.list_products(conn)

    @app.get(
        "/api/v1/products/summary",
        response_model=ProductSummaryResponse,
        tags=["Ürünler"],
        summary="Katalog fiyat ve durum özeti",
        description=(
            "Tüm etkin telefonların güncel fiyat, karşılaştırılabilir değişim, "
            "30 günlük tam kapsamlı dip ve durum özetini tek sorguda döndürür. "
            "İsteğe bağlı arama, filtre, sıralama ve sayfalama uygulanabilir; "
            "parametresiz istek bütün etkin ürünleri katalog sırasıyla verir."
        ),
    )
    def products_summary(
        request: Request,
        q: SearchText = None,
        brand: BrandFilter = None,
        storage_gb: StorageFilter = None,
        state: StateFilter = None,
        platform: PlatformFilter = None,
        min_price: PriceFilter = None,
        max_price: PriceFilter = None,
        sort: SortOrder = None,
        limit: PageLimit = None,
        offset: PageOffset = 0,
    ) -> ProductSummaryResponse | JSONResponse:
        if min_price is not None and max_price is not None and min_price > max_price:
            return error_response(
                422,
                "invalid_request",
                "İstek parametreleri geçersiz.",
                request_id=_request_id(request),
            )
        query = SummaryQuery(
            q=q,
            brand=brand,
            storage_gb=storage_gb,
            state=state,
            platform=platform,
            min_price=min_price,
            max_price=max_price,
            sort=sort,
            limit=limit,
            offset=offset,
        )
        with ready_connection(request) as conn:
            rows = read.read_products_summary(conn)
        return products_summary_response(rows, utc_now(), query)

    @app.get(
        "/api/v1/overview",
        response_model=OverviewResponse,
        tags=["Ürünler"],
        summary="Ana sayfa özeti: durumlar, markalar, fırsatlar ve son tur",
        description=(
            "Durum sayıları, marka dağılımı, platform fiyat liderliği, "
            "karşılaştırılabilir en çok düşen 5 ürün, 30 günlük dibe en yakın "
            "5 ürün ve son toplama turunu tek salt okunur işlemde döndürür."
        ),
    )
    def overview(request: Request) -> OverviewResponse:
        with ready_connection(request) as conn:
            snapshot = read.read_overview(conn)
        return overview_response(snapshot, utc_now())

    @app.get(
        "/api/v1/compare",
        response_model=CompareResponse,
        tags=["Ürünler"],
        summary="2–4 telefonun aynı veri anından karşılaştırması",
        description=(
            "İstenen sırayla her telefonun ürün detayı cevabını döndürür; "
            "bütün ürünler tek salt okunur işlemde okunur. Bilinmeyen ürün 404."
        ),
    )
    def compare(
        request: Request,
        keys: CompareKeys,
        history_days: Days = 30,
        cimri_days: Days = 90,
    ) -> CompareResponse | JSONResponse:
        product_keys = parse_compare_keys(keys)
        if product_keys is None:
            return error_response(
                422,
                "invalid_request",
                "İstek parametreleri geçersiz.",
                request_id=_request_id(request),
            )
        with ready_connection(request) as conn:
            snapshots = read.read_products(conn, product_keys, history_days, cimri_days)
        missing = next(
            (key for key, item in zip(product_keys, snapshots) if item is None), None
        )
        if missing is not None:
            return error_response(
                404,
                "product_not_found",
                f"Telefon bulunamadı: {missing}",
                request_id=_request_id(request),
            )
        return compare_response(snapshots, utc_now())

    @app.get(
        "/api/v1/runs",
        response_model=RunsResponse,
        tags=["Sağlık ve Sistem"],
        summary="Son toplama turları özeti",
        description=(
            "Son turların teklif/tükendi/hata sayıları ve hata kodu dağılımını "
            "döndürür; iç notlar ve ham hata metinleri dahil edilmez."
        ),
    )
    def recent_runs(request: Request, limit: RunLimit = 20) -> RunsResponse:
        with ready_connection(request) as conn:
            rows = read.read_recent_runs(conn, limit)
        return runs_response(rows, utc_now())

    @app.get(
        "/api/v1/products/{product_key}",
        response_model=ProductResponse,
        tags=["Ürünler"],
        summary="Tek telefon detayı, istatistikler ve geçmiş",
        description=(
            "Seçili telefonun son tur sonuçlarını, kendi fiyat geçmişini, "
            "ayrı Cimri geçmişini ve fiyat istatistiklerini döndürür."
        ),
    )
    def product(
        request: Request,
        product_key: ProductKey,
        history_days: Days = 30,
        cimri_days: Days = 366,
    ) -> ProductResponse | JSONResponse:
        with ready_connection(request) as conn:
            snapshot = read.read_product(conn, product_key, history_days, cimri_days)
        if snapshot is None:
            return error_response(404, "product_not_found", "Telefon bulunamadı.")
        return product_response(snapshot, utc_now())

    @app.get(
        "/api/v1/products/{product_key}/prediction",
        response_model=PredictionResponse,
        tags=["Tahmin"],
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
            return error_response(404, "product_not_found", "Telefon bulunamadı.")
        try:
            result = shadow_display.prediction_for(identity)
            return PredictionResponse.model_validate(result)
        except shadow_display.READ_ERRORS as exc:
            _log_server_error(request, 503, "prediction_unavailable", exc)
            return error_response(
                503,
                "prediction_unavailable",
                "Tahmin kaydı şu anda doğrulanamıyor.",
                request_id=_request_id(request),
            )

    @app.get(
        "/api/v1/products/{product_key}/shadow-preview",
        response_model=ShadowPreviewResponse,
        tags=["Tahmin"],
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
            return error_response(404, "product_not_found", "Telefon bulunamadı.")
        try:
            result = preview.preview_for(identity)
            return ShadowPreviewResponse.model_validate(result)
        except shadow_display.READ_ERRORS as exc:
            _log_server_error(request, 503, "prediction_unavailable", exc)
            return error_response(
                503,
                "prediction_unavailable",
                "Tahmin kaydı şu anda doğrulanamıyor.",
                request_id=_request_id(request),
            )

    return app
