"""Komut satırı: python -m app.collection [--prefix ÖN_EK] [--scheduled]

Çıkış kodları: 0 tur tamamlandı ve hata yok; 2 tur tamamlandı ama bazı
sayfalarda hata var; 1 tur başlayamadı ya da tur ortasında veritabanı hatası
oldu (yazılan sonuçlar kalır, tur 'interrupted' kapatılır; bağlantı koptuysa
'running' kalır ve sonraki tur kapatır); 3 başka bir tur/keşif/canlı kontrol
sürüyor; 130 Ctrl+C ile durduruldu (tur 'interrupted').

--scheduled (Görev Zamanlayıcı) ile bütün çıktı data/logs/tur_<yerel tarih-saat>.log
dosyasına da yazılır. Görev pythonw.exe ile penceresiz çalışır; ekran olmadığı
için turun tek yazılı kaydı bu dosyadır. Tek istisna: log dosyası açılamazsa
(klasör oluşturulamadı, yazma izni yok, disk dolu) tur hiç başlamaz ve kod 1
döner; mesaj hiçbir yere yazılamaz, veritabanında tur kaydı da olmaz. Görev
Zamanlayıcı'da yalnız "son sonuç 0x1" görünür.
"""

import argparse
import signal
import sys

import psycopg
from pydantic import ValidationError

from app.collection.service import (
    PERSISTENT_ALERT_RUNS,
    CollectionError,
    RunInProgress,
    collect,
)
from app.console import run_logged, utf8_output
from app.database.catalog_sync import CatalogConflict
from app.database.connection import connect, database_url
from app.database.migrate import MigrationError
from app.scrape_lock import ScrapeBusy, scrape_lock
from app.settings import Settings

# Tek satırlık uyarıda adıyla gösterilecek en çok sayfa; tam liste
# tools/ops_health.py raporundadır.
ALERT_LIST_LIMIT = 5
OUTCOME_NAMES = {
    "offer": "fiyat",
    "sold_out": "Tükendi",
    "error": "hata",
    "unchecked": "bakılmadı",
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Fiyat toplama turu")
    parser.add_argument(
        "--prefix", default="", help="Yalnızca bu product_key ön ekiyle (ör. poco_)"
    )
    parser.add_argument(
        "--scheduled",
        action="store_true",
        help="Görev Zamanlayıcı başlattı: tur 'scheduled' kaydedilir, çıktı "
        "data/logs altına da yazılır",
    )
    args = parser.parse_args(argv)
    utf8_output()
    settings = Settings()
    if not args.scheduled:
        return run(args, settings)
    return run_logged(
        settings.log_dir, "tur", "Zamanlanmış tur", lambda log: run(args, settings)
    )


def run(args, settings: Settings) -> int:
    try:
        with scrape_lock(settings.lock_path):
            with connect(database_url()) as conn:
                report = collect(
                    conn,
                    settings.catalog_path,
                    settings.runtime(),
                    trigger="scheduled" if args.scheduled else "manual",
                    prefix=args.prefix,
                )
    except (ScrapeBusy, RunInProgress) as exc:
        print(f"Tur başlatılmadı: {exc}", file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        print(
            "Komut durduruldu. Tamamlanmış tur 'completed' kalır; "
            "yarım kalan tur 'interrupted' olarak kapatılır. "
            "Kapatılamadıysa bir sonraki tur kapatır.",
            file=sys.stderr,
        )
        return 130
    except (
        CollectionError,
        CatalogConflict,
        MigrationError,
        RuntimeError,
        OSError,
        ValidationError,
        psycopg.Error,
    ) as exc:
        print(f"Tur başarısız: {exc}", file=sys.stderr)
        return 1
    counts = " · ".join(
        f"{OUTCOME_NAMES.get(name, name)} {count}"
        for name, count in report.summary.outcomes.items()
    )
    print(f"Tur {report.run_id} tamamlandı: {report.planned} sayfa → {counts}")
    if report.summary.error_codes:
        codes = ", ".join(
            f"{code} {count}" for code, count in report.summary.error_codes.items()
        )
        print(f"Hata kodları: {codes}")
    if report.http_retries:
        print(f"HTTP tekrar deneme: {report.http_retries}")
    if report.persistent_alerts:
        print(persistent_alert_line(report.persistent_alerts))
    return 2 if report.errors else 0


def persistent_alert_line(alerts) -> str:
    """Sürekli hata veren sayfaları tek satırda özetler (log taranırken görülsün)."""
    products = {alert.product_id for alert in alerts}
    unreadable = {alert.product_id for alert in alerts if alert.product_unreadable}
    pages = []
    for alert in alerts[:ALERT_LIST_LIMIT]:
        detail = f"{alert.product_key}, {alert.consecutive_runs} tur"
        if alert.product_unreadable:
            detail += ", ürün okunamıyor"
        pages.append(f"{alert.listing_id} ({detail})")
    if len(alerts) > ALERT_LIST_LIMIT:
        pages.append(f"ve {len(alerts) - ALERT_LIST_LIMIT} sayfa daha")
    unreadable_text = f", {len(unreadable)} ürün okunamıyor" if unreadable else ""
    return (
        f"UYARI: {len(alerts)} etkin sayfa en az {PERSISTENT_ALERT_RUNS} çevrimiçi "
        f"turdur kalıcı hata veriyor; {len(products)} ürünün akşam (22:00) "
        f"başlangıç kaydı etkilenir{unreadable_text}: " + "; ".join(pages)
    )


if __name__ == "__main__":
    # Worker turu bu sinyalle durdurur. Varsayılan davranış süreci hemen öldürür ve
    # tur 'running' kalırdı; Ctrl+C gibi ele alınınca 'interrupted' kapatılır.
    signal.signal(
        getattr(signal, "SIGBREAK", signal.SIGTERM), signal.default_int_handler
    )
    sys.exit(main())
