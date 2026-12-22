"""Web ağ geçidi: sabit API hedefi, yol sınırları, başlık aktarımı ve statik sunum.

Gerçek API'ye gidilmez: HTTPX `MockTransport` her isteği kaydeder ve sahte
cevap döner. Derlenmiş arayüz yerine geçici bir `dist` klasörü kurulur.
"""

import ast
import base64
import hashlib
from pathlib import Path

import httpx
import pytest
from starlette.testclient import TestClient

import app.web_gateway as gateway
from app.web_gateway import content_security_policy, create_gateway, resolve_static

THEME_SCRIPT = "\n      document.documentElement.dataset.tema = 'acik';\n    "
INDEX_HTML = (
    "<!doctype html><html><head>"
    f"<script>{THEME_SCRIPT}</script>"
    '<script type="module" crossorigin src="/assets/app-abc123.js"></script>'
    "</head><body><div id=root></div></body></html>"
)


@pytest.fixture
def dist(tmp_path):
    root = tmp_path / "dist"
    (root / "assets").mkdir(parents=True)
    (root / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (root / "assets" / "app-abc123.js").write_text("console.log(1);", encoding="utf-8")
    (root / "assets" / "app-abc123.css").write_text("body{}", encoding="utf-8")
    (root / "favicon.svg").write_text("<svg/>", encoding="utf-8")
    (root / ".gizli").write_text("gizli", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("dist dışı", encoding="utf-8")
    return root.resolve()


def json_reply(request, status=200, body=b'{"ok":true}', headers=None):
    return httpx.Response(
        status,
        content=body,
        headers={
            "content-type": "application/json",
            "cache-control": "no-cache",
            "etag": 'W/"abc"',
            "x-request-id": "r123",
            "x-content-type-options": "nosniff",
            "x-frame-options": "DENY",
            "referrer-policy": "no-referrer",
            "set-cookie": "iletilmemeli=1",
            "server": "uvicorn",
            **(headers or {}),
        },
        request=request,
    )


class Upstream:
    """Sahte API: gelen istekleri kaydeder, verilen işleyiciyle cevap üretir."""

    def __init__(self, handler=None):
        self.requests = []
        self.handler = handler or json_reply

    def __call__(self, request):
        self.requests.append(request)
        return self.handler(request)


@pytest.fixture
def make_client(dist):
    opened = []

    def make(handler=None, dist_dir=dist):
        upstream = Upstream(handler)
        app = create_gateway(dist_dir=dist_dir, transport=httpx.MockTransport(upstream))
        client = TestClient(app, follow_redirects=False)
        client.__enter__()
        opened.append(client)
        return client, upstream

    yield make
    for client in opened:
        client.__exit__(None, None, None)


# --- API iletimi ---------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/health",
        "/livez",
        "/openapi.json",
        "/docs",
        "/redoc",
        "/api/v1/status",
        "/api/v1/products/apple_iphone_15_128gb",
        "/api/v1/products/apple_iphone_15_128gb/prediction",
        "/api/v1/products/apple_iphone_15_128gb/shadow-preview",
        "/api/v1/products/apple_iphone_15_128gb/offers",
        "/api/v1/products/apple_iphone_15_128gb/history",
        "/api/v1/products/apple_iphone_15_128gb/cimri-history",
        "/api/v1/products/apple_iphone_15_128gb/statistics",
        "/api/v1/brands",
        "/api/v1/platforms",
        "/api/v1/seller/overview",
        "/api/v1/seller/products/apple_iphone_15_128gb/pricing-advice",
    ],
)
def test_allowed_api_paths_go_to_fixed_local_api(make_client, path):
    client, upstream = make_client()
    response = client.get(path)
    assert response.status_code == 200
    assert response.json() == {"ok": True}
    [sent] = upstream.requests
    assert (sent.url.scheme, sent.url.host, sent.url.port) == (
        "http",
        "127.0.0.1",
        8000,
    )
    assert sent.url.path == path
    assert sent.method == "GET"


@pytest.mark.parametrize(
    "path_and_query",
    [
        "/api/v1/products/apple_iphone_15_128gb/offers"
        "?platform=trendyol&include_outliers=false",
        "/api/v1/products/apple_iphone_15_128gb/history?days=7",
        "/api/v1/products/apple_iphone_15_128gb/cimri-history?days=90",
        "/api/v1/seller/products/apple_iphone_15_128gb/pricing-advice"
        "?platform=trendyol&cost_inc_vat_kurus=3500000&commission_rate=0.07",
    ],
)
def test_subresource_queries_are_forwarded_unchanged(make_client, path_and_query):
    client, upstream = make_client()
    client.get(path_and_query)
    path, query = path_and_query.split("?")
    [sent] = upstream.requests
    assert sent.url.path == path
    assert sent.url.query == query.encode()


