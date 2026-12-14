"""Zamanlanmış turları, etkin bağlantıları ve yerel işletim dosyalarını özetler."""

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, time, timedelta
from pathlib import Path

import psycopg

from app.collection.service import active_listing_products, plan_listings
from app.console import utf8_output
from app.contracts import Catalog, DiscoveryReport
from app.database.runs import find_persistent_listing_alerts, online_scheduled_runs
from app.ml.series import ISTANBUL, scheduled_slot
from app.settings import Settings

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.api_ui_check import CheckError, configured_url, validate_reader  # noqa: E402
from tools.health_report import write_report  # noqa: E402


def read_runs(now, count, active):
    start = datetime.combine(now.date() - timedelta(days=14), time(10), ISTANBUL)
    with psycopg.connect(
        configured_url(),
        connect_timeout=5,
        options="-c default_transaction_read_only=on -c statement_timeout=10s",
    ) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        validate_reader(conn)
        runs = conn.execute(
            """SELECT run_id, started_at, status,
                      COALESCE((
                          SELECT bool_and(c.error_code IS NOT DISTINCT FROM 'network')
                          FROM public.listing_checks c WHERE c.run_id = r.run_id
                      ), false)
               FROM public.collection_runs r
               WHERE trigger = 'scheduled' AND started_at BETWEEN %s AND %s
               ORDER BY started_at, run_id""",
            (start, now),
        ).fetchall()
        online = [
            run_id for run_id, _ in online_scheduled_runs(conn, now=now, limit=count)
        ]
        alerts = find_persistent_listing_alerts(conn, active, threshold=count, now=now)
    return runs, online, alerts


