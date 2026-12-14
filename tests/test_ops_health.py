"""Haftalık alarmın tur, dosya ve salt okunur hesap sınırları."""

import json
import os
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.database.runs import (
    ListingProduct,
    PersistentListingAlert,
    find_persistent_listing_alerts,
)
from tests.support.database import insert
from tests.support.read_world import KEY, OWNER, close_run
from tools import ops_health as ops

BASE = datetime(2026, 11, 1, 10, tzinfo=ops.ISTANBUL)
PRODUCTS = {
    1: ListingProduct(1, KEY, "Apple iPhone 15 128 GB"),
    2: ListingProduct(2, "samsung_s24_256gb", "Samsung Galaxy S24 256 GB"),
}
# `e` sayfası pasif ürüne aittir; katalogdaki etkin sayfalar a–d'dir.
ACTIVE = {page: PRODUCTS[OWNER[page]] for page in "abcd"}
RESULTS = {
    "offer": dict(
        outcome="offer", current_price=100, seller_name="S", stock_status="Stokta Var"
    ),
    "sold_out": dict(outcome="sold_out", stock_status="Tükendi"),
    "404": dict(
        outcome="error", error_code="http_error", error_message="Kaynak HTTP 404"
    ),
    "500": dict(
        outcome="error", error_code="http_error", error_message="Kaynak HTTP 500"
    ),
    "network": dict(outcome="error", error_code="network", error_message="ağ"),
    **{
        code: dict(outcome="error", error_code=code, error_message=code)
        for code in ("identity", "parse", "invalid_host", "blocked")
    },
}


def scheduled_runs(conn, rounds):
    """Turları eskiden yeniye yazar; verilmeyen etkin sayfa teklif almıştır.

    Bir tur "network" ise bütün sayfalar ağ hatası alır (çevrimdışı tur).
    """
    ids = []
    done = conn.execute("SELECT count(*) FROM collection_runs").fetchone()[0]
    for index, pages in enumerate(rounds, done):
        at = BASE + timedelta(hours=12 * index)
        if pages == "network":
            pages = {page: "network" for page in OWNER}
        pages = {**{page: "offer" for page in "abcd"}, **pages}
        run = conn.execute(
            """INSERT INTO collection_runs
               (trigger,status,started_at,catalog_sha256,planned_count)
               VALUES ('scheduled','running',%s,%s,%s) RETURNING run_id""",
            (at, "0" * 64, len(pages)),
        ).fetchone()[0]
        for page, result in pages.items():
            insert(
                conn,
                "listing_checks",
                run_id=run,
                listing_id=page,
                product_id=OWNER[page],
                checked_at=at,
                **RESULTS[result],
            )
        close_run(conn, run, at)
        ids.append(run)
    return ids


def alerts_for(reader, threshold=3, active=ACTIVE):
    return find_persistent_listing_alerts(reader, active, threshold=threshold)


def test_online_query_excludes_network_only_and_non_404(world, monkeypatch):
    now = datetime(2026, 11, 30, 12, tzinfo=ops.ISTANBUL)
    ids = []
    for i, (code, message) in enumerate(
        [
            ("http_error", "Kaynak HTTP 404 döndürdü"),
            ("network", "ağ"),
            ("http_error", "Kaynak HTTP 400 döndürdü"),
            ("identity", "kimlik"),
        ]
    ):
        at = now - timedelta(days=4 - i)
        run = world.execute(
            """INSERT INTO collection_runs
               (trigger,status,started_at,catalog_sha256,planned_count)
               VALUES ('scheduled','running',%s,%s,1) RETURNING run_id""",
            (at, "0" * 64),
        ).fetchone()[0]
        insert(
            world,
            "listing_checks",
            run_id=run,
            listing_id="a",
            product_id=1,
            outcome="error",
            checked_at=at,
            error_code=code,
            error_message=message,
        )
        close_run(world, run, at)
        ids.append(run)
    monkeypatch.setenv("API_DATABASE_URL", os.environ["TEST_API_DATABASE_URL"])
    runs, online, alerts = ops.read_runs(now, 3, ACTIVE)
    assert [r[0] for r in runs] == ids
    assert ops.window_health(runs, now.date(), 7)["network_only"] == [ids[1]]
    assert online == [ids[3], ids[2], ids[0]]
    # Araya giren HTTP 400 turu kalıcı hata sayılmaz; seri kesilir.
    assert alerts == ()
    assert ops.read_runs(now, 2, ACTIVE)[2] == ()


