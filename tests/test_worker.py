"""Worker: zaman penceresi, hedef ekleme, süreç yönetimi, kuyruk ve iş akışı.

İş akışı testleri gerçek keşif ve toplama komutlarını süreç açmadan, sahte site
yanıtlarıyla çalıştırır: açılan süreçte internet engeli geçerli olmazdı.
"""

from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from psycopg.types.json import Jsonb
import pytest

from app.api.main import create_app
import app.collection.service as collection_service
from app.collection.__main__ import main as collection_main
from app.contracts import (
    Catalog,
    DiscoveryCandidate,
    DiscoveryConfig,
    DiscoveryTarget,
    Product,
)
from app.database import seller_store as store
from app.database.connection import connect
import app.discovery.service as discovery_service
from app.discovery.__main__ import main as discovery_main
from app.discovery.targets import (
    TargetConflict,
    add_target,
    plan_target,
    widen_target,
)
from app.scrape_lock import ScrapeBusy, scrape_lock
from app.scraper.http import FetchError
from app.settings import Settings
from app.worker import __main__ as worker_cli
from app.worker import jobs, process, queue, schedule
from app.worker.service import Worker
from tests.support.collection import OFFER, PLATFORMS, FakeScrapers, write_catalog
from tests.support.discovery import fixed_adapter

SCRIPTS = Path(__file__).parents[1] / "scripts"
NOON = datetime(2026, 12, 22, 12, 30)  # Salı; zamanlanmış işlerden uzak.
CONFIG_TEXT = """{
    "targets": [
        {
            "key": "apple_iphone_15",
            "brand": "Apple",
            "model": "iPhone 15",
            "active": true
        },
        {
            "key": "xiaomi_redmi_note_14_pro_4g",
            "brand": "Xiaomi",
            "model": "Redmi Note 14 Pro",
            "network": "4G",
            "exclude_terms": ["5G"],
            "active": true
        },
        {
            "key": "poco_x5_pro",
            "brand": "POCO",
            "model": "X5 Pro",
            "active": false
        }
    ],
    "max_requests": 200
}
"""
CONFIG = DiscoveryConfig.model_validate_json(CONFIG_TEXT)


# --- Zaman penceresi -----------------------------------------------------------


@pytest.mark.parametrize(
    ("now", "until"),
    [
        ((22, 9, 44), None),
        ((22, 9, 46), (22, 10, 5)),
        ((22, 10, 4), (22, 10, 5)),
        ((22, 10, 40), None),
        ((22, 10, 50), (22, 11, 5)),
        ((22, 14, 0), None),  # Salı: haftalık keşif yok.
        ((27, 13, 50), (27, 14, 5)),  # Pazar
        ((22, 21, 50), (22, 22, 5)),
        ((22, 23, 59), None),
    ],
)
def test_worker_keeps_clear_of_scheduled_runs(now, until):
    def at(day, hour, minute):
        return datetime(2026, 12, day, hour, minute)

    assert schedule.quiet_until(at(*now)) == (at(*until) if until else None)


def test_next_start_and_last_tour_cross_midnight():
    assert schedule.next_start(datetime(2026, 12, 22, 23)) == datetime(2026, 12, 23, 10)
    assert schedule.last_tour(datetime(2026, 12, 23, 9)) == datetime(2026, 12, 22, 22)
    # 11:00 gölgesi tur değildir.
    assert schedule.last_tour(datetime(2026, 12, 23, 12)) == datetime(2026, 12, 23, 10)


def test_schedule_matches_the_task_scheduler_scripts():
    def script(name):
        return (SCRIPTS / name).read_text(encoding="utf-8-sig")

    tours = re.search(r"foreach \(\$at in (.+?)\)", script("zamanlayici_kur.ps1"))[1]
    assert re.findall(r"\d\d:\d\d", tours) == [f"{at:%H:%M}" for at in schedule.TOURS]
    weekly = re.search(
        r"-Weekly -DaysOfWeek (\w+) -At '(.+?)'", script("kesif_zamanlayici_kur.ps1")
    )
    assert weekly.groups() == ("Sunday", f"{schedule.DISCOVERY[1]:%H:%M}")
    daily = re.search(r"-Daily -At '(.+?)'", script("golge_zamanlayici_kur.ps1"))
    assert daily[1] == f"{schedule.SHADOW:%H:%M}"


def test_longest_step_fits_before_a_scheduled_run():
    longest = max(jobs.DISCOVERY_TIMEOUT, jobs.COLLECTION_TIMEOUT)
    assert longest <= schedule.QUIET_BEFORE - schedule.STOP_BEFORE
    stop = process.STOP_GRACE_SECONDS + process.KILL_WAIT_SECONDS
    assert stop + jobs.HEARTBEAT_SECONDS < queue.LEASE.total_seconds()
    assert timedelta(seconds=stop) < schedule.STOP_BEFORE


# --- Hedef ekleme --------------------------------------------------------------


def test_new_target_takes_known_brand_spelling_and_a_safe_key():
    target, is_new = plan_target(
        CONFIG, brand="XIAOMI", model="Xiaomi 15T+", network="5G"
    )
    assert is_new
    # Kimlik kuralı aranan addaki "+" işaretini görmez; "Plus" yazımını görür.
    assert (target.key, target.brand, target.model, target.network) == (
        "xiaomi_15t_plus_5g",
        "Xiaomi",
        "15T Plus",
        "5G",
    )
    other, _ = plan_target(CONFIG, brand="Şirket", model="Işık 5G", network="5G")
    assert other.key == "sirket_isik_5g"


def test_existing_target_is_reused_case_insensitively():
    target, is_new = plan_target(CONFIG, brand="apple", model="IPHONE 15")
    assert (target.key, is_new) == ("apple_iphone_15", False)
    target, is_new = plan_target(CONFIG, brand="Xiaomi", model="Redmi Note 14 Pro")
    assert (target.key, is_new) == ("xiaomi_redmi_note_14_pro_4g", False)


