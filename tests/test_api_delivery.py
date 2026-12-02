"""Teslim kaydının ortak okunması ve veritabanısız /api/v1/delivery ucu."""

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.api.schemas import DeliveryResponse
from app.delivery import state
from app.delivery.state import MANIFEST_ENV, load_configured_state

URL = "/api/v1/delivery"
NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


def state_data(**updates):
    data = dict(
        format_version=1,
        status="complete",
        bundle_sha256="a1b2c3d4e5f6" + "a" * 52,
        code_sha256="b" * 64,
        code_commit="c" * 40,
        database="fiyat_takip",
        captured_at="2026-11-09T13:55:00Z",
        prepared_at="2026-11-09T14:00:00Z",
        display_enabled=False,
    )
    data.update(updates)
    return data


@pytest.fixture
def manifest(tmp_path, monkeypatch):
    path = tmp_path / "gizli_klasor" / ".delivery_ready.json"
    path.parent.mkdir()
    path.write_text(json.dumps(state_data()), encoding="utf-8")
    monkeypatch.setenv(MANIFEST_ENV, str(path))
    return path


def test_without_setting_the_file_is_never_read(monkeypatch):
    monkeypatch.delenv(MANIFEST_ENV, raising=False)
    monkeypatch.setattr(
        state, "load_state", lambda path: pytest.fail("Dosya okunmamalı")
    )
    assert load_configured_state() == (False, None)
    monkeypatch.setenv(MANIFEST_ENV, "")
    assert load_configured_state() == (False, None)


def test_valid_record_is_loaded(manifest):
    configured, record = load_configured_state()
    assert configured is True
    assert record.database == "fiyat_takip"
    assert record.captured_at == datetime(2026, 11, 9, 13, 55, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "content",
    [
        None,
        b"",
        b"{not json",
        b"\xff\xfe",
        json.dumps(state_data(status="partial")).encode(),
        json.dumps(state_data(extra=1)).encode(),
    ],
)
def test_missing_or_invalid_record_is_unverified_not_an_error(manifest, content):
    if content is None:
        manifest.unlink()
    else:
        manifest.write_bytes(content)
    assert load_configured_state() == (True, None)


def test_directory_instead_of_file_is_unverified(manifest, monkeypatch):
    monkeypatch.setenv(MANIFEST_ENV, str(manifest.parent))
    assert load_configured_state() == (True, None)


def test_local_endpoint_needs_no_database(stub, monkeypatch):
    pool, client = stub
    monkeypatch.delenv(MANIFEST_ENV, raising=False)
    response = client.get(URL)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert len(response.headers["X-Request-ID"]) == 12
    body = response.json()
    assert {key: value for key, value in body.items() if key != "generated_at"} == {
        "mode": "local",
        "verified": False,
        "database": None,
        "captured_at": None,
        "prepared_at": None,
        "code_commit": None,
        "bundle_sha256_short": None,
    }
    assert pool.borrowed == 0


def test_delivery_endpoint_returns_short_summary_without_paths(stub, manifest):
    pool, client = stub
    response = client.get(URL)
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "delivery" and body["verified"] is True
    assert body["database"] == "fiyat_takip"
    assert body["captured_at"] == "2026-11-09T13:55:00Z"
    assert body["prepared_at"] == "2026-11-09T14:00:00Z"
    assert body["code_commit"] == "c" * 40
    assert body["bundle_sha256_short"] == "a1b2c3d4e5f6"
    assert "gizli_klasor" not in response.text
    assert "b" * 64 not in response.text
    assert "a" * 52 not in response.text
    assert "display_enabled" not in body
    assert pool.borrowed == 0


def test_unreadable_record_is_reported_as_unverified(stub, manifest):
    _, client = stub
    manifest.write_text("{}", encoding="utf-8")
    body = client.get(URL).json()
    assert (body["mode"], body["verified"], body["captured_at"]) == (
        "delivery",
        False,
        None,
    )


def test_delivery_route_is_documented_and_get_only(stub):
    _, client = stub
    spec = client.get("/openapi.json").json()
    operation = spec["paths"][URL]["get"]
    assert operation["tags"] == ["Sağlık ve Sistem"]
    assert "parameters" not in operation
    assert client.post(URL).status_code == 405


@pytest.mark.parametrize(
    "fields",
    [
        dict(mode="local", verified=True),
        dict(mode="local", verified=False, database="fiyat_takip"),
        dict(mode="delivery", verified=False, code_commit="c" * 40),
        dict(mode="delivery", verified=True),
        dict(
            mode="delivery",
            verified=True,
            database="fiyat_takip",
            captured_at=NOW,
            prepared_at=NOW,
            code_commit="c" * 40,
            bundle_sha256_short="XYZ",
        ),
    ],
)
def test_inconsistent_delivery_response_is_rejected(fields):
    base = dict(
        database=None,
        captured_at=None,
        prepared_at=None,
        code_commit=None,
        bundle_sha256_short=None,
        generated_at=NOW,
    )
    with pytest.raises(ValidationError):
        DeliveryResponse.model_validate({**base, **fields})