def test_reader_role_reports_alert_with_product_and_first_run(world, monkeypatch):
    ids = scheduled_runs(world, [{"d": "404"}] * 3)
    now = BASE + timedelta(days=3)
    monkeypatch.setenv("API_DATABASE_URL", os.environ["TEST_API_DATABASE_URL"])
    _, online, alerts = ops.read_runs(now, 3, ACTIVE)
    assert online == ids[::-1]
    assert alerts == (
        PersistentListingAlert(
            listing_id="d",
            product_id=2,
            product_key="samsung_s24_256gb",
            product_name="Samsung Galaxy S24 256 GB",
            consecutive_runs=3,
            first_failed_run_id=ids[0],
            first_failed_at=BASE,
            errors=("http_error",) * 3,
            remaining_healthy_listings=0,
            product_unreadable=True,
        ),
    )
    # Ölçüm anından sonra biten tur sayılmaz.
    assert ops.read_runs(BASE + timedelta(hours=24, minutes=29), 3, ACTIVE)[2] == ()


def test_alarm_starts_at_threshold_and_counts_the_whole_series(world, api_db):
    ids = scheduled_runs(world, [{}] + [{"a": "404"}] * 2)
    assert alerts_for(api_db) == ()
    ids += scheduled_runs(world, [{"a": "404"}] * 3)
    [alert] = alerts_for(api_db)
    assert (alert.listing_id, alert.consecutive_runs) == ("a", 5)
    first = (ids[1], BASE + timedelta(hours=12))
    assert (alert.first_failed_run_id, alert.first_failed_at) == first
    assert alert.errors == ("http_error",) * 3
    assert (alert.remaining_healthy_listings, alert.product_unreadable) == (2, False)
    assert [a.consecutive_runs for a in alerts_for(api_db, threshold=5)] == [5]
    assert alerts_for(api_db, threshold=6) == ()


def test_offline_run_keeps_the_series_and_a_reading_resets_it(world, api_db):
    ids = scheduled_runs(world, [{"a": "404"}, "network", {"a": "404"}, {"a": "404"}])
    [alert] = alerts_for(api_db)
    assert (alert.consecutive_runs, alert.first_failed_run_id) == (3, ids[0])
    later = scheduled_runs(world, [{"a": "sold_out"}, {"a": "404"}, {"a": "404"}])
    assert alerts_for(api_db) == ()
    scheduled_runs(world, [{"a": "404"}])
    [alert] = alerts_for(api_db)
    assert (alert.consecutive_runs, alert.first_failed_run_id) == (3, later[1])


@pytest.mark.parametrize(
    "result, alarm",
    [
        ("network", False),
        ("500", False),
        ("404", True),
        ("identity", True),
        ("parse", True),
        ("invalid_host", True),
        ("blocked", True),
    ],
)
def test_only_persistent_errors_raise_an_alarm(world, api_db, result, alarm):
    scheduled_runs(world, [{"b": result}] * 3)
    assert [a.listing_id for a in alerts_for(api_db)] == (["b"] if alarm else [])


def test_passive_listing_raises_no_alarm(world, api_db):
    scheduled_runs(world, [{"e": "404", "c": "parse"}] * 3)
    assert [a.listing_id for a in alerts_for(api_db)] == ["c"]
    passive_c = {page: ACTIVE[page] for page in "abd"}
    assert alerts_for(api_db, active=passive_c) == ()