@pytest.mark.parametrize(
    ("fields", "code"),
    [
        # 5G sayfaları aynı adlı 4G ürününe bağlanmamalı.
        (
            {"brand": "Xiaomi", "model": "Redmi Note 14 Pro", "network": "5G"},
            "network_conflict",
        ),
        ({"brand": "POCO", "model": "X5 Pro"}, "target_inactive"),
        # Aynı sayfaları sahiplenecek ikinci bir ürün açılmamalı.
        ({"brand": "Apple", "model": "iPhone15"}, "similar_phone"),
        ({"brand": "Apple", "model": "15"}, "similar_phone"),
        ({"brand": "Xiaomi", "model": "Note 14 Pro", "network": "4G"}, "similar_phone"),
        ({"brand": "Şirket", "model": "Telefon"}, "target_key_taken"),
        ({"brand": "3310", "model": "Klasik"}, "invalid_target"),
    ],
)
def test_conflicting_target_is_rejected(fields, code):
    taken = DiscoveryTarget(key="sirket_telefon", brand="Sirket", model="Telefon")
    config = CONFIG.model_copy(update={"targets": [*CONFIG.targets, taken]})
    with pytest.raises(TargetConflict) as caught:
        plan_target(config, **fields)
    assert caught.value.code == code


def test_phone_kept_as_4g_does_not_block_its_5g_sibling():
    saved = DiscoveryTarget(
        key="samsung_galaxy_a16",
        brand="Samsung",
        model="Galaxy A16",
        exclude_terms=["5G"],
    )
    config = CONFIG.model_copy(update={"targets": [saved]})
    with pytest.raises(TargetConflict, match='model adına "5G"') as caught:
        plan_target(config, brand="Samsung", model="Galaxy A16", network="5G")
    assert caught.value.code == "network_conflict"
    assert plan_target(config, brand="Samsung", model="Galaxy A16 5G")[1]
    # Tersi önerilmez: "Galaxy A16 4G" adı 4G telefonların başlığında geçmez.
    config = CONFIG.model_copy(
        update={
            "targets": [saved.model_copy(update={"network": "5G", "exclude_terms": []})]
        }
    )
    with pytest.raises(TargetConflict, match="otomatik eklenemez"):
        plan_target(config, brand="Samsung", model="Galaxy A16", network="4G")


@pytest.mark.parametrize(
    ("model", "network"),
    [
        ("iPhone 15 Plus", None),
        ("iPhone 15e", None),
        ("Redmi Note 14 Pro 5G", None),
        ("Redmi Note 14 Pro+", "4G"),
        ("Redmi Note 14", "4G"),
    ],
)
def test_sibling_models_are_separate_phones(model, network):
    brand = "Apple" if model.startswith("iPhone") else "Xiaomi"
    assert plan_target(CONFIG, brand=brand, model=model, network=network)[1]


def test_catalog_phone_without_a_target_is_also_compared():
    product = Product(
        product_id=9,
        product_key="samsung_galaxy_s25_256gb",
        brand="Samsung",
        model="Galaxy S25",
        storage_gb=256,
    )
    with pytest.raises(TargetConflict, match="Galaxy S25"):
        plan_target(CONFIG, brand="Samsung", model="S25", products=[product])
    target, is_new = plan_target(
        CONFIG, brand="samsung", model="galaxy s25", products=[product]
    )
    assert (target.brand, is_new) == ("Samsung", True)


def test_add_target_changes_only_the_new_entry(tmp_path):
    path = tmp_path / "discovery.json"
    path.write_bytes(CONFIG_TEXT.encode())
    target, _ = plan_target(
        CONFIG, brand="Samsung", model="Galaxy A56", exclude_terms=["FE", "Ultra"]
    )
    assert add_target(path, target)
    written = path.read_bytes().decode()
    entry = """,
        {
            "key": "samsung_galaxy_a56",
            "brand": "Samsung",
            "model": "Galaxy A56",
            "exclude_terms": ["FE", "Ultra"],
            "active": true
        }"""
    assert written == CONFIG_TEXT.replace(
        '\n    ],\n    "max', f'{entry}\n    ],\n    "max'
    )
    assert not add_target(path, target)
    assert path.read_bytes().decode() == written


def test_new_limit_is_written_on_one_line(tmp_path):
    path = tmp_path / "discovery.json"
    path.write_bytes(CONFIG_TEXT.encode())
    target, _ = plan_target(
        CONFIG, brand="Samsung", model="Galaxy A56", storages_gb=[256]
    )
    assert add_target(path, target)
    entry = """,
        {
            "key": "samsung_galaxy_a56",
            "brand": "Samsung",
            "model": "Galaxy A56",
            "storages_gb": [256],
            "active": true
        }"""
    assert path.read_bytes().decode() == CONFIG_TEXT.replace(
        '\n    ],\n    "max', f'{entry}\n    ],\n    "max'
    )


def limited_config(limit="[512, 1024]"):
    """CONFIG_TEXT, iPhone 15 hedefinde depolama sınırıyla."""
    return CONFIG_TEXT.replace(
        '"model": "iPhone 15",',
        f'"model": "iPhone 15",\n            "storages_gb": {limit},',
    )


def test_widening_changes_only_the_limit_of_that_target(tmp_path):
    path = tmp_path / "discovery.json"
    path.write_bytes(limited_config().encode())
    [target, *_] = DiscoveryConfig.model_validate_json(limited_config()).targets
    # Arama sürerken başka hedefe elle yapılan değişiklik ezilmemeli.
    edited = limited_config().replace('"model": "X5 Pro"', '"model": "X5 Pro 5G"')
    path.write_bytes(edited.encode())
    assert widen_target(path, target, 256)
    assert path.read_bytes().decode() == edited.replace(
        "[512, 1024]", "[256, 512, 1024]"
    )
    assert not widen_target(path, target, 512)


def test_unlimited_target_is_not_narrowed(tmp_path):
    path = tmp_path / "discovery.json"
    path.write_bytes(CONFIG_TEXT.encode())
    assert not widen_target(path, CONFIG.targets[0], 256)
    assert path.read_bytes().decode() == CONFIG_TEXT


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('"key": "apple_iphone_15"', '"key": "apple_baska"'),
        ('"storages_gb": [512, 1024]', '"exclude_terms": ["Plus"]'),
    ],
)
def test_target_changed_during_the_search_is_not_widened(tmp_path, old, new):
    path = tmp_path / "discovery.json"
    [target, *_] = DiscoveryConfig.model_validate_json(limited_config()).targets
    changed = limited_config().replace(old, new).encode()
    path.write_bytes(changed)
    with pytest.raises(TargetConflict):
        widen_target(path, target, 256)
    assert path.read_bytes() == changed


# --- Süreç yönetimi ------------------------------------------------------------


def run_python(code, log_path, tick=lambda: None, **options):
    return process.run_command(
        [sys.executable, "-c", code], log_path=log_path, tick=tick, **options
    )


