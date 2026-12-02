"""Salt okunur API cevaplarında koşullu GET (zayıf ETag / If-None-Match)."""

import hashlib
import json

from starlette.requests import Request
from starlette.responses import Response

CACHEABLE_PREFIX = "/api/v1/"
# Ölçümler her istekte değişir; koşullu GET anlamsızdır.
UNCACHED_PATHS = frozenset({"/api/v1/metrics"})
# İstek anına göre her seferinde değişen alanlar; veri aynıyken ETag'i
# değiştirmemeleri için özetten çıkarılır. Bu yüzden ETag zayıftır (W/).
VOLATILE_FIELDS = frozenset({"generated_at", "price_age_seconds"})
REVALIDATE = "no-cache"
ETAG_HEX_LENGTH = 32


def _without_volatile(value):
    if isinstance(value, dict):
        return {
            key: _without_volatile(item)
            for key, item in value.items()
            if key not in VOLATILE_FIELDS
        }
    if isinstance(value, list):
        return [_without_volatile(item) for item in value]
    return value


def compute_etag(body: bytes) -> str | None:
    """JSON gövdenin zamana bağlı alanlar dışındaki içeriğinden zayıf ETag üretir."""
    try:
        data = json.loads(body)
    except ValueError:
        return None
    canonical = json.dumps(
        _without_volatile(data),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()[:ETAG_HEX_LENGTH]
    return f'W/"{digest}"'


def etag_matches(if_none_match: str | None, etag: str) -> bool:
    """If-None-Match için zayıf karşılaştırma (W/ öneki yok sayılır)."""
    if not if_none_match:
        return False
    if if_none_match.strip() == "*":
        return True
    opaque = etag.removeprefix("W/")
    return any(
        candidate.strip().removeprefix("W/") == opaque
        for candidate in if_none_match.split(",")
    )


def is_cacheable(request: Request, response: Response) -> bool:
    content_type = response.headers.get("content-type", "")
    return (
        request.method == "GET"
        and request.url.path.startswith(CACHEABLE_PREFIX)
        and request.url.path not in UNCACHED_PATHS
        and response.status_code == 200
        and content_type.startswith("application/json")
    )


async def revalidate(request: Request, response: Response) -> Response:
    """Uygun cevaba ETag ekler; istemcinin kopyası güncelse boş 304 döner."""
    if not is_cacheable(request, response):
        return response
    body = b"".join([chunk async for chunk in response.body_iterator])
    etag = compute_etag(body)
    if etag is None:
        return Response(
            content=body,
            status_code=response.status_code,
            headers=dict(response.headers),
        )
    if etag_matches(request.headers.get("if-none-match"), etag):
        return Response(status_code=304, headers={"ETag": etag})
    headers = dict(response.headers)
    headers["ETag"] = etag
    return Response(content=body, status_code=response.status_code, headers=headers)