def test_query_string_is_passed_unchanged(make_client):
    client, upstream = make_client()
    client.get("/api/v1/products/apple_iphone_15_128gb?history_days=30&cimri_days=7")
    assert upstream.requests[0].url.query == b"history_days=30&cimri_days=7"


def test_host_header_cannot_change_target(make_client):
    client, upstream = make_client()
    client.get("/api/v1/status", headers={"host": "evil.example:9999"})
    sent = upstream.requests[0]
    assert (sent.url.host, sent.url.port) == ("127.0.0.1", 8000)
    assert sent.headers["host"] == "127.0.0.1:8000"


@pytest.mark.parametrize(
    "path",
    [
        "/api",
        "/api/",
        "/api/v2/status",
        "/api/v1",
        "/api/v1/",
        "/api/v1/products/",
        "/api/v1//status",
        "/api/v1/products/a.b",
        "/api/v1/%2e%2e/%2e%2e/health",
        "/api/v1/products/%5c..",
        "/api/v1/products/x%3Ay",
        "/api/v1/products/%C3%A7",
    ],
)
def test_paths_outside_allowlist_never_reach_api(make_client, path):
    client, upstream = make_client()
    response = client.get(path)
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "not_found"
    assert upstream.requests == []


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE", "HEAD"])
@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/status",
        "/api/v1/seller/overview",
        "/api/v1/seller/products/apple_iphone_15_128gb/pricing-advice",
    ],
)
def test_api_accepts_only_get(make_client, method, path):
    client, upstream = make_client()
    response = client.request(method, path)
    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
    if method != "HEAD":
        assert response.json()["detail"]["code"] == "method_not_allowed"
    assert upstream.requests == []


def test_long_query_is_rejected_before_api(make_client, monkeypatch):
    monkeypatch.setattr(gateway, "MAX_QUERY_BYTES", 10)
    client, upstream = make_client()
    response = client.get("/api/v1/runs?limit=12345678")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_request"
    assert upstream.requests == []


def test_only_conditional_and_accept_headers_are_forwarded(make_client):
    client, upstream = make_client()
    client.get(
        "/api/v1/status",
        headers={
            "accept": "application/json",
            "if-none-match": 'W/"abc"',
            "cookie": "oturum=gizli",
            "authorization": "Bearer gizli",
            "x-forwarded-for": "10.0.0.1",
            "x-request-id": "istemci",
        },
    )
    sent = upstream.requests[0].headers
    assert sent["accept"] == "application/json"
    assert sent["if-none-match"] == 'W/"abc"'
    for name in ("cookie", "authorization", "x-forwarded-for", "x-request-id"):
        assert name not in sent


def test_oversized_if_none_match_is_dropped(make_client):
    client, upstream = make_client()
    client.get("/api/v1/status", headers={"if-none-match": "x" * 600})
    assert "if-none-match" not in upstream.requests[0].headers


def test_response_headers_are_limited_to_allowlist(make_client):
    client, _ = make_client()
    response = client.get("/api/v1/status")
    assert response.headers["etag"] == 'W/"abc"'
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["x-request-id"] == "r123"
    assert response.headers["x-frame-options"] == "DENY"
    assert "set-cookie" not in response.headers
    assert "server" not in response.headers


def test_not_modified_passes_through_without_body(make_client):
    def not_modified(request):
        return httpx.Response(
            304, headers={"etag": 'W/"abc"', "cache-control": "no-cache"}
        )

    client, _ = make_client(not_modified)
    response = client.get("/api/v1/status", headers={"if-none-match": 'W/"abc"'})
    assert response.status_code == 304
    assert response.content == b""
    assert response.headers["etag"] == 'W/"abc"'