def test_command_returns_exit_code_and_logs_large_output(tmp_path):
    # 64 KB'lık boru tamponunu aşan çıktı komutu kilitlememeli.
    code = "import os, sys; print('x' * 300_000); print(os.environ['IS']); sys.exit(2)"
    log = tmp_path / "log" / "is.log"
    assert run_python(code, log, env={"IS": "deneme"}) == 2
    assert log.stat().st_size > 300_000
    assert log.read_text().rstrip().endswith("deneme")


class Halt(Exception):
    pass


def test_stopping_kills_the_whole_process_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(process, "STOP_GRACE_SECONDS", 1)
    beat = tmp_path / "beat"
    grandchild = (
        "import pathlib, signal, time\n"
        "[signal.signal(getattr(signal, n), signal.SIG_IGN)"
        " for n in ('SIGTERM', 'SIGBREAK') if hasattr(signal, n)]\n"
        f"while True: pathlib.Path({str(beat)!r}).write_text(str(time.time()));"
        " time.sleep(0.05)"
    )
    code = (
        "import signal, subprocess, sys\n"
        "[signal.signal(getattr(signal, n), signal.SIG_IGN)"
        " for n in ('SIGTERM', 'SIGBREAK') if hasattr(signal, n)]\n"
        f"subprocess.run([sys.executable, '-c', {grandchild!r}])"
    )

    def tick():
        if beat.exists():
            raise Halt

    with pytest.raises(Halt):
        run_python(code, tmp_path / "is.log", tick)
    time.sleep(0.3)
    last = beat.read_text()
    time.sleep(0.5)
    assert beat.read_text() == last


def test_stopping_lets_the_command_close_itself(tmp_path):
    ready, closed = tmp_path / "ready", tmp_path / "closed"
    code = (
        "import pathlib, signal, time\n"
        "signal.signal(getattr(signal, 'SIGBREAK', signal.SIGTERM),"
        " signal.default_int_handler)\n"
        "try:\n"
        f"    pathlib.Path({str(ready)!r}).touch()\n"
        "    while True: time.sleep(0.05)\n"
        "except KeyboardInterrupt:\n"
        f"    pathlib.Path({str(closed)!r}).touch()\n"
    )

    def tick():
        if ready.exists():
            raise Halt

    with pytest.raises(Halt):
        run_python(code, tmp_path / "is.log", tick)
    assert closed.exists()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", 0),
        ("[keşif 1/2] x · trendyol başladı", 0),
        ("[keşif 1/2] x · trendyol tamamlandı (3 aday)", 0.5),
        ("[keşif 1/2] a tamamlandı\n[keşif 2/2] b başladı", 0.5),
        ("Tur 5 başladı: 8 sayfa\n[2/8] trendyol_1  fiyat", 0.25),
        ("[8/8] trendyol_1  fiyat\nTur tamamlandı", 1),
    ],
)
def test_progress_is_read_from_the_log(tmp_path, text, expected):
    path = tmp_path / "is.log"
    path.write_text(text, encoding="utf-8")
    assert jobs.log_progress(path) == expected
    assert jobs.log_progress(tmp_path / "yok.log") == 0


def test_second_interrupt_cuts_the_wait(monkeypatch):
    killed = []

    class Stubborn:
        pid = 0

        def poll(self):
            return None

        def send_signal(self, number):
            pass

        def wait(self, timeout):
            assert timeout <= process.POLL_SECONDS
            raise KeyboardInterrupt

    monkeypatch.setattr(process, "_kill_tree", killed.append)
    if not process.WINDOWS:
        monkeypatch.setattr(process.os, "killpg", lambda *args: None)
    child = Stubborn()
    with pytest.raises(KeyboardInterrupt):
        process.stop(child)
    assert killed == [child]


# --- Kuyruk --------------------------------------------------------------------


def enqueue(conn, **fields):
    phone = {"brand": "Samsung", "model": "Galaxy A56", "storage_gb": 256, **fields}
    target = {"network": None, "exclude_terms": [], **phone}
    return store.enqueue_onboarding(conn, target, uuid4().hex).job.id


def row(conn, job_id, *columns):
    names = ", ".join(columns)
    return conn.execute(
        f"SELECT {names} FROM scrape_jobs WHERE id = %s", (job_id,)
    ).fetchone()


def expire(db, job_id):
    db.execute(
        "UPDATE scrape_jobs SET lease_expires_at = now() - interval '1 second'"
        " WHERE id = %s",
        (job_id,),
    )


def test_claim_takes_each_job_once_in_order(seller_db, db):
    first, second = enqueue(seller_db), enqueue(seller_db, storage_gb=128)
    db.execute("UPDATE scrape_jobs SET priority = 5 WHERE id = %s", (second,))
    later = enqueue(seller_db, storage_gb=512)
    db.execute(
        "UPDATE scrape_jobs SET run_after = now() + interval '1 hour' WHERE id = %s",
        (later,),
    )
    with connect(os.environ["TEST_SELLER_DATABASE_URL"]) as other:
        assert queue.claim(seller_db, "a").id == second
        assert queue.claim(other, "b").id == first
        assert queue.claim(other, "b") is None
    assert row(db, first, "status", "worker_id", "attempt") == ("running", "b", 1)


def test_heartbeat_reports_cancel_and_lost_lease(seller_db):
    job_id = enqueue(seller_db)
    queue.claim(seller_db, "a")
    assert not queue.heartbeat(seller_db, job_id, "a", "discovering", 40)
    # İlerleme geri gitmez.
    queue.heartbeat(seller_db, job_id, "a", "discovering", 10)
    assert row(seller_db, job_id, "stage", "progress_pct") == ("discovering", 40)
    store.cancel_job(seller_db, job_id)
    assert queue.heartbeat(seller_db, job_id, "a", "discovering", 41)
    with pytest.raises(queue.LeaseLost):
        queue.heartbeat(seller_db, job_id, "b", "discovering", 50)
    with pytest.raises(queue.LeaseLost):
        queue.finish(seller_db, job_id, "b", "succeeded", result={})


def test_requeue_refunds_the_attempt_but_honours_cancel(seller_db):
    job_id = enqueue(seller_db)
    queue.claim(seller_db, "a")
    delay = timedelta(0)
    options = {"stage": queue.WAITING_LOCK, "delay": delay, "refund": True}
    assert queue.requeue(seller_db, job_id, "a", **options) == "queued"
    assert row(seller_db, job_id, "attempt", "stage", "worker_id") == (
        0,
        "waiting_lock",
        None,
    )
    queue.claim(seller_db, "a")
    store.cancel_job(seller_db, job_id)
    assert queue.requeue(seller_db, job_id, "a", **options) == "cancelled"
    assert row(seller_db, job_id, "completed_at")[0] is not None


