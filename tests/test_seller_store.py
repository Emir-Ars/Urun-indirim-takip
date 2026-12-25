"""Satıcı uçları ve deposu: gerçek satıcı rolüyle portföy, uyarı ve iş kuyruğu."""

from concurrent.futures import ThreadPoolExecutor
import os
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import httpx
import psycopg
import pytest

from app.api import database, main
from app.database import seller_store as store
from app.database.connection import connect
from app.delivery.database import SELLER_TABLES
from app.web_gateway import create_gateway
from tests.support.read_world import KEY

LISTINGS = "/api/v1/seller/listings"
ALERTS = "/api/v1/seller/alerts"
ONBOARDING = "/api/v1/seller/onboarding-jobs"
JOBS = "/api/v1/jobs"
LOCAL = "http://127.0.0.1:8000"
PHONE = {"brand": "Samsung", "model": "Galaxy S25", "storage_gb": 256}


@pytest.fixture
def seller(world, seller_db, monkeypatch):
    """Okuma ve satıcı rollerinin ikisi de gerçek olan yerel API istemcisi."""
    monkeypatch.setenv("API_DATABASE_URL", os.environ["TEST_API_DATABASE_URL"])
    monkeypatch.setenv("SELLER_DATABASE_URL", os.environ["TEST_SELLER_DATABASE_URL"])
    app = main.create_app()
    with TestClient(app, base_url=LOCAL, raise_server_exceptions=False) as client:
        yield client
    assert app.state.seller_pool.closed


def assert_error(response, status, code):
    assert (response.status_code, response.json()["detail"]["code"]) == (status, code)
    assert response.headers["cache-control"] == "no-store"
    assert "SELECT" not in response.text


def add(client, **fields):
    body = {"product_key": KEY, "target_price_kurus": 5_000_000, **fields}
    return client.post(LISTINGS, json=body)


def version(value):
    return {"If-Match": f'"{value}"'}


def enqueue(client, key=None, **fields):
    return client.post(
        ONBOARDING,
        json={**PHONE, **fields},
        headers={"Idempotency-Key": key or uuid4().hex},
    )


# --- Portföy -------------------------------------------------------------------


def test_listing_is_created_with_platform_defaults_and_can_be_read(seller):
    created = add(seller, platform="hepsiburada", cost_inc_vat_kurus=4_500_000)
    assert created.status_code == 201
    body = created.json()
    assert created.headers["location"] == f"{LISTINGS}/{body['id']}"
    assert body["product"]["product_key"] == KEY
    assert (body["version"], body["strategy_mode"]) == (1, "balanced")
    # Hepsiburada hizmet bedeli; sütunun DB varsayılanı (Trendyol) değil.
    assert body["service_fee_inc_vat_kurus"] == 1140
    assert body["shipping_inc_vat_kurus"] == 9834
    assert seller.get(created.headers["location"]).json() == body
    assert seller.get(LISTINGS).json() == {"items": [body]}


def test_rates_round_trip_without_float_noise(seller):
    body = add(
        seller,
        commission_rate_override=0.0725,
        return_risk_rate=0.1,
        min_net_margin=0.0333,
    ).json()
    assert body["commission_rate_override"] == 0.0725
    assert (body["return_risk_rate"], body["min_net_margin"]) == (0.1, 0.0333)


def test_duplicate_unknown_product_and_unknown_platform_are_rejected(seller):
    assert add(seller).status_code == 201
    assert_error(add(seller), 409, "listing_exists")
    assert_error(add(seller, product_key="yok"), 404, "product_not_found")
    assert_error(
        add(seller, product_key="samsung_s24_256gb", platform="amazon"),
        422,
        "unknown_platform",
    )
    assert len(seller.get(LISTINGS).json()["items"]) == 1