def window_health(runs, today, days):
    first = today - timedelta(days=days)
    slots = defaultdict(list)
    issues = []
    network_only = []
    for run_id, started, status, network_failed in runs:
        day, hour = scheduled_slot(started)
        if not first <= day < today:
            continue
        planned = datetime.combine(day, time(hour), ISTANBUL)
        delay = int((started - planned).total_seconds() // 60)
        slots[planned].append(status)
        if network_failed:
            network_only.append(run_id)
        if delay or status != "completed":
            issues.append(dict(run_id=run_id, status=status, delay_minutes=delay))
    expected = [
        datetime.combine(first + timedelta(days=i), time(h), ISTANBUL)
        for i in range(days)
        for h in (10, 22)
    ]
    return dict(
        days=days,
        expected=len(expected),
        completed_runs=sum(values.count("completed") for values in slots.values()),
        completed=sum("completed" in slots[s] for s in expected),
        missing=[s.isoformat() for s in expected if not slots[s]],
        duplicate=[s.isoformat() for s in expected if len(slots[s]) > 1],
        issues=issues,
        network_only=network_only,
    )


def file_health(settings, today):
    logs, discovery = settings.log_dir, settings.discovery_report_dir
    # Eksik veya erişilemeyen klasör boş bir envanter gibi raporlanmasın.
    log_files, discovery_files = list(logs.iterdir()), list(discovery.iterdir())
    reports = sorted(p for p in discovery_files if p.match("kesif_*.json"))
    latest = reports[-1] if reports else None
    unseen, reappeared = [], []
    if latest:
        report = DiscoveryReport.model_validate_json(latest.read_bytes())
        unseen = report.retained_unobserved_listings
        reappeared = report.reappeared_passive_listings
    incomplete = []
    for path in sorted(log_files):
        match = re.fullmatch(
            r"(?:tur|kesif|golge)_(\d{4}-\d\d-\d\d)_.*\.log", path.name
        )
        if (
            match
            and (today - timedelta(days=14)).isoformat() <= match[1] < today.isoformat()
        ):
            lines = path.read_text(encoding="utf-8-sig").splitlines()
            if not lines or not re.fullmatch(r"Çıkış kodu: \d+", lines[-1]):
                incomplete.append(path.name)
    sizes = {
        key: sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
        for key, folder in (("logs", logs), ("discovery", discovery))
    }
    return dict(
        latest_discovery=latest.name if latest else None,
        reappeared_passive_listings=reappeared,
        pending=sorted(p.name for p in discovery_files if p.match("pending_*.json")),
        incomplete_logs=incomplete,
        bytes=sizes,
    ), set(unseen)


def build(settings, now, count):
    catalog = Catalog.model_validate_json(settings.catalog_path.read_bytes())
    listings = plan_listings(catalog)
    covered = {item.product_id for item in listings}
    empty = [
        p.product_key
        for p in catalog.products
        if p.active and p.product_id not in covered
    ]
    files, unseen = file_health(settings, now.date())
    runs, online, alerts = read_runs(now, count, active_listing_products(catalog))
    alarms = [
        dict(
            listing_id=a.listing_id,
            errors=list(a.errors),
            retained_unobserved=(
                a.listing_id in unseen if files["latest_discovery"] else None
            ),
            product_id=a.product_id,
            product_key=a.product_key,
            product_name=a.product_name,
            consecutive_runs=a.consecutive_runs,
            first_failed_run_id=a.first_failed_run_id,
            first_failed_at=a.first_failed_at.astimezone(ISTANBUL).isoformat(),
            remaining_healthy_listings=a.remaining_healthy_listings,
            product_unreadable=a.product_unreadable,
        )
        for a in alerts
    ]
    windows = [window_health(runs, now.date(), days) for days in (7, 14)]
    # Tekrar görünen pasif sayfa bilgi satırıdır, arıza değildir: kendisi
    # incelemeye çevirmez, açıp açmamak kullanıcının kararıdır.
    warn = bool(
        alarms
        or empty
        or len(online) < count
        or not files["latest_discovery"]
        or files["pending"]
        or files["incomplete_logs"]
        or any(
            w["completed"] < w["expected"]
            or w["issues"]
            or w["duplicate"]
            or w["network_only"]
            for w in windows
        )
    )
    return dict(
        as_of=now.isoformat(),
        review=warn,
        online_runs=online,
        requested_runs=count,
        listing_alerts=alarms,
        uncovered_products=empty,
        windows=windows,
        files=files,
    )


def markdown(report):
    files = report["files"]
    lines = [
        "# Haftalık işletim sağlığı",
        "",
        "İnceleme gerekiyor." if report["review"] else "Kontroller temiz.",
        "",
        f"Ölçüm: {report['as_of']}",
        f"Çevrimiçi turlar (yeniden eskiye, hedef {report['requested_runs']}): "
        + ", ".join(map(str, report["online_runs"])),
        f"Son keşif: {files['latest_discovery'] or 'bulunamadı'}",
        "Son keşifte tekrar görünen pasif sayfalar (otomatik açılmadı): "
        + (", ".join(files["reappeared_passive_listings"]) or "yok"),
        "",
        "## Sürekli hata veren sayfalar",
        "",
    ]
    for a in report["listing_alerts"]:
        seen = {True: "evet", False: "hayır", None: "bilinmiyor"}[
            a["retained_unobserved"]
        ]
        remaining = a["remaining_healthy_listings"]
        if a["product_unreadable"]:
            remaining = f"{remaining} (ürün okunamıyor)"
        lines.append(
            f"- {a['listing_id']} · {a['product_key']} ({a['product_name']}) — "
            f"{a['consecutive_runs']} turdur üst üste hata; ilk hata turu "
            f"{a['first_failed_run_id']} ({a['first_failed_at']}). "
            f"Son {len(a['errors'])} tur: {', '.join(a['errors'])}. "
            f"Kalan sağlam etkin sayfa: {remaining}. "
            f"Keşifte görülmeyenler listesinde: {seen}."
        )
    if not report["listing_alerts"]:
        lines.append("Alarm eşiğine ulaşan sayfa yok.")
    lines += [
        "",
        "Etkin sayfasız ürünler: " + (", ".join(report["uncovered_products"]) or "yok"),
    ]
    for w in report["windows"]:
        lines += [
            "",
            f"## Son {w['days']} kapanmış gün",
            "",
            f"Tamamlanan tur: {w['completed_runs']}. "
            f"Tamamlanan zaman dilimi: {w['completed']}/{w['expected']}.",
            "Eksik: " + (", ".join(w["missing"]) or "yok"),
            "Birden çok tur: " + (", ".join(w["duplicate"]) or "yok"),
            "Yalnız ağ hatası alan turlar: "
            + (", ".join(map(str, w["network_only"])) or "yok"),
        ]
        for item in w["issues"]:
            lines.append(
                f"- Tur {item['run_id']} · {item['status']} · "
                f"{item['delay_minutes']} dakika gecikme"
            )
    lines += [
        "",
        "Kapanışı eksik loglar: " + (", ".join(files["incomplete_logs"]) or "yok"),
        "Yarım keşif dosyaları: " + (", ".join(files["pending"]) or "yok"),
        f"Dosya boyutları: loglar {files['bytes']['logs']} bayt, "
        f"keşif {files['bytes']['discovery']} bayt.",
    ]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runs", type=int, default=3, help="Ardışık çevrimiçi tur sayısı"
    )
    parser.add_argument(
        "--output-dir", type=Path, required=True, help="Yeni rapor klasörü"
    )
    args = parser.parse_args(argv)
    if args.runs < 1:
        parser.error("--runs pozitif olmalı")
    utf8_output()
    try:
        report = build(Settings(), datetime.now(ISTANBUL), args.runs)
        summary = markdown(report)
        write_report(
            args.output_dir,
            {
                "report.md": summary,
                "report.json": json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            },
        )
    except psycopg.Error:
        print("Okuma hesabıyla veritabanı sorgusu tamamlanamadı.", file=sys.stderr)
        return 1
    except (CheckError, OSError, ValueError) as exc:
        print(f"İşletim raporu hazırlanamadı: {exc}", file=sys.stderr)
        return 1
    print(summary)
    return 2 if report["review"] else 0


if __name__ == "__main__":
    sys.exit(main())