def test_stale_jobs_return_to_the_queue_or_close(seller_db, db):
    fresh = enqueue(seller_db)
    retry = enqueue(seller_db, storage_gb=128)
    spent = enqueue(seller_db, storage_gb=512)
    cancelled = enqueue(seller_db, storage_gb=1024)
    db.execute("UPDATE scrape_jobs SET max_attempts = 1 WHERE id = %s", (spent,))
    while queue.claim(seller_db, "olen"):
        pass
    store.cancel_job(seller_db, cancelled)
    for job_id in (retry, spent, cancelled):
        expire(db, job_id)
    assert dict(queue.recover_stale(seller_db)) == {
        retry: "queued",
        spent: "failed",
        cancelled: "cancelled",
    }
    assert row(db, fresh, "status")[0] == "running"
    assert row(db, spent, "problem_detail")[0]["code"] == "worker_lost"
    assert row(db, retry, "run_after > now()", "worker_id") == (True, None)
    assert queue.recover_stale(seller_db) == []


def test_only_one_worker_holds_the_database(seller_db):
    assert queue.try_lock_worker(seller_db)
    with connect(os.environ["TEST_SELLER_DATABASE_URL"]) as other:
        assert not queue.try_lock_worker(other)


# --- İş akışı ------------------------------------------------------------------

PHONE_KEY = "samsung_galaxy_a56"


def candidate(platform, storage_gb=256, number="900000001"):
    product_id = number if platform == "trendyol" else f"HBCV0000{number[-6:]}"
    return DiscoveryCandidate(
        target_key=PHONE_KEY,
        platform=platform,
        platform_product_id=product_id,
        url=f"https://www.{platform}.com/samsung-galaxy-a56-p-{product_id}",
        brand="Samsung",
        model="Galaxy A56",
        storage_gb=storage_gb,
        color="Siyah",
    )


class Site:
    """Sahte pazaryerleri ve komut çalıştırıcı; `before` komuttan önce çağrılır."""

    def __init__(self, monkeypatch):
        self.monkeypatch = monkeypatch
        self.found = {
            "trendyol": [candidate("trendyol")],
            "hepsiburada": [candidate("hepsiburada")],
        }
        self.networks, self.titles = {}, {}
        self.offer = OFFER
        self.commands = []
        self.before = lambda name, tick: None
        self.after = lambda name, tick: None

    def run_command(self, args, *, log_path, env, tick):
        name = args[2].removeprefix("app.")
        if any(arg.startswith("--apply-report=") for arg in args):
            name = "save"
        self.commands.append(name)
        assert args[:2] == [sys.executable, "-m"]
        self.before(name, tick)
        with self.monkeypatch.context() as patch:
            for key, value in (env or {}).items():
                patch.setenv(key, value)
            if name != "collection":
                patch.setattr(
                    discovery_service,
                    "_adapter",
                    lambda platform: fixed_adapter(
                        platform, self.found[platform], self.networks, self.titles
                    ),
                )
                code = discovery_main(args[3:])
            else:
                behaviours = {
                    item["listing_id"]: self.offer
                    for item in json.loads(Settings().catalog_path.read_text("utf-8"))[
                        "listings"
                    ]
                }
                patch.setattr(
                    collection_service, "create_scraper", FakeScrapers(behaviours)
                )
                code = collection_main(args[3:])
        self.after(name, tick)
        return code


@pytest.fixture
def site(seller_db, tmp_path, monkeypatch):
    write_catalog(tmp_path / "catalog.json")
    (tmp_path / "discovery.json").write_bytes(CONFIG_TEXT.encode())
    (tmp_path / "runtime.json").write_text("{}", encoding="utf-8")
    for name, value in {
        "CATALOG_PATH": "catalog.json",
        "DISCOVERY_PATH": "discovery.json",
        "RUNTIME_PATH": "runtime.json",
        "SCRAPE_LOCK_PATH": "scrape.lock",
        "LOG_DIR": "logs",
        "DISCOVERY_REPORT_DIR": "reports",
    }.items():
        monkeypatch.setenv(name, str(tmp_path / value))
    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    monkeypatch.setattr(jobs, "HEARTBEAT_SECONDS", 0)
    fake = Site(monkeypatch)
    monkeypatch.setattr(jobs, "run_command", fake.run_command)
    return fake


@pytest.fixture
def worker(seller_db, site):
    return Worker(seller_db, Settings(), clock=lambda: NOON, out=lambda text: None)


def ready_again(db, job_id):
    db.execute("UPDATE scrape_jobs SET run_after = now() WHERE id = %s", (job_id,))


def config_keys():
    return [target.key for target in Settings().discovery().targets]


def written_files():
    settings = Settings()
    return settings.discovery_path.read_bytes(), settings.catalog_path.read_bytes()


def catalog():
    return Catalog.model_validate_json(Settings().catalog_path.read_text("utf-8"))


def test_new_phone_is_found_added_and_priced(worker, site, seller_db, db):
    job_id = enqueue(seller_db)
    assert worker.run_next() == "succeeded"
    job = store.read_job(seller_db, job_id)
    assert (job.status, job.stage, job.progress_pct) == ("succeeded", "succeeded", 100)
    assert job.problem_detail is None
    run_id = job.result.pop("run_id")
    assert job.result == {
        "product_key": f"{PHONE_KEY}_256gb",
        "offers": 2,
        "sold_out": 0,
        "errors": 0,
    }
    # Yalnız yeni telefon okunur ve tur zamanlanmış sayılmaz (ML serisine girmez).
    assert db.execute(
        'SELECT "trigger", status, planned_count FROM collection_runs'
        " WHERE run_id = %s",
        (run_id,),
    ).fetchone() == ("manual", "completed", 2)
    target = Settings().discovery().targets[-1]
    assert (target.key, target.storages_gb) == (PHONE_KEY, [256])
    assert site.commands == ["discovery", "save", "collection"]
    assert len(list(Settings().discovery_report_dir.glob("is_*.json"))) == 1
    assert worker.run_next() is None


