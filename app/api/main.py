"""Yerel FastAPI uygulamasının oluşturulması.

Uçlar sorumluluğa göre `app/api/routers/` altındadır. Piyasa verisi salt
okunurdur; yalnız portföy ve iş uçları, ayrı satıcı havuzuyla yazar. Burada
yalnız uygulama, ara katman, hata işleyicileri ve router kaydı durur. Ortak
tipler ve yardımcılar geriye dönük uyumluluk için bu modülden de içe
aktarılabilir.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import time
import uuid

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from pydantic import ValidationError
from psycopg_pool import PoolClosed, PoolTimeout, TooManyRequests
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response

from app.api import caching, database
from app.api.metrics import RequestMetrics
from app.api.routers import jobs, portfolio, predictions, products, seller, system
from app.api.routers.deps import (  # noqa: F401 (geriye dönük uyumlu dışa aktarım)
    PRODUCT_KEY_PATTERN,
    SECURITY_HEADERS,
    APIProblem,
    BrandFilter,
    CompareKeys,
    Days,
    PageLimit,
    PageOffset,
    PlatformFilter,
    PriceFilter,
    ProductKey,
    RunLimit,
    SearchText,
    SortOrder,
    StateFilter,
    StorageFilter,
    _log_server_error,
    _request_id,
    error_response,
    logger,
    parse_compare_keys,
    ready_connection,
)
from app.api.schemas import ErrorResponse
from app.contracts import utc_now
from app.database import read  # noqa: F401 (testler main.read üzerinden yamalar)

OPENAPI_TAGS = [
    {
        "name": system.TAG,
        "description": "Süreç canlılığı, veritabanı hazırlığı ve toplama turu durumu.",
    },
    {
        "name": products.TAG,
        "description": (
            "Etkin akıllı telefonlar, katalog özeti, fiyat geçmişi ve istatistikler. "
            "Bütün fiyat alanları TRY kuruş cinsinden tam sayıdır."
        ),
    },
    {
        "name": predictions.TAG,
        "description": (
            "Kayıtlı ve onaylı gölge tahmin durumu; istek sırasında model eğitimi "
            "veya yeniden tahmin yapılmaz."
        ),
    },
    {
        "name": seller.TAG,
        "description": (
            "Satıcı karar destek: çift başabaş, üç bantlı fiyat önerisi, piyasa "
            "konumu ve gölge ön izleme risk sinyali. Salt okunurdur; fiyatlar "
            "TRY kuruş cinsinden tam sayıdır."
        ),
    },
    {
        "name": portfolio.TAG,
        "description": (
            "Satıcının kendi maliyet, hedef ve tarife kayıtları ile uyarıları. "
            "Yalnız yerel adresten ve satıcı veritabanı hesabıyla çalışır."
        ),
    },
    {
        "name": jobs.TAG,
        "description": (
            "Yeni telefon ekleme isteği ve iş kuyruğunun durumu. API işi yalnız "
            "kuyruğa yazar; pazaryerine istek atmaz."
        ),
    },
]


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        pool = database.create_pool()
        seller_pool = database.create_seller_pool()
        app.state.pool = pool
        app.state.seller_pool = seller_pool
        try:
            pool.open(wait=False)
            if seller_pool is not None:
                seller_pool.open(wait=False)
            yield
        finally:
            pool.close()
            if seller_pool is not None:
                seller_pool.close()

    app = FastAPI(
        title="Telefon Fiyat Takibi",
        version="1.0.0",
        description=(
            "Trendyol ve Hepsiburada'dan toplanmış akıllı telefon fiyat geçmişini, "
            "istatistikleri ve onaylı tahmin kayıtlarını sunan yerel API. Piyasa "
            "verisi salt okunurdur; yalnız satıcı portföyü ve iş uçları yazar. "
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
    # Uçların saati: çağrı anında bu modülün `utc_now`'ını okur; testler ve
    # araçlar onu değiştirerek bütün uçları aynı ana sabitleyebilir.
    app.state.clock = lambda: utc_now()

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

    @app.exception_handler(APIProblem)
    async def problem(request: Request, exc: APIProblem) -> JSONResponse:
        return error_response(
            exc.status, exc.code, exc.message, request_id=_request_id(request)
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
            "Veritabanı şu anda kullanılamıyor.",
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
            405: ("method_not_allowed", "Bu adreste bu istek yöntemi kullanılamaz."),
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

    for module in (system, products, predictions, seller, portfolio, jobs):
        app.include_router(module.router)

    return app