def test_api_error_status_and_body_pass_through(make_client):
    body = (
        b'{"detail":{"code":"product_not_found","message":"Telefon bulunamad\\u0131."}}'
    )
    client, _ = make_client(
        lambda request: json_reply(request, 404, body, {"cache-control": "no-store"})
    )
    response = client.get("/api/v1/products/yok")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "product_not_found"
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "error, status, code",
    [
        (httpx.ConnectError("kapalı"), 502, "api_unavailable"),
        (httpx.ReadTimeout("yavaş"), 504, "api_timeout"),
        (httpx.ConnectTimeout("yavaş"), 504, "api_timeout"),
    ],
)
def test_unreachable_api_returns_gateway_error(make_client, error, status, code):
    def fail(request):
        raise error

    client, _ = make_client(fail)
    response = client.get("/api/v1/status")
    assert response.status_code == status
    assert response.json() == {
        "detail": {"code": code, "message": gateway._MESSAGES[code]}
    }
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_api_redirect_is_not_followed_or_forwarded(make_client, status):
    client, upstream = make_client(
        lambda request: httpx.Response(status, headers={"location": "http://evil/"})
    )
    response = client.get("/api/v1/status")
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "redirect_rejected"
    assert "location" not in response.headers
    assert len(upstream.requests) == 1


def test_oversized_api_response_is_rejected(make_client, monkeypatch):
    monkeypatch.setattr(gateway, "MAX_API_RESPONSE_BYTES", 8)
    client, _ = make_client(lambda request: json_reply(request, body=b"x" * 9))
    response = client.get("/api/v1/status")
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "invalid_response"


def test_api_client_settings(make_client):
    client, _ = make_client()
    api_client = client.app.state.api_client
    assert api_client.trust_env is False
    assert api_client.follow_redirects is False
    assert api_client.timeout == httpx.Timeout(15, connect=3, write=3, pool=3)


# --- Satıcı ve iş yolları --------------------------------------------------------

JOB = "3f0c7a52-1b1e-4d0c-9a55-0d5f1c2b3a4d"
LOCAL = {"host": "127.0.0.1:8504", "origin": "http://127.0.0.1:8504"}
WRITES = [
    ("POST", "/api/v1/seller/listings"),
    ("PATCH", "/api/v1/seller/listings/7"),
    ("DELETE", "/api/v1/seller/listings/7"),
    ("PATCH", "/api/v1/seller/alerts/3"),
    ("POST", "/api/v1/seller/onboarding-jobs"),
    ("POST", f"/api/v1/jobs/{JOB}/cancel"),
]


@pytest.mark.parametrize("method, path", WRITES)
def test_allowed_write_is_forwarded_with_body_and_headers(make_client, method, path):
    client, upstream = make_client()
    response = client.request(
        method,
        path,
        content=b'{"a":1}',
        headers={
            **LOCAL,
            "content-type": "application/json",
            "if-match": '"3"',
            "idempotency-key": "anahtar-1",
            "cookie": "oturum=gizli",
            "authorization": "Bearer gizli",
        },
    )
    assert response.status_code == 200
    [sent] = upstream.requests
    assert (sent.method, sent.url.path, sent.content) == (method, path, b'{"a":1}')
    assert (sent.url.host, sent.url.port) == ("127.0.0.1", 8000)
    assert sent.headers["host"] == "127.0.0.1:8000"
    assert sent.headers["content-type"] == "application/json"
    assert sent.headers["if-match"] == '"3"'
    assert sent.headers["idempotency-key"] == "anahtar-1"
    for name in ("cookie", "authorization", "origin"):
        assert name not in sent.headers


@pytest.mark.parametrize(
    "method, path, allow",
    [
        ("PUT", "/api/v1/seller/listings", "GET, POST"),
        ("DELETE", "/api/v1/seller/listings", "GET, POST"),
        ("POST", "/api/v1/seller/listings/7", "GET, PATCH, DELETE"),
        ("DELETE", "/api/v1/seller/alerts/3", "PATCH"),
        ("GET", "/api/v1/seller/onboarding-jobs", "POST"),
        ("POST", "/api/v1/jobs", "GET"),
        ("DELETE", f"/api/v1/jobs/{JOB}", "GET"),
        # Biçimi tutmayan kimlik yazma yolu sayılmaz.
        ("PATCH", "/api/v1/seller/listings/0", "GET"),
        ("PATCH", "/api/v1/seller/listings/abc", "GET"),
        ("POST", "/api/v1/jobs/abc/cancel", "GET"),
        ("OPTIONS", "/api/v1/seller/listings", "GET, POST"),
    ],
)
def test_other_methods_never_reach_api(make_client, method, path, allow):
    client, upstream = make_client()
    response = client.request(method, path, headers=LOCAL)
    assert response.status_code == 405
    assert response.headers["allow"] == allow
    assert upstream.requests == []