def test_unknown_phone_fails_without_touching_the_settings(worker, site, seller_db):
    site.found = {"trendyol": [], "hepsiburada": []}
    before = (
        Settings().discovery_path.read_bytes(),
        Settings().catalog_path.read_bytes(),
    )
    job_id = enqueue(seller_db)
    assert worker.run_next() == "failed"
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "phone_not_found"
    assert before == (
        Settings().discovery_path.read_bytes(),
        Settings().catalog_path.read_bytes(),
    )


def test_plus_model_never_takes_the_pages_of_the_base_phone(worker, seller_db):
    job_id = enqueue(seller_db, model="Galaxy A56+")
    assert worker.run_next() == "failed"
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "phone_not_found"
    assert len(catalog().products) == 2


TITLE_5G = "Samsung Galaxy A56 5G 256 GB"


def page_ids(site):
    return [page.platform_product_id for [page] in site.found.values()]


def test_4g_and_5g_phones_are_not_merged(worker, site, seller_db, db):
    first, second = page_ids(site)
    site.networks = {first: "4.5G"}
    site.titles = {second: TITLE_5G}
    before = written_files()
    job_id = enqueue(seller_db)
    assert worker.run_next() == "failed"
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "network_required"
    assert written_files() == before
    # Ağ seçilince hedefin anahtarı da ayrılır.
    for name, [page] in site.found.items():
        site.found[name] = [page.model_copy(update={"target_key": f"{PHONE_KEY}_5g"})]
    enqueue(seller_db, network="5G")
    assert worker.run_next() == "succeeded"
    [product] = [p for p in catalog().products if p.model == "Galaxy A56"]
    assert product.product_key == f"{PHONE_KEY}_5g_256gb"
    pages = [p for p in catalog().listings if p.product_id == product.product_id]
    assert [page.platform for page in pages] == ["hepsiburada"]


@pytest.mark.parametrize(
    ("networks", "titled", "expected"),
    [
        ((None, None), 2, ("5G", [])),
        ((None, None), 1, (None, [])),
        (("4.5G", "4.5G"), 0, (None, ["5G"])),
        (("4.5G", None), 0, (None, [])),
        # Satıcı alanı güvenilmez: gerçek 5G telefon (S25 Ultra) böyle görünüyor.
        (("4.5G", "5G"), 0, (None, [])),
    ],
)
def test_new_target_keeps_only_what_every_page_proves(
    worker, site, seller_db, networks, titled, expected
):
    site.networks = dict(zip(page_ids(site), networks))
    site.titles = dict.fromkeys(page_ids(site)[:titled], TITLE_5G)
    enqueue(seller_db)
    assert worker.run_next() == "succeeded"
    target = Settings().discovery().targets[-1]
    assert (target.key, target.network, target.exclude_terms) == (PHONE_KEY, *expected)


def test_catalog_and_settings_are_written_under_one_lock(worker, site, seller_db):
    busy = []

    def check(name, tick):
        try:
            with scrape_lock(Settings().lock_path):
                busy.append((name, False))
        except ScrapeBusy:
            busy.append((name, True))

    site.before = site.after = check
    enqueue(seller_db)
    assert worker.run_next() == "succeeded"
    assert busy == [
        (name, name == "save")
        for name in ("discovery", "save", "collection")
        for _ in range(2)
    ]


def test_missing_capacity_names_the_ones_found(worker, site, seller_db):
    before = written_files()
    job_id = enqueue(seller_db, storage_gb=512)
    assert worker.run_next() == "failed"
    problem = row(seller_db, job_id, "problem_detail")[0]
    assert problem["code"] == "capacity_not_found"
    assert "bulunan: 256 GB" in problem["message"]
    # İstenmeyen kapasite de eklenmez.
    assert written_files() == before
    assert site.commands == ["discovery"]


def storages():
    return sorted(p.storage_gb for p in catalog().products if p.model == "Galaxy A56")


def both_storages(site):
    """İki pazaryerinde de 256 ve 512 GB sayfası olan telefon."""
    for platform, pages in site.found.items():
        pages.append(candidate(platform, 512, "900000002"))


def test_only_the_wanted_storage_is_added(worker, site, seller_db):
    both_storages(site)
    first = enqueue(seller_db, storage_gb=512)
    assert worker.run_next() == "succeeded"
    assert row(seller_db, first, "result")[0]["product_key"] == f"{PHONE_KEY}_512gb"
    assert storages() == [512]
    after_first = Settings().discovery_path.read_bytes().decode()
    # Diğer depolama sonradan istenince sınır genişler; dosyanın kalanı aynı kalır.
    enqueue(seller_db, storage_gb=256)
    assert worker.run_next() == "succeeded"
    assert storages() == [256, 512]
    assert Settings().discovery_path.read_bytes().decode() == after_first.replace(
        "[512]", "[256, 512]"
    )


def test_unlimited_target_still_takes_every_storage(worker, site, seller_db):
    both_storages(site)
    path = Settings().discovery_path
    add_target(
        path, DiscoveryTarget(key=PHONE_KEY, brand="Samsung", model="Galaxy A56")
    )
    before = path.read_bytes()
    enqueue(seller_db)
    assert worker.run_next() == "succeeded"
    assert storages() == [256, 512]
    assert path.read_bytes() == before


@pytest.fixture
def limited(worker, site, seller_db):
    """256 GB ile sınırlı ve katalogda olan telefon."""
    enqueue(seller_db)
    assert worker.run_next() == "succeeded"
    site.commands.clear()
    return site


def test_missing_storage_does_not_widen_the_limit(limited, worker, seller_db):
    before = written_files()
    job_id = enqueue(seller_db, storage_gb=512)
    assert worker.run_next() == "failed"
    problem = row(seller_db, job_id, "problem_detail")[0]
    assert problem["code"] == "capacity_not_found"
    assert "bulunan: 256 GB" in problem["message"]
    assert written_files() == before
    assert limited.commands == ["discovery"]


def test_cancelled_or_failed_search_does_not_widen_the_limit(
    limited, worker, seller_db
):
    both_storages(limited)
    before = written_files()

    def fail(name, tick):
        raise OSError("disk")

    limited.before = fail
    job_id = enqueue(seller_db, storage_gb=512)
    assert worker.run_next() == "queued"
    assert written_files() == before
    store.cancel_job(seller_db, job_id)
    job_id = enqueue(seller_db, storage_gb=512)
    cancel_during(limited, seller_db, job_id, "discovery", "before")
    assert worker.run_next() == "cancelled"
    assert written_files() == before