def test_unreadable_product_counts_only_active_healthy_pages(world, api_db):
    scheduled_runs(world, [{"a": "404", "b": "blocked", "c": "sold_out"}] * 3)
    alerts = alerts_for(api_db)
    assert [(a.listing_id, a.remaining_healthy_listings) for a in alerts] == [
        ("a", 1),
        ("b", 1),
    ]
    without_c = {page: ACTIVE[page] for page in "abd"}
    alerts = alerts_for(api_db, active=without_c)
    assert [a.product_unreadable for a in alerts] == [True, True]


def test_delayed_previous_evening_and_duplicate_do_not_fill_missing_slots():
    morning = datetime(2026, 11, 30, 6, tzinfo=ops.ISTANBUL)
    w = ops.window_health(
        [(1, morning, "completed", False), (2, morning, "interrupted", False)],
        morning.date(),
        7,
    )
    assert (w["expected"], w["completed"], len(w["missing"])) == (14, 1, 13)
    assert w["issues"][0]["delay_minutes"] == 480
    assert len(w["duplicate"]) == 1


def test_cli_writes_matching_json_and_markdown_for_clean_and_warning(
    tmp_path, monkeypatch
):
    from tests.support.collection import write_catalog

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 30, 12, tzinfo=tz)

    monkeypatch.setattr(ops, "datetime", FixedClock)
    now = FixedClock.now(ops.ISTANBUL)
    settings = SimpleNamespace(
        log_dir=tmp_path / "logs",
        discovery_report_dir=tmp_path / "discovery",
        catalog_path=tmp_path / "catalog.json",
    )
    settings.log_dir.mkdir()
    settings.discovery_report_dir.mkdir()
    write_catalog(settings.catalog_path)
    latest = settings.discovery_report_dir / "kesif_2026-11-29_14-00-04.json"
    latest.write_text(
        json.dumps(
            dict(
                complete=True,
                dry_run=False,
                results=[],
                retained_unobserved_listings=["trendyol_1"],
            )
        )
    )
    runs = []
    for day in range(1, 15):
        for hour in (10, 22):
            runs.append(
                (
                    len(runs) + 1,
                    (now - timedelta(days=day)).replace(
                        hour=hour, minute=0, second=0, microsecond=0
                    ),
                    "completed",
                    False,
                )
            )
    alerts = []
    seen_active = []

    def fake_read_runs(at, count, active):
        seen_active.append(set(active))
        return runs, [3, 2, 1], tuple(alerts)

    monkeypatch.setattr(ops, "Settings", lambda: settings)
    monkeypatch.setattr(ops, "read_runs", fake_read_runs)
    assert ops.main(["--output-dir", str(tmp_path / "clean")]) == 0
    catalog = json.loads(settings.catalog_path.read_bytes())
    uncovered = next(item for item in catalog["products"] if item["product_id"] == 2)
    for item in catalog["listings"]:
        if item["product_id"] == uncovered["product_id"]:
            item["active"] = False
    settings.catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
    first_failed = datetime(2026, 11, 27, 19, 0, tzinfo=timezone.utc)
    alerts.append(
        PersistentListingAlert(
            listing_id="trendyol_1",
            product_id=1,
            product_key="apple_iphone_15_128gb",
            product_name="Apple iPhone 15 128 GB",
            consecutive_runs=5,
            first_failed_run_id=7,
            first_failed_at=first_failed,
            errors=("parse",) * 3,
            remaining_healthy_listings=0,
            product_unreadable=True,
        )
    )
    day = now.date() - timedelta(days=1)
    logfile = settings.log_dir / f"tur_{day}_22-00-03.log"
    logfile.write_text("yarım", encoding="utf-8")
    (settings.discovery_report_dir / "pending_test.json").write_text("{}")
    target = tmp_path / "warning"
    assert ops.main(["--output-dir", str(target)]) == 2
    result = json.loads((target / "report.json").read_bytes())
    assert result["uncovered_products"] == [uncovered["product_key"]]
    assert result["listing_alerts"] == [
        dict(
            listing_id="trendyol_1",
            errors=["parse"] * 3,
            retained_unobserved=True,
            product_id=1,
            product_key="apple_iphone_15_128gb",
            product_name="Apple iPhone 15 128 GB",
            consecutive_runs=5,
            first_failed_run_id=7,
            first_failed_at="2026-11-27T22:00:00+03:00",
            remaining_healthy_listings=0,
            product_unreadable=True,
        )
    ]
    # Pasif sayfa (trendyol_8) ve etkin sayfası kalmayan ürün sorguya girmez.
    assert "trendyol_8" not in seen_active[-1] and "trendyol_1" in seen_active[-1]
    assert "trendyol_7" in seen_active[0] and "trendyol_7" not in seen_active[-1]
    assert result["files"]["incomplete_logs"] == [logfile.name]
    assert result["files"]["pending"] == ["pending_test.json"]
    text = (target / "report.md").read_text(encoding="utf-8")
    assert (
        "- trendyol_1 · apple_iphone_15_128gb (Apple iPhone 15 128 GB) — 5 turdur "
        "üst üste hata; ilk hata turu 7 (2026-11-27T22:00:00+03:00). Son 3 tur: "
        "parse, parse, parse. Kalan sağlam etkin sayfa: 0 (ürün okunamıyor). "
        "Keşifte görülmeyenler listesinde: evet." in text
    )
    assert ops.main(["--output-dir", str(target)]) == 1


