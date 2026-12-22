"""Komut satırı: python -m app.worker [--once | --supervised]

Kuyruktaki telefon ekleme işlerini sırayla çalıştırır; bu sırada Trendyol ve
Hepsiburada'ya gidilir. Ctrl+C ile durdurulur; yarım iş kuyruğa döner.

--supervised'ı `scripts/yerel_web.ps1` kullanır: çıktı `data/logs/worker.log`
dosyasına yazılır, standart girdi kapanınca worker Ctrl+C almış gibi durur.

--once en çok bir iş çalıştırıp çıkar. Çıkış kodları: 0 iş başarılı ya da kuyruk
boş; 2 iş başarısız, ertelendi veya iptal edildi; 1 worker başlatılamadı ya da
veritabanı hatası; 3 başka bir worker çalışıyor veya zamanlanmış tur/keşif
bekleniyor; 130 Ctrl+C.
"""

import _thread
import argparse
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext, redirect_stderr, redirect_stdout
from datetime import datetime
import os
import signal
import sys
import threading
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--once", action="store_true", help="En çok bir iş çalıştırıp çık"
    )
    mode.add_argument(
        "--supervised",
        action="store_true",
        help="Günlüğe yaz ve standart girdi kapanınca dur (yerel web betiği)",
    )
    args = parser.parse_args(argv)
    utf8_output()
    with _supervised() if args.supervised else nullcontext():
        return _run(args.once)


@contextmanager
def _supervised() -> Iterator[None]:
    def stop_with_parent():
        # Betiğin penceresi Enter ile de X ile de kapansa boru kapanır. Arabellekli
        # okuma kullanılmaz: worker kendisi çıkarken süreci hatayla düşürür.
        while os.read(sys.stdin.fileno(), 1024):
            pass
        _thread.interrupt_main()

    path = Settings().log_dir / "worker.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    with (
        path.open("a", encoding="utf-8", buffering=1) as log,
        redirect_stdout(log),
        redirect_stderr(log),
    ):
        print(f"--- {datetime.now():%Y-%m-%d %H:%M:%S} worker açılıyor")
        threading.Thread(target=stop_with_parent, daemon=True).start()
        yield


def _run(once: bool) -> int:
    try:
        url = _seller_url()
        # Kapatma sinyali de Ctrl+C gibi işi kuyruğa döndürsün.
        signal.signal(
            getattr(signal, "SIGBREAK", signal.SIGTERM), signal.default_int_handler
        )
        return _serve(url, once)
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
        for _ in range(RECONNECT_SECONDS):
            time.sleep(1)  # Kısa dilimler: durdurma isteği beklemeyi keser.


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