@pytest.mark.parametrize(
    ("moment", "repeated"), [("before", ["discovery", "save"]), ("after", [])]
)
def test_interrupted_widening_is_completed_by_the_next_attempt(
    limited, worker, seller_db, db, moment, repeated
):
    both_storages(limited)

    def crash(name, tick):
        if name == "save":
            raise OSError("disk")

    setattr(limited, moment, crash)
    job_id = enqueue(seller_db, storage_gb=512)
    assert worker.run_next() == "queued"
    setattr(limited, moment, lambda name, tick: None)
    ready_again(db, job_id)
    assert worker.run_next() == "succeeded"
    assert Settings().discovery().targets[-1].storages_gb == [256, 512]
    assert storages() == [256, 512]
    assert limited.commands == ["discovery", "save", *repeated, "collection"]


def test_target_edited_during_the_search_is_searched_again(
    limited, worker, seller_db, db
):
    both_storages(limited)
    path = Settings().discovery_path

    def edit(name, tick):
        text = path.read_text("utf-8")
        path.write_text(
            text.replace('"storages_gb"', '"exclude_terms": ["Ultra"],\n"storages_gb"'),
            "utf-8",
        )

    limited.after = edit
    before = Settings().catalog_path.read_bytes()
    job_id = enqueue(seller_db, storage_gb=512)
    assert worker.run_next() == "queued"
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "discovery_failed"
    assert limited.commands == ["discovery"]
    assert Settings().catalog_path.read_bytes() == before
    limited.after = lambda name, tick: None
    ready_again(db, job_id)
    assert worker.run_next() == "succeeded"
    assert Settings().discovery().targets[-1].storages_gb == [256, 512]


def add_phone_without_page(*, active=True):
    """256 GB telefonu kataloğa sayfasız yazar; hedefi 128 GB ile sınırlıdır."""
    path = Settings().catalog_path
    data = json.loads(path.read_text("utf-8"))
    data["products"].append(
        {
            "product_id": 99,
            "product_key": f"{PHONE_KEY}_256gb",
            "brand": "Samsung",
            "model": "Galaxy A56",
            "storage_gb": 256,
            "active": active,
        }
    )
    path.write_text(json.dumps(data), encoding="utf-8")
    target, _ = plan_target(
        CONFIG, brand="Samsung", model="Galaxy A56", storages_gb=[128]
    )
    add_target(Settings().discovery_path, target)


def test_page_of_another_storage_alone_writes_nothing(worker, site, seller_db):
    add_phone_without_page()
    site.found = {
        "trendyol": [candidate("trendyol", 128, "900000002")],
        "hepsiburada": [],
    }
    before = written_files()
    job_id = enqueue(seller_db)
    assert worker.run_next() == "failed"
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "no_active_page"
    assert written_files() == before


def test_closed_phone_is_neither_searched_nor_opened(worker, site, seller_db):
    add_phone_without_page(active=False)
    before = written_files()
    job_id = enqueue(seller_db)
    assert worker.run_next() == "failed"
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "product_inactive"
    assert site.commands == []
    assert written_files() == before


def test_phone_in_catalog_skips_the_search(worker, site, seller_db):
    job_id = enqueue(seller_db, brand="apple", model="iphone 15", storage_gb=128)
    assert worker.run_next() == "succeeded"
    assert site.commands == ["collection"]
    assert row(seller_db, job_id, "result")[0]["offers"] == 6


def test_busy_lock_postpones_without_using_an_attempt(worker, seller_db):
    job_id = enqueue(seller_db)
    with scrape_lock(Settings().lock_path):
        assert worker.run_next() == "queued"
    assert row(seller_db, job_id, "stage", "attempt", "run_after > now()") == (
        "waiting_lock",
        0,
        True,
    )


def test_unreadable_prices_are_retried_from_the_price_step(worker, site, seller_db, db):
    site.offer = FetchError("network", "Bağlantı yok")
    job_id = enqueue(seller_db)
    assert worker.run_next() == "queued"
    assert row(seller_db, job_id, "stage", "attempt") == ("retrying", 1)
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "prices_unreadable"
    assert worker.run_next() is None  # Bekleme süresi dolmadı.
    site.offer = OFFER
    ready_again(db, job_id)
    assert worker.run_next() == "succeeded"
    assert site.commands == ["discovery", "save", "collection", "collection"]
    assert row(seller_db, job_id, "problem_detail") == (None,)


def test_attempts_run_out(worker, site, seller_db, db):
    site.offer = FetchError("network", "Bağlantı yok")
    job_id = enqueue(seller_db)
    for expected in ("queued", "queued", "failed"):
        assert worker.run_next() == expected
        ready_again(db, job_id)
    assert row(seller_db, job_id, "attempt", "status") == (3, "failed")


def cancel_during(site, seller_db, job_id, name, moment):
    def cancel(command, tick):
        if command == name:
            store.cancel_job(seller_db, job_id)
            tick()

    setattr(site, moment, cancel)


@pytest.mark.parametrize("moment", ["before", "after"])
def test_cancel_during_the_search_changes_nothing(worker, site, seller_db, moment):
    before = written_files()
    job_id = enqueue(seller_db)
    cancel_during(site, seller_db, job_id, "discovery", moment)
    assert worker.run_next() == "cancelled"
    assert written_files() == before


@pytest.mark.parametrize(
    ("moment", "repeated"), [("before", ["discovery", "save"]), ("after", [])]
)
def test_interrupted_save_is_completed_by_the_next_attempt(
    worker, site, seller_db, db, moment, repeated
):
    def crash(name, tick):
        if name == "save":
            raise OSError("disk")

    site.titles = dict.fromkeys(page_ids(site), TITLE_5G)
    setattr(site, moment, crash)
    job_id = enqueue(seller_db)
    assert worker.run_next() == "queued"
    setattr(site, moment, lambda name, tick: None)
    ready_again(db, job_id)
    assert worker.run_next() == "succeeded"
    # İlk denemede kanıtlanan ağ kaybolmaz, telefon ikinci kez eklenmez.
    [target] = [t for t in Settings().discovery().targets if t.key == PHONE_KEY]
    assert target.network == "5G"
    assert [p.model for p in catalog().products].count("Galaxy A56") == 1
    assert site.commands == ["discovery", "save", *repeated, "collection"]


