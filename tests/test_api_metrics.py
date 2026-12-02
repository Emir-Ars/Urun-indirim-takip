"""Bellek içi API istek ölçümleri ve veritabanısız /api/v1/metrics ucu."""

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.api.metrics import (
    METRICS_ROUTE,
    UNMATCHED_ROUTE,
    WINDOW_SIZE,
    RequestMetrics,
    percentile,
)
from app.api.schemas import MetricsResponse
from app.database import read

URL = "/api/v1/metrics"
NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


def endpoint(body, route, method="GET"):
    matches = [
        item
        for item in body["endpoints"]
        if (item["route"], item["method"]) == (route, method)
    ]
    assert len(matches) == 1, body["endpoints"]
    return matches[0]


@pytest.mark.parametrize(
    "values, expected",
    [([7.0], 7.0), ([5.0, 1.0], 5.0), ([float(i) for i in range(1, 21)], 19.0)],
)
def test_percentile_uses_nearest_rank(values, expected):
    assert percentile(values, 0.95) == expected


def test_empty_metrics_are_valid_and_have_no_ratio():
    snapshot = RequestMetrics(NOW).snapshot(NOW + timedelta(seconds=5))
    response = MetricsResponse.model_validate(snapshot)
    assert response.total_requests == 0
    assert response.uptime_seconds == 5.0
    assert response.not_modified_ratio is None
    assert response.endpoints == ()


def test_record_groups_by_template_and_bounds_keys():
    recorder = RequestMetrics(NOW)
    recorder.record("GET", "/api/v1/products/{product_key}", 200, 10.0, True)
    recorder.record("GET", "/api/v1/products/{product_key}", 304, 2.0, True)
    recorder.record("GET", None, 404, 1.0, False)
    recorder.record("BREW", None, 405, 1.0, False)
    recorder.record("GET", METRICS_ROUTE, 200, 1.0, False)
    recorder.record("GET", "/livez", 503, -3.0, False)
    body = MetricsResponse.model_validate(recorder.snapshot(NOW)).model_dump()
    assert body["total_requests"] == 5
    assert (body["status_2xx"], body["status_3xx"]) == (1, 1)
    assert (body["status_4xx"], body["status_5xx"]) == (2, 1)
    assert (body["etag_responses"], body["not_modified"]) == (2, 1)
    assert body["not_modified_ratio"] == 0.5
    product = endpoint(body, "/api/v1/products/{product_key}")
    assert (product["count"], product["avg_ms"], product["p95_ms"]) == (2, 6.0, 10.0)
    assert endpoint(body, UNMATCHED_ROUTE, "OTHER")["count"] == 1
    assert endpoint(body, "/livez")["avg_ms"] == 0.0
    assert all(item["route"] != METRICS_ROUTE for item in body["endpoints"])


def test_duration_window_keeps_only_latest_requests():
    recorder = RequestMetrics(NOW)
    recorder.record("GET", "/livez", 200, 1000.0, False)
    for _ in range(WINDOW_SIZE):
        recorder.record("GET", "/livez", 200, 4.0, False)
    item = recorder.snapshot(NOW)["endpoints"][0]
    assert item["count"] == WINDOW_SIZE + 1
    assert item["window_count"] == WINDOW_SIZE
    assert (item["avg_ms"], item["p95_ms"]) == (4.0, 4.0)


@pytest.mark.parametrize(
    "change",
    [
        dict(total_requests=1),
        dict(not_modified=1),
        dict(not_modified_ratio=0.0),
        dict(window_size=0),
    ],
)
def test_inconsistent_metrics_response_is_rejected(change):
    snapshot = RequestMetrics(NOW).snapshot(NOW)
    with pytest.raises(ValidationError):
        MetricsResponse.model_validate({**snapshot, **change})


def test_metrics_endpoint_needs_no_database_and_is_not_cached(stub):
    pool, client = stub
    response = client.get(URL, headers={"If-None-Match": "*"})
    assert response.status_code == 200
    assert "ETag" not in response.headers
    assert response.headers["Cache-Control"] == "no-store"
    assert len(response.headers["X-Request-ID"]) == 12
    body = response.json()
    assert body["total_requests"] == 0 and body["endpoints"] == []
    assert body["window_size"] == WINDOW_SIZE
    assert pool.borrowed == 0


def test_metrics_count_real_requests_without_keys_or_parameters(stub, monkeypatch):
    _, client = stub
    monkeypatch.delenv("DELIVERY_MANIFEST_PATH", raising=False)
    etag = client.get("/api/v1/delivery").headers["ETag"]
    assert (
        client.get("/api/v1/delivery", headers={"If-None-Match": etag}).status_code
        == 304
    )
    assert client.get("/api/v1/products/gizli_urun_anahtari").status_code == 404
    assert client.get("/api/v1/products/GIZLI-KEY").status_code == 422
    assert client.get("/api/v1/yok", params={"gizli_param": "1"}).status_code == 404
    assert client.post("/api/v1/products").status_code == 405
    assert client.get("/livez").status_code == 200
    client.get(URL)
    response = client.get(URL)
    text = response.text
    for secret in ("gizli_urun_anahtari", "GIZLI-KEY", "gizli_param", "/api/v1/yok"):
        assert secret not in text
    body = response.json()
    assert body["total_requests"] == 7
    assert (body["status_2xx"], body["status_3xx"]) == (2, 1)
    assert (body["status_4xx"], body["status_5xx"]) == (4, 0)
    assert (body["etag_responses"], body["not_modified"]) == (2, 1)
    assert body["not_modified_ratio"] == 0.5
    assert endpoint(body, "/api/v1/delivery")["count"] == 2
    assert endpoint(body, "/api/v1/products/{product_key}")["count"] == 2
    assert endpoint(body, UNMATCHED_ROUTE)["count"] == 1
    assert endpoint(body, "/api/v1/products", "POST")["count"] == 1
    assert all(item["route"] != URL for item in body["endpoints"])
    assert all(item["p95_ms"] >= 0 for item in body["endpoints"])


def test_unhandled_error_is_counted_as_500(stub, monkeypatch):
    _, client = stub

    def broken(conn):
        raise RuntimeError("beklenmeyen")

    monkeypatch.setattr(read, "list_products", broken)
    assert client.get("/api/v1/products").status_code == 500
    body = client.get(URL).json()
    assert (body["total_requests"], body["status_5xx"]) == (1, 1)
    assert endpoint(body, "/api/v1/products")["count"] == 1


def test_metrics_route_is_documented_and_get_only(stub):
    _, client = stub
    operation = client.get("/openapi.json").json()["paths"][URL]["get"]
    assert operation["tags"] == ["Sağlık ve Sistem"]
    assert "parameters" not in operation
    assert client.post(URL).status_code == 405