@pytest.mark.parametrize(
    "headers",
    [
        {"host": "evil.example", "origin": "http://evil.example"},
        {"host": "127.0.0.1:8504", "origin": "http://evil.example"},
        {"host": "127.0.0.1:8504", "origin": "https://127.0.0.1:8504"},
        {"host": "127.0.0.1:8504", "origin": "http://127.0.0.1:9999"},
        {"host": "127.0.0.1:8504", "origin": "null"},
        {"host": "127.0.0.1.evil.example:8504"},
    ],
)
def test_foreign_pages_cannot_use_seller_routes(make_client, headers):
    client, upstream = make_client()
    # API'nin aynı kayıt sayacağı farklı yazımlar da (007, büyük harf) denetlenir.
    reads = (
        "/api/v1/seller/listings",
        "/api/v1/seller/listings/7",
        "/api/v1/seller/listings/007",
        "/api/v1/seller/alerts",
        "/api/v1/jobs",
        f"/api/v1/jobs/{JOB.upper()}",
        f"/api/v1/jobs/{JOB.replace('-', '')}",
    )
    for method, path in [*WRITES, *(("GET", path) for path in reads)]:
        response = client.request(method, path, headers=headers)
        assert response.status_code == 403
        assert response.json()["detail"]["code"] == "forbidden_origin"
    assert upstream.requests == []


@pytest.mark.parametrize(
    "headers",
    [
        {"host": "localhost:8503", "origin": "http://localhost:8503"},
        {"host": "127.0.0.1"},
    ],
)
def test_local_page_and_local_tools_can_use_seller_routes(make_client, headers):
    client, upstream = make_client()
    assert client.get("/api/v1/jobs", headers=headers).status_code == 200
    assert client.post(WRITES[0][1], headers=headers).status_code == 200
    assert len(upstream.requests) == 2


def test_large_body_and_long_header_are_rejected_before_api(make_client):
    client, upstream = make_client()
    path = "/api/v1/seller/listings"
    limit = gateway.MAX_API_REQUEST_BYTES
    large = client.post(path, content=b"x" * (limit + 1), headers=LOCAL)
    assert large.status_code == 413
    assert large.json()["detail"]["code"] == "payload_too_large"
    long = client.post(path, headers={**LOCAL, "idempotency-key": "x" * 201})
    assert long.status_code == 422
    assert upstream.requests == []
    assert client.post(path, content=b"x" * limit, headers=LOCAL).status_code == 200


@pytest.mark.parametrize(
    "status, location, forwarded",
    [
        (201, "/api/v1/seller/listings/7", True),
        (202, f"/api/v1/jobs/{JOB}", True),
        (201, "http://evil.example/api/v1/x", False),
        (201, "//evil.example/api/v1/x", False),
        (200, "/api/v1/seller/listings/7", False),
    ],
)
def test_only_own_relative_location_is_forwarded(
    make_client, status, location, forwarded
):
    client, _ = make_client(
        lambda request: json_reply(
            request, status, headers={"location": location, "retry-after": "3"}
        )
    )
    response = client.post(WRITES[0][1], headers=LOCAL)
    assert response.status_code == status
    assert response.headers.get("location") == (location if forwarded else None)
    assert response.headers["retry-after"] == "3"


def test_empty_delete_answer_passes_through(make_client):
    client, _ = make_client(lambda request: httpx.Response(204))
    response = client.delete("/api/v1/seller/listings/7", headers=LOCAL)
    assert (response.status_code, response.content) == (204, b"")


def test_read_requests_do_not_carry_write_headers(make_client):
    client, upstream = make_client()
    client.get("/api/v1/jobs", headers={**LOCAL, "if-match": '"1"'})
    assert "if-match" not in upstream.requests[0].headers


# --- Statik arayüz -------------------------------------------------------------


def test_index_has_csp_with_inline_script_hash(make_client):
    client, upstream = make_client()
    response = client.get("/")
    assert response.status_code == 200
    assert response.text == INDEX_HTML
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    assert response.headers["cache-control"] == "no-cache"
    expected = base64.b64encode(hashlib.sha256(THEME_SCRIPT.encode()).digest()).decode()
    csp = response.headers["content-security-policy"]
    assert f"script-src 'self' 'sha256-{expected}';" in csp
    assert "frame-ancestors 'none'" in csp
    assert response.headers["x-content-type-options"] == "nosniff"
    assert upstream.requests == []


def test_csp_ignores_external_scripts():
    html = '<script src="/a.js"></script><SCRIPT type="module" SRC="/b.js"></SCRIPT>'
    assert "sha256" not in content_security_policy(html)