def test_phone_without_a_new_page_gets_no_target(worker, site, seller_db):
    # Telefon katalogda duruyor ama bütün sayfaları elle kapatılmış.
    path = Settings().catalog_path
    data = json.loads(path.read_text("utf-8"))
    product = {
        **data["products"][0],
        "product_id": 99,
        "product_key": f"{PHONE_KEY}_256gb",
        "brand": "Samsung",
        "model": "Galaxy A56",
        "storage_gb": 256,
    }
    data["products"].append(product)
    for [page] in site.found.values():
        data["listings"].append(
            {
                **data["listings"][0],
                "listing_id": f"{page.platform}_{page.platform_product_id.lower()}",
                "product_id": 99,
                "platform": page.platform,
                "url": page.url,
                "color": page.color,
                "active": False,
            }
        )
    path.write_text(json.dumps(data), encoding="utf-8")
    before = written_files()
    job_id = enqueue(seller_db)
    assert worker.run_next() == "failed"
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "no_active_page"
    assert written_files() == before


@pytest.mark.parametrize(
    ("name", "moment"), [("save", "before"), ("collection", "before")]
)
def test_cancel_after_the_phone_is_added_finishes_the_job(
    worker, site, seller_db, name, moment
):
    job_id = enqueue(seller_db)
    cancel_during(site, seller_db, job_id, name, moment)
    assert worker.run_next() == "succeeded"
    assert PHONE_KEY in config_keys()


def test_job_stops_before_the_next_scheduled_tour(worker, site, seller_db):
    now = NOON.replace(hour=21, minute=44)
    worker.clock = lambda: now

    def near_the_tour(name, tick):
        nonlocal now
        now = NOON.replace(hour=21, minute=58)
        tick()

    site.before = near_the_tour
    job_id = enqueue(seller_db)
    assert worker.run_next() == "queued"
    assert site.commands == ["discovery"]  # Komut başlamıştı; süren iş durdu.
    assert row(seller_db, job_id, "stage", "attempt") == ("waiting_schedule", 0)


def test_stopping_the_worker_returns_the_job(worker, site, seller_db):
    def interrupt(name, tick):
        raise KeyboardInterrupt

    site.before = interrupt
    job_id = enqueue(seller_db)
    with pytest.raises(KeyboardInterrupt):
        worker.run_next()
    assert row(seller_db, job_id, "status", "stage", "attempt") == (
        "queued",
        "interrupted",
        0,
    )


@pytest.mark.parametrize(
    "error", [psycopg.OperationalError("koptu"), queue.LeaseLost("is")]
)
def test_stopping_works_when_the_job_cannot_be_returned(
    worker, site, seller_db, monkeypatch, error
):
    def interrupt(name, tick):
        raise KeyboardInterrupt

    def fail(*args, **options):
        raise error

    site.before = interrupt
    monkeypatch.setattr(queue, "requeue", fail)
    enqueue(seller_db)
    with pytest.raises(KeyboardInterrupt):
        worker.run_next()


def test_worker_rows_are_readable_through_the_api(
    worker, site, seller_db, api_db, monkeypatch
):
    monkeypatch.setenv("API_DATABASE_URL", os.environ["TEST_API_DATABASE_URL"])
    monkeypatch.setenv("SELLER_DATABASE_URL", os.environ["TEST_SELLER_DATABASE_URL"])
    done, failed = enqueue(seller_db), enqueue(seller_db, brand="POCO", model="X5 Pro")
    retry = enqueue(seller_db, brand="Apple", model="iPhone 15", storage_gb=128)
    assert [worker.run_next(), worker.run_next()] == ["succeeded", "failed"]
    site.offer = FetchError("network", "Bağlantı yok")
    assert worker.run_next() == "queued"
    with TestClient(create_app(), base_url="http://127.0.0.1:8000") as client:
        items = client.get("/api/v1/jobs").json()["items"]
    jobs_by_id = {item["id"]: item for item in items}
    assert jobs_by_id[str(done)]["result"]["product_key"] == f"{PHONE_KEY}_256gb"
    assert jobs_by_id[str(done)]["error"] is None
    assert jobs_by_id[str(failed)]["result"] is None
    assert jobs_by_id[str(failed)]["error"]["code"] == "target_inactive"
    assert jobs_by_id[str(retry)]["stage"] == "retrying"
    assert jobs_by_id[str(retry)]["error"]["code"] == "prices_unreadable"


def test_program_error_does_not_stop_the_worker(worker, site, seller_db, capsys):
    def broken(name, tick):
        raise KeyError("ic_ayrinti")

    site.before = broken
    job_id = enqueue(seller_db)
    assert worker.run_next() == "queued"
    problem = row(seller_db, job_id, "problem_detail")[0]
    assert problem["code"] == "unexpected"
    assert "ic_ayrinti" not in problem["message"]
    assert "KeyError" in capsys.readouterr().err


def test_lost_connection_and_lost_lease_leave_the_job(worker, site, seller_db, db):
    def lose(name, tick):
        db.execute("UPDATE scrape_jobs SET worker_id = 'baska'")
        tick()

    site.before = lose
    job_id = enqueue(seller_db)
    assert worker.run_next() == "lost"
    assert row(seller_db, job_id, "status") == ("running",)

    def disconnect(name, tick):
        raise psycopg.OperationalError("koptu")

    site.before = disconnect
    enqueue(seller_db, storage_gb=128)
    with pytest.raises(psycopg.OperationalError):
        worker.run_next()


@pytest.mark.parametrize(
    ("product_key", "status", "code"),
    [
        ("poco_x6_pro_512gb", "succeeded", None),
        ("yok_128gb", "failed", "product_not_found"),
        ("--scheduled", "failed", "invalid_payload"),
    ],
)
def test_refresh_reads_only_the_given_product(
    worker, site, seller_db, db, product_key, status, code
):
    db.execute(
        "INSERT INTO scrape_jobs (job_type, dedupe_key, payload)"
        " VALUES ('refresh_product', 'x', %s)",
        (Jsonb({"product_key": product_key}),),
    )
    assert worker.run_next() == status
    result, problem = db.execute(
        "SELECT result, problem_detail FROM scrape_jobs"
    ).fetchone()
    assert (problem or {}).get("code") == code
    if status == "succeeded":
        assert (result["product_key"], result["offers"]) == (product_key, 1)


def test_missed_tour_goes_first(worker, db):
    worker.clock = lambda: NOON.replace(hour=23, minute=5)
    worker.awake_since = worker.clock()
    assert worker.blocked_until() == NOON.replace(hour=23, minute=25)
    # Açılıştan uzun süre sonra tur hâlâ yoksa telafi edilmeyecektir.
    worker.awake_since = NOON.replace(hour=22, minute=40)
    assert worker.blocked_until() is None
    worker.awake_since = worker.clock()
    db.execute(
        "INSERT INTO collection_runs"
        " (trigger, status, started_at, catalog_sha256, planned_count)"
        " VALUES ('scheduled', 'running', %s, %s, 0)",
        (NOON.replace(hour=23, minute=4).astimezone(), "0" * 64),
    )
    assert worker.blocked_until() is None


