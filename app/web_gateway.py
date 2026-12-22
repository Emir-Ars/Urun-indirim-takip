"""Web arayüzünü ve yerel API'yi tarayıcıya tek adresten sunan ağ geçidi.

İzinli API yolları sabit yerel FastAPI adresine iletilir; diğer GET istekleri
derlenmiş arayüzden (`web/dist`) karşılanır. Yazma yalnız `PRIVATE_ROUTES`
içindeki satıcı ve iş yollarında, yerel sayfadan gelen isteğe açıktır.
Tarayıcı tek kaynakla konuştuğu için API'ye CORS izni gerekmez.

Çalıştırma: `uvicorn app.web_gateway:create_gateway --factory`.
"""

import base64
import hashlib
import logging
import os
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from starlette.routing import Route

logger = logging.getLogger(__name__)

API_BASE_URL = "http://127.0.0.1:8000"
API_ORIGIN = ("http", "127.0.0.1", 8000)
MAX_API_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_QUERY_BYTES = 1024
MAX_IF_NONE_MATCH_LENGTH = 512
DEFAULT_DIST_DIR = Path(__file__).resolve().parents[1] / "web" / "dist"

API_EXACT_PATHS = frozenset({"/health", "/livez", "/openapi.json", "/docs", "/redoc"})
# Yalnız harf, rakam, alt çizgi ve tire içeren bölümler: "..", ters bölü,
# kodlanmış karakter ve boş bölüm (//) API'ye hiç ulaşmaz.
API_PATH = re.compile(r"/api/v1(?:/[A-Za-z0-9_-]+)+")
_RECORD_ID = r"[1-9][0-9]{0,18}"
_JOB_ID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
# Satıcının maliyetini gösteren veya kayıt değiştiren yolların tamamı. Köken
# denetimi tek tek adreslere değil bu alana bağlıdır: API "007"yi de 7 sayar.
PRIVATE_AREA = re.compile(
    r"/api/v1/(?:jobs|seller/(?:listings|alerts|onboarding-jobs))(?:/.*)?"
)
# Özel yolların izinli yöntemleri; listede olmayan API yolu yalnız GET kabul eder.
PRIVATE_ROUTES = tuple(
    (re.compile(pattern), methods)
    for pattern, methods in (
        (r"/api/v1/seller/listings", ("GET", "POST")),
        (rf"/api/v1/seller/listings/{_RECORD_ID}", ("GET", "PATCH", "DELETE")),
        (r"/api/v1/seller/alerts", ("GET",)),
        (rf"/api/v1/seller/alerts/{_RECORD_ID}", ("PATCH",)),
        (r"/api/v1/seller/onboarding-jobs", ("POST",)),
        (r"/api/v1/jobs", ("GET",)),
        (rf"/api/v1/jobs/{_JOB_ID}", ("GET",)),
        (rf"/api/v1/jobs/{_JOB_ID}/cancel", ("POST",)),
    )
)
LOCAL_HOSTNAMES = frozenset({"127.0.0.1", "localhost"})
MAX_API_REQUEST_BYTES = 16 * 1024
MAX_WRITE_HEADER_LENGTH = 200
FORWARDED_REQUEST_HEADERS = ("accept", "if-none-match")
FORWARDED_WRITE_HEADERS = ("content-type", "if-match", "idempotency-key")
FORWARDED_RESPONSE_HEADERS = (
    "content-type",
    "etag",
    "cache-control",
    "x-request-id",
    "x-content-type-options",
    "x-frame-options",
    "referrer-policy",
    "allow",
    "retry-after",
)

COMMON_HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
}
ERROR_HEADERS = {**COMMON_HEADERS, "cache-control": "no-store"}
# Vite, assets/ altındaki dosya adlarına içerik özeti ekler; içerik değişince
# ad da değişir, bu yüzden uzun süre saklanabilirler.
ASSET_CACHE = "public, max-age=31536000, immutable"
# Windows'ta mimetypes kayıt defterinden yanlış tür okuyabilir (ör. .js için
# text/plain); nosniff ile tarayıcı o dosyayı çalıştırmaz. Türler sabittir.
MEDIA_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json",
    ".map": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".webp": "image/webp",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}