@pytest.mark.parametrize(
    "fields",
    [
        {"target_price_kurus": 0},
        {"target_price_kurus": 2**31},
        {"target_price_kurus": 100.5},
        {"target_price_kurus": "5000000"},
        {"commission_rate_override": 0.51},
        {"commission_rate_override": 0.07123},
        {"return_risk_rate": 0.31},
        {"strategy_mode": "hizli"},
        {"seller_id": 2},
        # Komisyon + hedef marj fiyatın neredeyse tamamı: başabaş hesaplanamaz.
        {"commission_rate_override": 0.5, "min_net_margin": 0.5},
    ],
)
def test_invalid_listing_is_rejected_without_a_row(seller, db, fields):
    assert_error(add(seller, **fields), 422, "invalid_request")
    assert db.execute("SELECT count(*) FROM seller_listings").fetchone() == (0,)


def test_update_changes_only_sent_fields_and_increases_version(seller):
    first = add(seller, platform="trendyol", cost_inc_vat_kurus=4_500_000).json()
    path = f"{LISTINGS}/{first['id']}"
    response = seller.patch(
        path,
        json={"target_price_kurus": 4_900_000, "cost_inc_vat_kurus": None},
        headers=version(1),
    )
    assert response.status_code == 200
    second = response.json()
    assert second["updated_at"] >= first["updated_at"]
    assert second == {
        **first,
        "target_price_kurus": 4_900_000,
        "cost_inc_vat_kurus": None,
        "version": 2,
        "updated_at": second["updated_at"],
    }


def test_stale_version_never_overwrites(seller):
    item = add(seller).json()
    path = f"{LISTINGS}/{item['id']}"
    change = {"target_price_kurus": 4_900_000}
    assert seller.patch(path, json=change, headers=version(1)).status_code == 200
    stale = {"target_price_kurus": 1}
    assert_error(
        seller.patch(path, json=stale, headers=version(1)), 412, "version_conflict"
    )
    assert_error(seller.delete(path, headers=version(1)), 412, "version_conflict")
    assert seller.get(path).json()["target_price_kurus"] == 4_900_000


def test_conditional_update_rejects_a_change_made_after_the_read(seller, seller_db):
    # Uç, kaydı okuyup sürümü karşılaştırdıktan sonra da araya biri girebilir.
    listing_id = add(seller).json()["id"]
    store.update_listing(seller_db, listing_id, 1, {"target_price_kurus": 4_900_000})
    with pytest.raises(store.VersionConflict):
        store.update_listing(seller_db, listing_id, 1, {"target_price_kurus": 1})
    assert store.read_listing(seller_db, listing_id).target_price_kurus == 4_900_000


def test_store_rejects_columns_outside_the_editable_terms(seller, seller_db):
    listing_id = add(seller).json()["id"]
    for changes in ({}, {"seller_id": 2}, {"version": 9}):
        with pytest.raises(ValueError):
            store.update_listing(seller_db, listing_id, 1, changes)


@pytest.mark.parametrize(
    "headers, status, code",
    [
        ({}, 428, "precondition_required"),
        ({"If-Match": "1"}, 422, "invalid_request"),
        ({"If-Match": "*"}, 422, "invalid_request"),
        ({"If-Match": 'W/"1"'}, 422, "invalid_request"),
        ({"If-Match": '"0"'}, 422, "invalid_request"),
        ({"If-Match": '"9999999999"'}, 412, "version_conflict"),
    ],
)
def test_version_header_is_required_and_strict(seller, headers, status, code):
    path = f"{LISTINGS}/{add(seller).json()['id']}"
    change = {"target_price_kurus": 4_900_000}
    assert_error(seller.patch(path, json=change, headers=headers), status, code)
    assert_error(seller.delete(path, headers=headers), status, code)
    assert seller.get(path).json()["version"] == 1


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"target_price_kurus": None},
        {"strategy_mode": None},
        {"version": 5},
        {"product_key": "samsung_s24_256gb"},
        # Tek başına geçerli; saklı %50 marjla birleşince geçersiz.
        {"commission_rate_override": 0.5},
    ],
)
def test_invalid_update_is_rejected_without_a_change(seller, change):
    item = add(seller, min_net_margin=0.5).json()
    path = f"{LISTINGS}/{item['id']}"
    assert_error(
        seller.patch(path, json=change, headers=version(1)), 422, "invalid_request"
    )
    assert seller.get(path).json() == item