def test_waking_from_sleep_counts_as_a_new_start(worker):
    worker.clock = lambda: NOON + timedelta(seconds=30)
    worker.watch()
    assert worker.awake_since == NOON
    worker.clock = lambda: NOON + timedelta(hours=2)
    worker.watch()
    assert worker.awake_since == NOON + timedelta(hours=2)


# --- Gerçek süreçler -----------------------------------------------------------


@pytest.fixture
def real_worker(worker, monkeypatch, tmp_path):
    """Komutları gerçekten süreç olarak açar.

    Platformlar kapalı olduğu için keşif hiçbir siteye istek atmadan biter.
    """
    monkeypatch.setattr(jobs, "run_command", process.run_command)
    platforms = [{**item, "active": False} for item in PLATFORMS]
    write_catalog(tmp_path / "catalog.json", platforms=platforms)
    return worker


def test_real_discovery_process_uses_the_trial_settings(real_worker, seller_db):
    before = Settings().discovery_path.read_bytes()
    job_id = enqueue(seller_db)
    assert real_worker.run_next() == "failed"
    # Hedef asıl ayarda yok; komut onu yalnız deneme kopyasında bulabilir.
    assert row(seller_db, job_id, "problem_detail")[0]["code"] == "phone_not_found"
    assert Settings().discovery_path.read_bytes() == before
    [log] = Settings().log_dir.glob("is_*_discovering.log")
    assert "Özet: yeni ürün 0" in log.read_text(encoding="utf-8")


def test_real_process_respects_the_scrape_lock(real_worker, seller_db):
    job_id = enqueue(seller_db)
    with scrape_lock(Settings().lock_path):
        assert real_worker.run_next() == "queued"
    assert row(seller_db, job_id, "stage") == ("waiting_lock",)


def test_stopped_tour_is_closed_instead_of_left_running(site, db, seller_db, tmp_path):
    # 'running' kalan tur 11:00 gölge görüntüsünü engellerdi.
    ready = tmp_path / "ready"
    code = f"""
import pathlib, runpy, sys, time
import app.collection.service as service

class Slow:
    def fetch(self, listing):
        pathlib.Path({str(ready)!r}).touch()
        while True:
            time.sleep(0.05)
    def close(self):
        pass

service.create_scraper = lambda *args: Slow()
sys.argv = ["app.collection", "--prefix=poco_"]
runpy.run_module("app.collection", run_name="__main__")
"""

    def tick():
        if ready.exists():
            raise Halt

    with pytest.raises(Halt):
        run_python(code, tmp_path / "is.log", tick)
    assert db.execute("SELECT status FROM collection_runs").fetchall() == [
        ("interrupted",)
    ]


# --- Komut satırı --------------------------------------------------------------


@pytest.fixture
def cli(site, seller_db, monkeypatch):
    monkeypatch.setenv("SELLER_DATABASE_URL", os.environ["TEST_SELLER_DATABASE_URL"])
    monkeypatch.setattr(worker_cli.signal, "signal", lambda *args: None)
    monkeypatch.setattr(Worker, "blocked_until", lambda self: None)
    # Test tur saatine yakın koşsa da sonuç değişmesin.
    monkeypatch.setattr(schedule, "quiet_until", lambda *args: None)
    monkeypatch.setattr(schedule, "next_start", lambda now: now + timedelta(days=1))
    return seller_db


def test_once_runs_one_job_and_reports_it(cli, capsys):
    assert worker_cli.main(["--once"]) == 0
    assert "bekleyen iş yok" in capsys.readouterr().out
    enqueue(cli)
    enqueue(cli, brand="POCO", model="X5 Pro")
    assert worker_cli.main(["--once"]) == 0
    assert worker_cli.main(["--once"]) == 2
    assert "target_inactive" in capsys.readouterr().out


def test_supervised_worker_stops_when_its_window_closes(site, seller_db, tmp_path):
    env = {**os.environ, "SELLER_DATABASE_URL": os.environ["TEST_SELLER_DATABASE_URL"]}
    log = tmp_path / "logs" / "worker.log"

    def wait_for(text):
        deadline = time.monotonic() + 30
        while not log.is_file() or text not in log.read_text("utf-8"):
            assert time.monotonic() < deadline, f"günlükte yok: {text}"
            time.sleep(0.1)

    command = [sys.executable, "-m", "app.worker", "--supervised"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, env=env) as child:
        try:
            wait_for("kuyruk izleniyor")
            # Aynı veritabanında ikinci süreç, okuma iş parçacığı açıkken çıkar.
            second = subprocess.Popen(command, stdin=subprocess.PIPE, env=env)
            with second:
                assert second.wait(30) == 3
            child.stdin.close()
            assert child.wait(30) == 130
        finally:
            child.kill()
    text = log.read_text("utf-8")
    assert "Başka bir worker zaten çalışıyor" in text
    assert "Worker durduruldu" in text


def test_second_worker_and_blocked_schedule_exit_with_3(cli, monkeypatch, capsys):
    assert queue.try_lock_worker(cli)
    assert worker_cli.main([]) == 3
    cli.execute("SELECT pg_advisory_unlock_all()")
    monkeypatch.setattr(Worker, "blocked_until", lambda self: NOON)
    enqueue(cli)
    assert worker_cli.main(["--once"]) == 3
    assert "12:30" in capsys.readouterr().err


def test_wrong_database_or_role_does_not_start(cli, monkeypatch, capsys):
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://fiyat_takip@localhost:5432/baska_db"
    )
    assert worker_cli.main(["--once"]) == 1
    assert "farklı veritabanlarını" in capsys.readouterr().err
    name = os.environ["TEST_DATABASE_URL"].rsplit("/", 1)[1]
    monkeypatch.setenv("DATABASE_URL", f"postgresql://fiyat_takip@10.0.0.9/{name}")
    assert worker_cli.main(["--once"]) == 1
    assert "farklı veritabanlarını" in capsys.readouterr().err
    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    monkeypatch.setenv("SELLER_DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    assert worker_cli.main(["--once"]) == 1
    assert "izinleri uygun değil" in capsys.readouterr().err
