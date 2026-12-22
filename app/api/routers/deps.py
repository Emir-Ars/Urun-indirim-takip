"""Router'ların ortak sorgu tipleri, güvenlik başlıkları ve yardımcıları."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
import logging
import re
from typing import Annotated, Any
import uuid

import psycopg
from fastapi import Depends, Header, Path, Query, Request
from starlette.responses import JSONResponse

from app.api import database
from app.api.schemas import ErrorDetail, ErrorResponse, SummarySort, SummaryState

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


LOCAL_HOSTNAMES = frozenset({"127.0.0.1", "localhost"})


class APIProblem(Exception):
    """Uçların bilerek döndürdüğü hata; `create_app` standart gövdeye çevirir."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def problem_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """OpenAPI'de uca özgü hata durumlarının ortak hata gövdesi."""
    return {status: {"model": ErrorResponse} for status in statuses}


def require_local_origin(request: Request) -> None:
    """Yalnız yerel adresten açılan sayfanın isteğini kabul eder.

    Tarayıcı, yerel adrese başka bir sitenin sayfasından da istek gönderebilir
    (`Origin` farklı olur) veya o sitenin alan adı 127.0.0.1'e çevrilebilir
    (`Host` farklı olur). Tarayıcı dışı yerel araçlar `Origin` göndermez.
    """
    host = request.headers.get("host", "").lower()
    name, _, port = host.partition(":")
    origin = request.headers.get("origin")
    if (
        name not in LOCAL_HOSTNAMES
        or (port and not port.isdecimal())
        or (origin is not None and origin.lower() != f"http://{host}")
    ):
        raise APIProblem(
            403, "forbidden_origin", "İstek yalnız yerel adresten kabul edilir."
        )


def expected_version(
    if_match: Annotated[
        str | None,
        Header(description='Kaydın bilinen sürümü, tırnak içinde (ör. `"3"`)'),
    ] = None,
) -> int:
    if if_match is None:
        raise APIProblem(
            428, "precondition_required", "If-Match başlığında kayıt sürümü gerekli."
        )
    match = re.fullmatch(r'"([1-9][0-9]{0,9})"', if_match.strip())
    if match is None:
        raise APIProblem(422, "invalid_request", "İstek parametreleri geçersiz.")
    return int(match[1])


ExpectedVersion = Annotated[int, Depends(expected_version)]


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


@contextmanager
def seller_connection(request: Request) -> Iterator[psycopg.Connection]:
    """Satıcı havuzundan yazabilen bağlantı; adres tanımlı değilse 503."""
    pool = request.app.state.seller_pool
    if pool is None:
        raise database.UnavailableError(
            "seller_store_disabled", "Satıcı kayıtları bu kurulumda kapalı."
        )
    with pool.connection() as conn:
        database.validate_seller_readiness(conn)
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


def request_time(request: Request) -> datetime:
    """İsteğin `generated_at` anı; saat `create_app` içinde uygulamaya bağlanır.

    Router'lar saati doğrudan içe aktarmaz: testler ve araçlar `app.api.main`
    modülündeki `utc_now`'ı değiştirerek bütün uçların saatini birlikte sabitler.
    """
    return request.app.state.clock()


def invalid_request(request: Request) -> JSONResponse:
    return error_response(
        422,
        "invalid_request",
        "İstek parametreleri geçersiz.",
        request_id=_request_id(request),
    )


def product_not_found(request: Request) -> JSONResponse:
    return error_response(
        404,
        "product_not_found",
        "Telefon bulunamadı.",
        request_id=_request_id(request),
    )