def test_deleted_listing_disappears_and_product_can_be_added_again(seller, db):
    item = add(seller).json()
    path = f"{LISTINGS}/{item['id']}"
    db.execute(
        "INSERT INTO seller_alerts (listing_id, alert_type, severity, payload)"
        " VALUES (%s, 'stale_data', 'warning', '{}')",
        (item["id"],),
    )
    deleted = seller.delete(path, headers=version(1))
    assert (deleted.status_code, deleted.content) == (204, b"")
    assert_error(seller.get(path), 404, "listing_not_found")
    assert_error(seller.delete(path, headers=version(2)), 404, "listing_not_found")
    change = {"target_price_kurus": 1}
    assert_error(
        seller.patch(path, json=change, headers=version(2)), 404, "listing_not_found"
    )
    assert seller.get(LISTINGS).json() == {"items": []}
    assert seller.get(ALERTS).json() == {"items": []}
    assert add(seller).status_code == 201
    rows = db.execute(
        "SELECT deleted_at IS NULL FROM seller_listings ORDER BY id"
    ).fetchall()
    assert rows == [(False,), (True,)]


# --- Uyarılar ------------------------------------------------------------------


def test_alert_is_listed_and_dismissed_once(seller, db):
    listing_id = add(seller).json()["id"]
    alert_id = db.execute(
        "INSERT INTO seller_alerts (listing_id, alert_type, severity, payload)"
        " VALUES (%s, 'stale_data', 'warning', '{\"hours\": 20}') RETURNING id",
        (listing_id,),
    ).fetchone()[0]
    [alert] = seller.get(ALERTS).json()["items"]
    assert (alert["id"], alert["product_key"]) == (alert_id, KEY)
    assert (alert["payload"], alert["resolved_at"]) == ({"hours": 20}, None)

    path = f"{ALERTS}/{alert_id}"
    closed = seller.patch(path, json={"status": "dismissed"})
    assert closed.status_code == 200 and closed.json()["status"] == "dismissed"
    # Yinelenen kapatma aynı kaydı döndürür; kapanış zamanı değişmez.
    assert seller.patch(path, json={"status": "dismissed"}).json() == closed.json()
    assert seller.get(ALERTS).json() == {"items": []}
    listed = seller.get(ALERTS, params={"status": "dismissed"}).json()
    assert listed == {"items": [closed.json()]}


def test_alert_errors(seller, db):
    alert_id = db.execute(
        "INSERT INTO seller_alerts (alert_type, severity, payload, status, resolved_at)"
        " VALUES ('stale_data', 'info', '{}', 'resolved', now()) RETURNING id"
    ).fetchone()[0]
    body = {"status": "dismissed"}
    assert_error(seller.patch(f"{ALERTS}/{alert_id}", json=body), 409, "alert_closed")
    assert_error(seller.patch(f"{ALERTS}/999", json=body), 404, "alert_not_found")
    reopen = {"status": "open"}
    assert_error(
        seller.patch(f"{ALERTS}/{alert_id}", json=reopen), 422, "invalid_request"
    )


# --- İş kuyruğu ----------------------------------------------------------------


def test_onboarding_request_is_queued_and_can_be_followed(seller):
    response = enqueue(seller, brand="  Samsung ", model="Galaxy   S25")
    assert response.status_code == 202
    body = response.json()
    job = body["job"]
    assert body["created"] is True
    assert (job["status"], job["progress_pct"], job["attempt"]) == ("queued", 0, 0)
    assert job["target"] == {**PHONE, "network": None, "exclude_terms": []}
    assert response.headers["location"] == f"{JOBS}/{job['id']}"
    assert response.headers["retry-after"] == "3"
    assert seller.get(response.headers["location"]).json() == job
    assert seller.get(JOBS).json() == {"items": [job]}
    assert seller.get(JOBS, params={"status": "running"}).json() == {"items": []}


