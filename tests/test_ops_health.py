"""Haftalık alarmın tur, dosya ve salt okunur hesap sınırları."""

import json
import os
from datetime import datetime, timedelta
from types import SimpleNamespace

from tests.support.database import insert
from tests.support.read_world import close_run
from tools import ops_health as ops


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
    runs, online, failures = ops.read_runs(now, 3)
    assert [r[0] for r in runs] == ids
    assert ops.window_health(runs, now.date(), 7)["network_only"] == [ids[1]]
    assert online == [ids[3], ids[2], ids[0]]
    assert failures == [("a", ids[0], "http_error"), ("a", ids[3], "identity")]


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
    failures = []
    monkeypatch.setattr(ops, "Settings", lambda: settings)
    monkeypatch.setattr(ops, "read_runs", lambda *a: (runs, [3, 2, 1], failures))
    assert ops.main(["--output-dir", str(tmp_path / "clean")]) == 0
    catalog = json.loads(settings.catalog_path.read_bytes())
    uncovered = next(item for item in catalog["products"] if item["product_id"] == 2)
    for item in catalog["listings"]:
        if item["product_id"] == uncovered["product_id"]:
            item["active"] = False
    settings.catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
    for listing, count in (("trendyol_1", 3), ("trendyol_2", 2), ("trendyol_8", 3)):
        failures.extend((listing, i + 1, "parse") for i in range(count))
    day = now.date() - timedelta(days=1)
    logfile = settings.log_dir / f"tur_{day}_22-00-03.log"
    logfile.write_text("yarım", encoding="utf-8")
    (settings.discovery_report_dir / "pending_test.json").write_text("{}")
    target = tmp_path / "warning"
    assert ops.main(["--output-dir", str(target)]) == 2
    result = json.loads((target / "report.json").read_bytes())
    assert result["uncovered_products"] == [uncovered["product_key"]]
    assert result["listing_alerts"] == [
        dict(listing_id="trendyol_1", errors=["parse"] * 3, retained_unobserved=True)
    ]
    assert result["files"]["incomplete_logs"] == [logfile.name]
    assert result["files"]["pending"] == ["pending_test.json"]
    assert "trendyol_1" in (target / "report.md").read_text(encoding="utf-8")
    assert ops.main(["--output-dir", str(target)]) == 1


def test_missing_input_is_read_error(tmp_path, monkeypatch):
    monkeypatch.setenv("CATALOG_PATH", str(tmp_path / "missing"))
    target = tmp_path / "out"
    assert ops.main(["--output-dir", str(target)]) == 1
    assert not target.exists()
