"""Komut satırı: python -m app.worker [--once]

Kuyruktaki telefon ekleme işlerini sırayla çalıştırır; bu sırada Trendyol ve
Hepsiburada'ya gidilir. Ctrl+C ile durdurulur; yarım iş kuyruğa döner.

--once en çok bir iş çalıştırıp çıkar. Çıkış kodları: 0 iş başarılı ya da kuyruk
boş; 2 iş başarısız, ertelendi veya iptal edildi; 1 worker başlatılamadı ya da
veritabanı hatası; 3 başka bir worker çalışıyor veya zamanlanmış tur/keşif
bekleniyor; 130 Ctrl+C.
"""

import argparse
import signal
import sys
import time

import psycopg
from psycopg.conninfo import conninfo_to_dict

from app.api.database import UnavailableError, validate_seller_readiness
from app.console import utf8_output
from app.database.connection import SELLER_DATABASE_URL_ENV, connect, database_url
from app.settings import Settings
from app.worker import queue
from app.worker.service import Worker

RECONNECT_SECONDS = 30


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Telefon ekleme işlerini çalıştır")
    parser.add_argument(
        "--once", action="store_true", help="En çok bir iş çalıştırıp çık"
    )
    args = parser.parse_args(argv)
    utf8_output()
    try:
        url = _seller_url()
        # Kapatma sinyali de Ctrl+C gibi işi kuyruğa döndürsün.
        signal.signal(
            getattr(signal, "SIGBREAK", signal.SIGTERM), signal.default_int_handler
        )
        return _serve(url, args.once)
    except KeyboardInterrupt:
        print("Worker durduruldu.", file=sys.stderr)
        return 130
    except (RuntimeError, psycopg.Error) as exc:
        print(f"Worker başlatılamadı: {exc}", file=sys.stderr)
        return 1


def _seller_url() -> str:
    """Kuyruk ile fiyat komutunun aynı veritabanını kullandığını doğrular."""
    url = database_url(SELLER_DATABASE_URL_ENV)
    seller, writer = (conninfo_to_dict(item) for item in (url, database_url()))
    if _server(seller) != _server(writer):
        raise RuntimeError(
            "SELLER_DATABASE_URL ve DATABASE_URL farklı veritabanlarını gösteriyor"
        )
    return url


def _server(info: dict) -> tuple[str, str, str]:
    host = str(info.get("host") or "localhost")
    local = {"127.0.0.1": "localhost", "::1": "localhost"}
    return local.get(host, host), str(info.get("port") or 5432), str(info.get("dbname"))


def _serve(url: str, once: bool) -> int:
    started = False
    while True:
        try:
            with connect(url) as conn:
                try:
                    validate_seller_readiness(conn)
                except UnavailableError as exc:
                    raise RuntimeError(exc.message) from exc
                if queue.try_lock_worker(conn):
                    worker = Worker(conn, Settings())
                    if once:
                        return _once(worker)
                    print("Worker hazır; kuyruk izleniyor (durdurmak için Ctrl+C).")
                    started = True
                    worker.run()
                elif not started:
                    print("Başka bir worker zaten çalışıyor.", file=sys.stderr)
                    return 3
        except (psycopg.OperationalError, psycopg.InterfaceError) as exc:
            if once or not started:
                raise
            print(f"Veritabanı bağlantısı koptu: {exc}", file=sys.stderr)
        time.sleep(RECONNECT_SECONDS)


def _once(worker: Worker) -> int:
    worker.recover()
    blocked = worker.blocked_until()
    if blocked is not None:
        print(
            "Zamanlanmış tur/keşif yakın ya da kaçan tur bekleniyor; en geç "
            f"{blocked:%H:%M} sonrası yeniden deneyin.",
            file=sys.stderr,
        )
        return 3
    status = worker.run_next()
    if status is None:
        print("Kuyrukta bekleyen iş yok.")
    return 0 if status in (None, "succeeded") else 2


if __name__ == "__main__":
    sys.exit(main())