def test_same_key_replays_the_same_answer(seller, db):
    first = enqueue(seller, "anahtar-1")
    again = enqueue(seller, "anahtar-1")
    assert (again.status_code, again.json()) == (202, first.json())
    assert_error(
        enqueue(seller, "anahtar-1", storage_gb=512), 409, "idempotency_key_reused"
    )
    assert db.execute("SELECT count(*) FROM scrape_jobs").fetchone() == (1,)


def test_active_job_is_returned_for_the_same_phone(seller, db):
    first = enqueue(seller).json()
    second = enqueue(seller, brand="SAMSUNG", model="galaxy s25").json()
    assert second == {"job": first["job"], "created": False}
    assert enqueue(seller, storage_gb=512).json()["created"] is True
    assert db.execute("SELECT count(*) FROM scrape_jobs").fetchone() == (2,)


def test_tracked_phone_is_rejected_and_does_not_consume_the_key(seller, db):
    tracked = {"brand": "apple", "model": "IPHONE 15", "storage_gb": 128}
    assert_error(
        enqueue(seller, "anahtar-2", **tracked), 409, "product_already_tracked"
    )
    assert db.execute("SELECT count(*) FROM idempotency_keys").fetchone() == (0,)
    assert enqueue(seller, "anahtar-2").status_code == 202


def test_closed_phone_is_rejected_without_a_job_or_a_used_key(seller, db):
    phone = {"brand": "apple", "model": "IPHONE 15", "storage_gb": 128}
    db.execute("UPDATE products SET active = false WHERE product_key = %s", (KEY,))
    response = enqueue(seller, "anahtar-4", **phone)
    assert_error(response, 409, "product_inactive")
    assert response.json()["detail"]["message"] == "Bu telefon katalogda kapatılmış."
    for table in ("scrape_jobs", "idempotency_keys"):
        assert db.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)
    assert db.execute(
        "SELECT active FROM products WHERE product_key = %s", (KEY,)
    ).fetchone() == (False,)
    assert enqueue(seller, "anahtar-4").status_code == 202


def test_expired_key_can_be_used_again(seller, db):
    enqueue(seller, "anahtar-3")
    db.execute(
        "UPDATE idempotency_keys SET created_at = now() - interval '2 days',"
        " expires_at = now() - interval '1 day'"
    )
    assert enqueue(seller, "anahtar-3", storage_gb=512).json()["created"] is True
    assert db.execute("SELECT count(*) FROM idempotency_keys").fetchone() == (1,)


@pytest.mark.parametrize("same_key", [True, False])
def test_simultaneous_requests_create_one_job(seller, db, same_key):
    def request(index):
        with connect(os.environ["TEST_SELLER_DATABASE_URL"]) as conn:
            key = "ortak-anahtar" if same_key else f"anahtar-{index}"
            payload = {**PHONE, "network": None, "exclude_terms": []}
            return store.enqueue_onboarding(conn, payload, key)

    with ThreadPoolExecutor(6) as workers:
        results = list(workers.map(request, range(6)))
    assert len({result.job.id for result in results}) == 1
    # Aynı anahtar ilk cevabı tekrarlar; farklı anahtarlardan yalnız biri iş açar.
    assert sum(result.created for result in results) == (6 if same_key else 1)
    assert db.execute("SELECT count(*) FROM scrape_jobs").fetchone() == (1,)


@pytest.mark.parametrize("key", [None, "kisa", "boşluk var", "x" * 129])
def test_missing_or_invalid_idempotency_key_is_rejected(seller, key):
    headers = {} if key is None else {"Idempotency-Key": key.encode("utf-8")}
    response = seller.post(ONBOARDING, json=PHONE, headers=headers)
    assert_error(response, 422, "invalid_request")


@pytest.mark.parametrize(
    "fields",
    [
        {"brand": ""},
        {"brand": "Samsung; DROP"},
        {"model": "../../x"},
        {"model": "Galaxy\u0000S25"},
        {"model": "Galaxy S25 256 GB"},
        {"model": "x" * 81},
        {"storage_gb": 100},
        {"storage_gb": "256"},
        {"network": "3G"},
        {"exclude_terms": ["5G"] * 11},
        {"url": "https://example.com"},
    ],
)
def test_invalid_phone_is_rejected(seller, db, fields):
    assert_error(enqueue(seller, **fields), 422, "invalid_request")
    assert db.execute("SELECT count(*) FROM scrape_jobs").fetchone() == (0,)


