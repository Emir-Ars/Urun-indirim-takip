"""Salt okunur API'de zayıf ETag ve If-None-Match ile gövdesiz 304."""

import json
import re
from datetime import timedelta

import pytest
from psycopg_pool import PoolTimeout

from app.api import main
from app.api.caching import compute_etag, etag_matches
from tests.support.read_world import KEY, START, add_run

ETAG = re.compile(r'^W/"[0-9a-f]{32}"$')
DELIVERY = "/api/v1/delivery"
PRODUCT = f"/api/v1/products/{KEY}"


def body(**fields):
    data = {"value": 1, "generated_at": "2026-12-02T12:00:00Z"}
    data.update(fields)
    return json.dumps(data).encode()


def test_etag_ignores_request_time_fields_at_any_depth():
    first = body(price_age_seconds=10.0, items=[{"generated_at": "a", "x": 1}])
    second = body(
        generated_at="2027-01-01T00:00:00Z",
        price_age_seconds=99.5,
        items=[{"generated_at": "b", "x": 1}],
    )
    assert ETAG.fullmatch(compute_etag(first))
    assert compute_etag(first) == compute_etag(second)


@pytest.mark.parametrize(
    "change",
    [dict(value=2), dict(is_stale=True), dict(items=[{"x": 2}]), dict(extra=None)],
)
def test_etag_changes_when_data_or_staleness_changes(change):
    assert compute_etag(body()) != compute_etag(body(**change))


def test_etag_does_not_depend_on_key_order_or_spacing():
    assert compute_etag(b'{"a": 1, "b": [1, 2]}') == compute_etag(b'{"b":[1,2],"a":1}')


@pytest.mark.parametrize("raw", [b"", b"{not json", b"\xff\xfe"])
def test_non_json_body_gets_no_etag(raw):
    assert compute_etag(raw) is None


@pytest.mark.parametrize(
    "header, expected",
    [
        (None, False),
        ("", False),
        ('W/"abc"', True),
        ('"abc"', True),
        ('"x", W/"abc"', True),
        ('  W/"abc"  ', True),
        ("*", True),
        (" * ", True),
        ('W/"abd"', False),
        ("abc", False),
    ],
)
def test_if_none_match_uses_weak_comparison(header, expected):
    assert etag_matches(header, 'W/"abc"') is expected


def test_successful_api_response_gets_etag_and_revalidation_header(stub):
    _, client = stub
    response = client.get(DELIVERY)
    assert response.status_code == 200
    assert ETAG.fullmatch(response.headers["ETag"])
    assert response.headers["Cache-Control"] == "no-cache"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.json()["mode"] in ("local", "delivery")


def test_matching_etag_returns_empty_304_with_headers(stub, monkeypatch):
    _, client = stub
    monkeypatch.delenv("DELIVERY_MANIFEST_PATH", raising=False)
    first = client.get(DELIVERY)
    etag = first.headers["ETag"]
    for header in (etag, etag.removeprefix("W/"), f'"x", {etag}', "*"):
        response = client.get(DELIVERY, headers={"If-None-Match": header})
        assert response.status_code == 304
        assert response.content == b""
        assert response.headers["ETag"] == etag
        assert response.headers["Cache-Control"] == "no-cache"
        assert response.headers["X-Frame-Options"] == "DENY"
        assert len(response.headers["X-Request-ID"]) == 12
        assert response.headers["X-Request-ID"] != first.headers["X-Request-ID"]
        assert "content-type" not in response.headers


def test_stale_etag_returns_full_body(stub, monkeypatch):
    _, client = stub
    monkeypatch.delenv("DELIVERY_MANIFEST_PATH", raising=False)
    response = client.get(DELIVERY, headers={"If-None-Match": 'W/"' + "0" * 32 + '"'})
    assert response.status_code == 200
    assert response.json()["verified"] is False


@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/livez"),
        ("GET", "/openapi.json"),
        ("GET", "/api/v1/products/summary?limit=0"),
        ("GET", "/api/v1/yok"),
        ("GET", "/api/v1/products/BAD-KEY"),
        ("POST", DELIVERY),
    ],
)
def test_non_cacheable_responses_keep_no_store_and_ignore_if_none_match(
    stub, method, path
):
    _, client = stub
    response = client.request(method, path, headers={"If-None-Match": "*"})
    assert response.status_code != 304
    assert "ETag" not in response.headers
    assert response.headers["Cache-Control"] == "no-store"


def test_database_error_is_not_turned_into_304(stub):
    pool, client = stub
    etag = client.get("/api/v1/products").headers["ETag"]
    pool.failure = PoolTimeout("bağlantı yok")
    response = client.get("/api/v1/products", headers={"If-None-Match": etag})
    assert response.status_code == 503
    assert "ETag" not in response.headers
    assert response.headers["Cache-Control"] == "no-store"


def test_product_etag_survives_time_and_changes_with_new_run(
    client, world, monkeypatch
):
    add_run(world, START, {"a": ("offer", 10001), "b": "sold_out", "c": "sold_out"})
    monkeypatch.setattr(main, "utc_now", lambda: START + timedelta(hours=1))
    first = client.get(PRODUCT)
    etag = first.headers["ETag"]
    monkeypatch.setattr(main, "utc_now", lambda: START + timedelta(hours=2))
    later = client.get(PRODUCT)
    assert later.json()["price_age_seconds"] != first.json()["price_age_seconds"]
    assert later.headers["ETag"] == etag
    assert client.get(PRODUCT, headers={"If-None-Match": etag}).status_code == 304

    add_run(
        world,
        START + timedelta(hours=1, minutes=30),
        {"a": ("offer", 9001), "b": "sold_out", "c": "sold_out"},
    )
    changed = client.get(PRODUCT, headers={"If-None-Match": etag})
    assert changed.status_code == 200
    assert changed.json()["best_offer"]["current_price"] == 9001
    assert changed.headers["ETag"] != etag


def test_product_etag_changes_when_price_becomes_stale(client, world, monkeypatch):
    add_run(world, START, {"a": ("offer", 10001), "b": "sold_out", "c": "sold_out"})
    monkeypatch.setattr(main, "utc_now", lambda: START + timedelta(hours=1))
    etag = client.get(PRODUCT).headers["ETag"]
    monkeypatch.setattr(main, "utc_now", lambda: START + timedelta(hours=20))
    response = client.get(PRODUCT, headers={"If-None-Match": etag})
    assert response.status_code == 200
    assert response.json()["is_stale"] is True
