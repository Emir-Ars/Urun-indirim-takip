"""Worker'ın ana döngüsü: sıradaki işi alır, çalıştırır, sonucunu yazar."""

from collections.abc import Callable
from contextlib import suppress
from datetime import datetime, timedelta
import os
import socket
import time
import traceback

import psycopg

from app.settings import Settings
from app.worker import alerts, queue, schedule
from app.worker.jobs import CancelRequested, JobFailed, JobRun, Postponed

POLL_SECONDS = 3
RECOVER_SECONDS = 30
RETRY_DELAY = timedelta(minutes=2)
ALERT_RETRY_SECONDS = 300
# Döngüde bu kadar boşluk, bilgisayarın uykudan uyandığını gösterir.
SLEEP_GAP = timedelta(seconds=90)


class Worker:
    def __init__(
        self,
        conn: psycopg.Connection,
        settings: Settings,
        *,
        clock: Callable[[], datetime] = datetime.now,
        out: Callable[[str], None] = print,
    ):
        self.conn = conn
        self.settings = settings
        self.clock = clock
        self.out = out
        self.worker_id = f"{socket.gethostname()}:{os.getpid()}"
        self.awake_since = self.last_seen = clock()
        self.portfolio_seen: tuple | None = None
        self.alerts_retry_at = 0.0

    def watch(self) -> None:
        now = self.clock()
        if now - self.last_seen > SLEEP_GAP:
            self.awake_since = now
        self.last_seen = now

    def blocked_until(self) -> datetime | None:
        """Zamanlanmış iş yakınsa ya da kaçan tur bekleniyorsa bitiş anı."""
        now = self.clock()
        quiet = schedule.quiet_until(now)
        if quiet is not None:
            return quiet
        # Kaçan turu Görev Zamanlayıcı açılıştan sonra yapar; worker kilidi önce
        # alırsa o tur kaybolur.
        tour = schedule.last_tour(now)
        limit = max(tour, self.awake_since) + schedule.MISSED_TOUR_WAIT
        if now < limit and not queue.scheduled_tour_since(self.conn, tour.astimezone()):
            return limit
        return None

    def run(self) -> None:
        """Durdurulana kadar kuyruğu izler."""
        next_recovery = 0.0
        announced = None
        while True:
            self.watch()
            if time.monotonic() >= next_recovery:
                next_recovery = time.monotonic() + RECOVER_SECONDS
                self.recover()
            self.check_portfolio()
            blocked = self.blocked_until()
            if blocked is not None:
                waiting = queue.mark_waiting(self.conn)
                if waiting and announced != blocked:
                    self.say(
                        f"{waiting} iş bekliyor: zamanlanmış tur/keşif yakın, "
                        f"en geç {blocked:%H:%M} sonrası başlanır."
                    )
                    announced = blocked
            elif self.run_next() is not None:
                continue
            time.sleep(POLL_SECONDS)

    def recover(self) -> None:
        for job_id, status in queue.recover_stale(self.conn):
            self.say(f"Yarım kalmış iş {job_id}: {status}")

    def check_portfolio(self) -> None:
        """Portföy uyarılarını eşitler; hatası telefon ekleme işlerini durdurmaz."""
        if time.monotonic() < self.alerts_retry_at:
            return
        try:
            self.portfolio_seen = alerts.refresh(
                self.conn, self.portfolio_seen, self.clock().astimezone(), self.say
            )
        except Exception:
            if self.conn.closed:
                raise  # Bağlantı koptu; ana döngü yeniden bağlanır.
            traceback.print_exc()
            self.alerts_retry_at = time.monotonic() + ALERT_RETRY_SECONDS
            self.say("Uyarı denetimi tamamlanamadı; 5 dk sonra yeniden denenecek.")

    def run_next(self) -> str | None:
        """Sıradaki işi çalıştırır ve yeni durumunu döndürür; iş yoksa None."""
        job = queue.claim(self.conn, self.worker_id)
        if job is None:
            return None
        self.say(
            f"İş {job.id} başladı ({job.job_type}, deneme "
            f"{job.attempt}/{job.max_attempts})"
        )
        status, note = self.process(job)
        self.say(f"İş {job.id}: {status}{note}")
        return status

    def process(self, job: queue.Job) -> tuple[str, str]:
        """İşi çalıştırıp sonucunu yazar; (yeni durum, ekrana not) döndürür."""
        run = JobRun(
            self.conn,
            self.worker_id,
            job,
            self.settings,
            clock=self.clock,
            watch=self.watch,
        )
        try:
            return self._settle(run, job)
        except queue.LeaseLost:
            return "lost", " · kira doldu, sonuç yazılmadı"

    def _settle(self, run: JobRun, job: queue.Job) -> tuple[str, str]:
        key = (self.conn, job.id, self.worker_id)
        try:
            result = _run_safely(run)
        except CancelRequested:
            queue.finish(*key, "cancelled")
            return "cancelled", ""
        except Postponed as exc:
            status = queue.requeue(*key, stage=exc.stage, delay=exc.delay, refund=True)
            return status, f" · {exc.stage}"
        except JobFailed as exc:
            note = f" · {exc.code}: {exc}"
            if exc.retry and job.attempt < job.max_attempts:
                delay = RETRY_DELAY * 2 ** (job.attempt - 1)
                status = queue.requeue(
                    *key, stage=queue.RETRYING, delay=delay, problem=exc.problem
                )
                return status, note
            queue.finish(*key, "failed", problem=exc.problem)
            return "failed", note
        except KeyboardInterrupt:
            # Worker kapatılıyor: iş sonraki açılışta kaldığı yerden sürer.
            # Yazılamazsa kira dolunca döner; kapatma isteği yutulmaz.
            with suppress(psycopg.Error, queue.LeaseLost):
                queue.requeue(
                    *key, stage=queue.INTERRUPTED, delay=timedelta(0), refund=True
                )
            raise
        queue.finish(*key, "succeeded", result=result)
        return "succeeded", f" · {result}"

    def say(self, text: str) -> None:
        self.out(f"{self.clock():%H:%M:%S}  {text}")


def _run_safely(run: JobRun) -> dict:
    """Program hatası worker'ı düşürmesin; bağlantı kopması ise yukarı çıkar."""
    try:
        return run.run()
    except (CancelRequested, Postponed, JobFailed, queue.LeaseLost):
        raise
    except (psycopg.OperationalError, psycopg.InterfaceError):
        raise  # İş, kirası dolunca kuyruğa döner.
    except Exception as exc:
        traceback.print_exc()
        raise JobFailed(
            "unexpected", "İş beklenmeyen bir hatayla durdu.", retry=True
        ) from exc