def test_queued_job_is_cancelled_immediately_and_phone_can_be_requested_again(seller):
    job = enqueue(seller).json()["job"]
    path = f"{JOBS}/{job['id']}/cancel"
    cancelled = seller.post(path)
    assert cancelled.status_code == 200
    body = cancelled.json()
    assert (body["status"], body["cancel_requested"]) == ("cancelled", True)
    assert body["completed_at"] is not None
    assert seller.post(path).json() == body
    assert enqueue(seller).json()["job"]["id"] != job["id"]


def test_running_job_only_receives_a_cancel_request(seller, db):
    job_id = enqueue(seller).json()["job"]["id"]
    db.execute(
        "UPDATE scrape_jobs SET status = 'running', stage = 'discovering',"
        " worker_id = 'w1', started_at = now(), attempt = 1,"
        " lease_expires_at = now() + interval '1 minute' WHERE id = %s",
        (job_id,),
    )
    body = seller.post(f"{JOBS}/{job_id}/cancel").json()
    assert (body["status"], body["stage"]) == ("running", "discovering")
    assert body["cancel_requested"] is True and body["completed_at"] is None
    assert_error(enqueue(seller), 409, "job_cancelling")


def test_finished_unknown_and_malformed_jobs(seller, db):
    job_id = enqueue(seller).json()["job"]["id"]
    db.execute(
        "UPDATE scrape_jobs SET status = 'succeeded', completed_at = now()"
        " WHERE id = %s",
        (job_id,),
    )
    assert_error(seller.post(f"{JOBS}/{job_id}/cancel"), 409, "job_finished")
    unknown = UUID(int=1)
    assert_error(seller.get(f"{JOBS}/{unknown}"), 404, "job_not_found")
    assert_error(seller.post(f"{JOBS}/{unknown}/cancel"), 404, "job_not_found")
    assert_error(seller.get(f"{JOBS}/abc"), 422, "invalid_request")


# --- Tarayıcının yolu: ağ geçidi → API → veritabanı ------------------------------


def test_local_page_can_manage_records_through_the_gateway(seller, tmp_path):
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    gateway = create_gateway(
        dist_dir=tmp_path, transport=httpx.ASGITransport(app=seller.app)
    )
    page = "http://127.0.0.1:8504"
    with TestClient(gateway, base_url=page, headers={"origin": page}) as browser:
        created = add(browser)
        assert created.status_code == 201
        path = created.headers["location"]
        change = {"target_price_kurus": 4_900_000}
        updated = browser.patch(path, json=change, headers=version(1))
        assert updated.json()["version"] == 2
        assert_error(
            browser.patch(path, json=change, headers=version(1)),
            412,
            "version_conflict",
        )
        cached = browser.get(LISTINGS)
        unchanged = browser.get(
            LISTINGS, headers={"If-None-Match": cached.headers["etag"]}
        )
        assert unchanged.status_code == 304
        assert browser.delete(path, headers=version(2)).status_code == 204

        accepted = enqueue(browser)
        assert (accepted.status_code, accepted.headers["retry-after"]) == (202, "3")
        job = accepted.headers["location"]
        assert browser.post(f"{job}/cancel").json()["status"] == "cancelled"

        foreign = {"origin": "http://evil.example"}
        assert_error(browser.get(LISTINGS, headers=foreign), 403, "forbidden_origin")


# --- Hesap ve sınırlar -----------------------------------------------------------


def test_seller_table_list_matches_the_delivery_contract():
    assert set(database.SELLER_TABLES) == SELLER_TABLES


def test_read_role_cannot_be_used_as_the_seller_account(seller, monkeypatch):
    monkeypatch.setenv("SELLER_DATABASE_URL", os.environ["TEST_API_DATABASE_URL"])
    app = main.create_app()
    with TestClient(app, base_url=LOCAL, raise_server_exceptions=False) as client:
        assert_error(client.get(LISTINGS), 503, "seller_access_denied")