INLINE_SCRIPT = re.compile(
    r"<script(?P<attrs>[^>]*)>(?P<body>.*?)</script>", re.DOTALL | re.IGNORECASE
)
# Grafik ipuçları satır içi style öznitelikli HTML üretir; style için
# 'unsafe-inline' bu yüzden gerekir. Script yalnız kendi dosyalarımızdan ve
# sayfadaki özeti bilinen satır içi bloklardan çalışır.
CSP_TEMPLATE = (
    "default-src 'self'; script-src 'self'{script_hashes}; "
    "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)

_MESSAGES = {
    "not_found": "İstenen API adresi bulunamadı.",
    "method_not_allowed": "Bu API adresinde bu istek yöntemi kullanılamaz.",
    "invalid_request": "İstek parametreleri geçersiz.",
    "forbidden_origin": "İstek yalnız yerel adresten kabul edilir.",
    "payload_too_large": "İstek gövdesi izin verilen boyutu aşıyor.",
    "api_unavailable": "Yerel API'ye erişilemiyor.",
    "api_timeout": "Yerel API yanıtı zaman aşımına uğradı.",
    "redirect_rejected": "Yerel API yönlendirmesi kabul edilmedi.",
    "invalid_response": "Yerel API cevabı geçersiz.",
}


def _error(status: int, code: str, headers: dict[str, str] | None = None):
    return JSONResponse(
        {"detail": {"code": code, "message": _MESSAGES[code]}},
        status_code=status,
        headers={**ERROR_HEADERS, **(headers or {})},
    )


def _is_api_path(path: str) -> bool:
    return path in API_EXACT_PATHS or path == "/api" or path.startswith("/api/")


def _allowed_methods(path: str) -> tuple[str, ...]:
    for pattern, methods in PRIVATE_ROUTES:
        if pattern.fullmatch(path):
            return methods
    return ("GET",)


def is_local_origin(host: str, origin: str | None) -> bool:
    """İstek bu adresten açılmış sayfadan mı (veya tarayıcı dışı araçtan mı).

    Başka bir sitenin sayfası farklı `Origin`, 127.0.0.1'e çevrilmiş yabancı
    alan adı farklı `Host` gönderir. API aynı kuralı kendi içinde de uygular;
    ancak ağ geçidi `Origin` başlığını iletmediği için denetim burada da gerekir.
    """
    host = host.lower()
    name, _, port = host.partition(":")
    return (
        name in LOCAL_HOSTNAMES
        and (not port or port.isdecimal())
        and (origin is None or origin.lower() == f"http://{host}")
    )


async def _limited_body(request: Request) -> bytes | None:
    """İstek gövdesi; sınırı aşarsa tamamı okunmadan None."""
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_API_REQUEST_BYTES:
            return None
    return bytes(body)


def resolve_static(dist: Path, path: str) -> Path | None:
    """İstenen yolu `dist` içindeki sunulacak dosyaya çevirir; yoksa None.

    `dist` çözülmüş (resolve) mutlak yol olmalıdır. Gizli, klasör dışına çıkan
    veya Windows sürücü/ters bölü içeren yollar reddedilir.
    """
    parts = [part for part in path.split("/") if part]
    if any(part.startswith(".") or set(part) & {"\\", ":", "\x00"} for part in parts):
        return None
    index = dist / "index.html"
    if not parts:
        return index
    candidate = dist.joinpath(*parts).resolve()
    if not candidate.is_relative_to(dist):
        return None
    if candidate.is_file():
        return candidate
    # Uzantısız yol arayüzün kendi sayfasıdır (React Router açar); uzantılı
    # eksik dosyaya HTML vermek tarayıcıda yanlış türde içerik olurdu.
    return None if "." in parts[-1] else index


def content_security_policy(html: str) -> str:
    hashes = "".join(
        " 'sha256-{}'".format(
            base64.b64encode(
                hashlib.sha256(match["body"].encode("utf-8")).digest()
            ).decode("ascii")
        )
        for match in INLINE_SCRIPT.finditer(html)
        if "src=" not in match["attrs"].lower()
    )
    return CSP_TEMPLATE.format(script_hashes=hashes)


async def _forward(request: Request, path: str) -> Response:
    methods = _allowed_methods(path)
    if request.method not in methods:
        return _error(405, "method_not_allowed", {"allow": ", ".join(methods)})
    if path not in API_EXACT_PATHS and not API_PATH.fullmatch(path):
        return _error(404, "not_found")
    if PRIVATE_AREA.fullmatch(path) and not is_local_origin(
        request.headers.get("host", ""), request.headers.get("origin")
    ):
        return _error(403, "forbidden_origin")
    query = request.scope.get("query_string", b"")
    if len(query) > MAX_QUERY_BYTES:
        return _error(422, "invalid_request")
    headers = {
        name: value
        for name in FORWARDED_REQUEST_HEADERS
        if (value := request.headers.get(name)) is not None
    }
    if len(headers.get("if-none-match", "")) > MAX_IF_NONE_MATCH_LENGTH:
        del headers["if-none-match"]
    content = None
    if request.method != "GET":
        for name in FORWARDED_WRITE_HEADERS:
            if (value := request.headers.get(name)) is not None:
                if len(value) > MAX_WRITE_HEADER_LENGTH:
                    return _error(422, "invalid_request")
                headers[name] = value
        content = await _limited_body(request)
        if content is None:
            return _error(413, "payload_too_large")

    client: httpx.AsyncClient = request.app.state.api_client
    try:
        url = httpx.URL(API_BASE_URL + path, query=query)
    except (httpx.InvalidURL, UnicodeError):
        return _error(422, "invalid_request")
    # Hedef yalnız yol ve sorgudan kurulur; yine de sabit adrese gidildiği
    # gönderimden önce doğrulanır.
    if (url.scheme, url.host, url.port) != API_ORIGIN or url.path != path:
        return _error(404, "not_found")

    try:
        upstream = await client.send(
            client.build_request(request.method, url, headers=headers, content=content),
            stream=True,
        )
    except httpx.TimeoutException:
        return _upstream_failure(504, "api_timeout", path, "timeout")
    except httpx.RequestError as exc:
        return _upstream_failure(502, "api_unavailable", path, type(exc).__name__)
    try:
        if 300 <= upstream.status_code < 400 and upstream.status_code != 304:
            return _upstream_failure(502, "redirect_rejected", path, "redirect")
        body = bytearray()
        async for chunk in upstream.aiter_bytes():
            body += chunk
            if len(body) > MAX_API_RESPONSE_BYTES:
                return _upstream_failure(502, "invalid_response", path, "too_large")
    except httpx.TimeoutException:
        return _upstream_failure(504, "api_timeout", path, "timeout")
    except httpx.RequestError as exc:
        return _upstream_failure(502, "api_unavailable", path, type(exc).__name__)
    finally:
        await upstream.aclose()

    forwarded = {
        name: upstream.headers[name]
        for name in FORWARDED_RESPONSE_HEADERS
        if name in upstream.headers
    }
    # Yeni kaydın adresi yalnız API'nin kendi göreli yolu ise iletilir.
    location = upstream.headers.get("location", "")
    if upstream.status_code in (201, 202) and API_PATH.fullmatch(location):
        forwarded["location"] = location
    return Response(
        bytes(body),
        status_code=upstream.status_code,
        headers={**ERROR_HEADERS, **forwarded},
    )


def _upstream_failure(status: int, code: str, path: str, reason: str) -> Response:
    logger.warning(
        "gateway_upstream_error path=%s status=%d code=%s reason=%s",
        path,
        status,
        code,
        reason,
    )
    return _error(status, code)


def _not_found_page() -> Response:
    return PlainTextResponse(
        "Sayfa bulunamadı.", status_code=404, headers=ERROR_HEADERS
    )


async def _static(request: Request, path: str) -> Response:
    if request.method not in ("GET", "HEAD"):
        return PlainTextResponse(
            "Bu adreste yalnız GET kullanılabilir.",
            status_code=405,
            headers={**ERROR_HEADERS, "allow": "GET, HEAD"},
        )
    if path == "/_web" or path.startswith("/_web/"):
        return _not_found_page()
    dist: Path = request.app.state.dist_dir
    if not (dist / "index.html").is_file():
        return _dist_missing()
    target = resolve_static(dist, path)
    if target is None:
        return _not_found_page()
    if target.suffix == ".html":
        html = target.read_text(encoding="utf-8")
        return Response(
            html,
            media_type=MEDIA_TYPES[".html"],
            headers={
                **COMMON_HEADERS,
                "cache-control": "no-cache",
                "content-security-policy": content_security_policy(html),
            },
        )
    relative = target.relative_to(dist)
    cache = ASSET_CACHE if relative.parts[0] == "assets" else "no-cache"
    return FileResponse(
        target,
        media_type=MEDIA_TYPES.get(target.suffix.lower(), "application/octet-stream"),
        headers={**COMMON_HEADERS, "cache-control": cache},
    )


def _dist_missing() -> Response:
    return PlainTextResponse(
        "Web arayüzü derlenmemiş: index.html bulunamadı.",
        status_code=503,
        headers=ERROR_HEADERS,
    )


async def _dispatch(request: Request) -> Response:
    path = request.scope["path"]
    if _is_api_path(path):
        return await _forward(request, path)
    return await _static(request, path)


async def _health(request: Request) -> Response:
    if not (request.app.state.dist_dir / "index.html").is_file():
        return _dist_missing()
    return PlainTextResponse("ok", headers=ERROR_HEADERS)


def create_gateway(
    *,
    dist_dir: Path | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Starlette:
    """Ağ geçidi uygulamasını kurar; `transport` yalnız testlerde verilir."""
    dist = Path(dist_dir or os.environ.get("WEB_DIST_DIR") or DEFAULT_DIST_DIR)

    @asynccontextmanager
    async def lifespan(app: Starlette) -> AsyncIterator[None]:
        async with httpx.AsyncClient(
            trust_env=False,
            follow_redirects=False,
            timeout=httpx.Timeout(15, connect=3, write=3, pool=3),
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=4),
            transport=transport,
        ) as client:
            app.state.api_client = client
            yield

    app = Starlette(
        routes=[
            Route("/_web/health", _health, methods=["GET"]),
            Route(
                "/{path:path}",
                _dispatch,
                methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            ),
        ],
        lifespan=lifespan,
    )
    app.state.dist_dir = dist.resolve()
    return app