def test_missing_input_is_read_error(tmp_path, monkeypatch):
    monkeypatch.setenv("CATALOG_PATH", str(tmp_path / "missing"))
    target = tmp_path / "out"
    assert ops.main(["--output-dir", str(target)]) == 1
    assert not target.exists()


@pytest.mark.parametrize(
    "reappeared, line",
    [
        (["trendyol_8", "trendyol_9"], "trendyol_8, trendyol_9"),
        (None, "yok"),  # alan eklenmeden önce yazılmış rapor
    ],
)
def test_reappeared_passive_listings_are_information_not_review(
    tmp_path, monkeypatch, reappeared, line
):
    from tests.support.collection import write_catalog

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 30, 12, tzinfo=tz)

    monkeypatch.setattr(ops, "datetime", FixedClock)
    now = FixedClock.now(ops.ISTANBUL)
    settings = SimpleNamespace(
        log_dir=tmp_path / "logs",
        discovery_report_dir=tmp_path / "discovery",
        catalog_path=tmp_path / "catalog.json",
    )
    settings.log_dir.mkdir()
    settings.discovery_report_dir.mkdir()
    write_catalog(settings.catalog_path)
    report = dict(complete=True, dry_run=False, results=[])
    if reappeared is not None:
        report["reappeared_passive_listings"] = reappeared
    (settings.discovery_report_dir / "kesif_2026-11-29_14-00-04.json").write_text(
        json.dumps(report)
    )
    runs = [
        (
            day * 2 + (hour == 22),
            (now - timedelta(days=day)).replace(
                hour=hour, minute=0, second=0, microsecond=0
            ),
            "completed",
            False,
        )
        for day in range(1, 15)
        for hour in (10, 22)
    ]
    monkeypatch.setattr(ops, "Settings", lambda: settings)
    monkeypatch.setattr(ops, "read_runs", lambda *_: (runs, [3, 2, 1], ()))
    target = tmp_path / "out"
    assert ops.main(["--output-dir", str(target)]) == 0
    result = json.loads((target / "report.json").read_bytes())
    assert result["review"] is False
    assert result["files"]["reappeared_passive_listings"] == (reappeared or [])
    text = (target / "report.md").read_text(encoding="utf-8")
    assert "Kontroller temiz." in text
    assert (
        f"Son keşifte tekrar görünen pasif sayfalar (otomatik açılmadı): {line}\n"
        in text
    )