@pytest.mark.parametrize(
    "grant, code",
    [
        ("GRANT INSERT ON listings TO fiyat_takip_seller_test", "seller_access_denied"),
        (
            "REVOKE UPDATE ON scrape_jobs FROM fiyat_takip_seller_test",
            "seller_access_denied",
        ),
        ("DROP TABLE price_recommendations", "schema_not_ready"),
    ],
)
def test_wrong_grants_or_schema_close_only_the_seller_store(seller, db, grant, code):
    assert seller.get(LISTINGS).status_code == 200
    db.execute(grant)
    assert_error(seller.get(LISTINGS), 503, code)
    assert_error(add(seller), 503, code)


def test_seller_writes_do_not_touch_market_tables(seller, db):
    def market():
        return [
            db.execute(f"SELECT count(*) FROM {name}").fetchone()
            for name in ("products", "listings", "collection_runs", "listing_checks")
        ]

    before = market()
    add(seller)
    enqueue(seller)
    assert market() == before


# --- Veritabanısız -----------------------------------------------------------------


def test_without_seller_address_only_the_store_is_closed(stub):
    pool, client = stub
    local = {"host": "127.0.0.1:8000"}
    for path in (LISTINGS, ALERTS, JOBS):
        assert_error(client.get(path, headers=local), 503, "seller_store_disabled")
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/seller/overview").status_code == 200


@pytest.mark.parametrize(
    "headers",
    [
        {"host": "evil.example"},
        {"host": "evil.example:8000", "origin": "http://evil.example:8000"},
        {"host": "127.0.0.1.evil.example"},
        {"host": "127.0.0.1:8000", "origin": "http://evil.example"},
        {"host": "127.0.0.1:8000", "origin": "http://127.0.0.1:9999"},
        {"host": "127.0.0.1:8000", "origin": "null"},
    ],
)
def test_foreign_pages_cannot_read_or_write_seller_records(stub, headers):
    _, client = stub
    assert_error(client.get(LISTINGS, headers=headers), 403, "forbidden_origin")
    cancel = f"{JOBS}/{UUID(int=1)}/cancel"
    assert_error(client.post(cancel, headers=headers), 403, "forbidden_origin")
    # Piyasa verisi herkese açık veridir; mevcut uçların davranışı değişmez.
    assert client.get("/api/v1/status", headers=headers).status_code == 200


@pytest.mark.parametrize("host", ["127.0.0.1:8000", "localhost:8504", "LOCALHOST"])
def test_local_page_passes_the_origin_check(stub, host):
    _, client = stub
    headers = {"host": host, "origin": f"http://{host.lower()}"}
    assert_error(client.get(LISTINGS, headers=headers), 503, "seller_store_disabled")


def test_seller_pool_is_lazy_and_reports_no_address(monkeypatch):
    monkeypatch.delenv("SELLER_DATABASE_URL", raising=False)
    assert database.create_seller_pool() is None
    monkeypatch.setenv("SELLER_DATABASE_URL", "postgresql://user:private@localhost")
    with pytest.raises(RuntimeError) as error:
        database.create_seller_pool()
    assert "SELLER_DATABASE_URL" in str(error.value)
    assert "private" not in str(error.value)
    monkeypatch.setenv("SELLER_DATABASE_URL", "postgresql://seller@localhost/x_test")
    pool = database.create_seller_pool()
    try:
        assert pool.closed and (pool.min_size, pool.max_size) == (0, 4)
        assert "read_only" not in pool.kwargs["options"]
        assert "lock_timeout=3s" in pool.kwargs["options"]
    finally:
        pool.close()


def test_database_failure_in_the_store_is_a_safe_503(stub, monkeypatch):
    pool, client = stub
    pool.failure = psycopg.OperationalError("private SELECT secret")
    client.app.state.seller_pool = pool
    response = client.get(LISTINGS, headers={"host": "127.0.0.1"})
    assert_error(response, 503, "database_unavailable")
    assert "private" not in response.text