@pytest.mark.parametrize(
    "path", ["/telefon/apple_iphone_15_128gb", "/karsilastir", "/sistem"]
)
def test_spa_routes_return_index(make_client, path):
    client, _ = make_client()
    response = client.get(path, params={"keys": "a,b"})
    assert response.status_code == 200
    assert response.text == INDEX_HTML


@pytest.mark.parametrize(
    "path, media_type, cache",
    [
        (
            "/assets/app-abc123.js",
            "text/javascript; charset=utf-8",
            gateway.ASSET_CACHE,
        ),
        ("/assets/app-abc123.css", "text/css; charset=utf-8", gateway.ASSET_CACHE),
        ("/favicon.svg", "image/svg+xml", "no-cache"),
    ],
)
def test_static_files_have_fixed_type_and_cache(make_client, path, media_type, cache):
    client, _ = make_client()
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"] == media_type
    assert response.headers["cache-control"] == cache
    assert response.headers["x-content-type-options"] == "nosniff"
    head = client.head(path)
    assert head.status_code == 200
    assert head.content == b""


@pytest.mark.parametrize(
    "path",
    [
        "/assets/yok.js",
        "/.gizli",
        "/assets/.gizli",
        "/%2e%2e/secret.txt",
        "/assets/%2e%2e/%2e%2e/secret.txt",
        "/%5c..%5csecret.txt",
        "/C:%5cWindows%5cwin.ini",
        "/_web/baska",
    ],
)
def test_missing_hidden_or_escaping_paths_return_404(make_client, path):
    client, _ = make_client()
    response = client.get(path)
    assert response.status_code == 404
    assert "dist dışı" not in response.text
    assert "<html" not in response.text


@pytest.mark.parametrize(
    "path",
    [
        "../secret.txt",
        "/assets/../../secret.txt",
        "/../../secret.txt",
        "/..",
        "/./index.html",
        "/assets\\..\\..\\secret.txt",
        "/C:/Windows/win.ini",
        "/index.html\x00.js",
    ],
)
def test_resolve_static_rejects_traversal(dist, path):
    assert resolve_static(dist, path) is None


def test_resolve_static_rejects_symlink_outside_dist(dist):
    link = dist / "dis"
    try:
        link.symlink_to(dist.parent / "secret.txt")
    except OSError:
        pytest.skip("Bu sistemde sembolik bağlantı oluşturulamıyor")
    assert resolve_static(dist, "/dis") is None


def test_resolve_static_maps_root_and_routes_to_index(dist):
    assert resolve_static(dist, "/") == dist / "index.html"
    assert resolve_static(dist, "/telefon/x") == dist / "index.html"
    assert resolve_static(dist, "/assets/app-abc123.js") == (
        dist / "assets" / "app-abc123.js"
    )


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
def test_static_accepts_only_get_and_head(make_client, method):
    client, _ = make_client()
    response = client.request(method, "/")
    assert response.status_code == 405
    assert response.headers["allow"] == "GET, HEAD"


# --- Sağlık ve eksik derleme ---------------------------------------------------


def test_health_reports_ok_when_dist_exists(make_client):
    client, upstream = make_client()
    response = client.get("/_web/health")
    assert (response.status_code, response.text) == (200, "ok")
    assert upstream.requests == []


def test_missing_dist_makes_health_and_pages_unavailable(make_client, tmp_path):
    client, upstream = make_client(dist_dir=tmp_path / "yok")
    assert client.get("/_web/health").status_code == 503
    assert client.get("/").status_code == 503
    assert client.get("/telefon/x").status_code == 503
    # API iletimi arayüz derlemesinden bağımsızdır.
    assert client.get("/api/v1/status").status_code == 200
    assert len(upstream.requests) == 1


def test_dist_directory_comes_from_environment(monkeypatch, dist):
    monkeypatch.setenv("WEB_DIST_DIR", str(dist))
    assert create_gateway().state.dist_dir == dist
    monkeypatch.setenv("WEB_DIST_DIR", "")
    assert create_gateway().state.dist_dir == gateway.DEFAULT_DIST_DIR


# --- Mimari sınır ----------------------------------------------------------------


def test_gateway_does_not_import_database_or_project_modules():
    # Ağ geçidi yalnız iletir ve dosya sunar; veritabanına ve API koduna bağlanmaz.
    source = Path(gateway.__file__).read_text(encoding="utf-8")
    modules = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.add("." * node.level + (node.module or ""))
    assert not any(
        module.startswith((".", "app", "psycopg", "fastapi")) for module in modules
    )
