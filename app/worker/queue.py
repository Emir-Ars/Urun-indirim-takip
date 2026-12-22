"""scrape_jobs üzerinde worker'ın işlemleri: sahiplenme, kira, bitirme, kurtarma.

Her işlem tek ve kısa bir komuttur; tarama sürerken açık işlem tutulmaz. Çalışan
iş kısa süreli bir kirayla sahiplenilir ve kira düzenli uzatılır. Worker ölürse
kira dolar ve iş kuyruğa döner.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

import psycopg
from psycopg.rows import class_row
from psycopg.types.json import Jsonb

# Aynı veritabanında tek worker çalışır; migrate.py, runs.py ve tests/conftest.py
# kilit numaralarından farklı olmalı.
_WORKER_LOCK_ID = 2026_0931
LEASE = timedelta(seconds=60)
RECOVERY_DELAY = timedelta(seconds=30)

# Kuyrukta bekleyen işin nedeni; API'nin `stage` alanında görünür.
WAITING_SCHEDULE = "waiting_schedule"
WAITING_LOCK = "waiting_lock"
RETRYING = "retrying"
INTERRUPTED = "interrupted"


class LeaseLost(Exception):
    """İş artık bu worker'da değil; sonucu yazılmamalı."""


@dataclass(frozen=True)
class Job:
    id: UUID
    job_type: str
    payload: dict
    attempt: int
    max_attempts: int


def try_lock_worker(conn: psycopg.Connection) -> bool:
    return conn.execute(
        "SELECT pg_try_advisory_lock(%s)", (_WORKER_LOCK_ID,)
    ).fetchone()[0]


def claim(conn: psycopg.Connection, worker_id: str) -> Job | None:
    """Sıradaki işi sahiplenir; sıra öncelik, sonra bekleme süresidir."""
    with conn.cursor(row_factory=class_row(Job)) as cursor:
        return cursor.execute(
            "UPDATE scrape_jobs SET status = 'running', attempt = attempt + 1,"
            " worker_id = %s, stage = 'starting', progress_pct = 0,"
            " started_at = coalesce(started_at, greatest(now(), created_at)),"
            " heartbeat_at = now(), lease_expires_at = now() + %s"
            " WHERE id = (SELECT id FROM scrape_jobs"
            "   WHERE status = 'queued' AND run_after <= now()"
            "   ORDER BY priority DESC, run_after, created_at"
            "   FOR UPDATE SKIP LOCKED LIMIT 1)"
            " RETURNING id, job_type, payload, attempt, max_attempts",
            (worker_id, LEASE),
        ).fetchone()


def heartbeat(
    conn: psycopg.Connection, job_id: UUID, worker_id: str, stage: str, progress: int
) -> bool:
    """Kirayı uzatır, ilerlemeyi yazar; iptal istendiyse True döndürür."""
    row = conn.execute(
        "UPDATE scrape_jobs SET heartbeat_at = now(), lease_expires_at = now() + %s,"
        " stage = %s, progress_pct = greatest(progress_pct, %s)"
        " WHERE id = %s AND worker_id = %s AND status = 'running'"
        " RETURNING cancel_requested_at IS NOT NULL",
        (LEASE, stage, progress, job_id, worker_id),
    ).fetchone()
    if row is None:
        raise LeaseLost(job_id)
    return row[0]


def finish(
    conn: psycopg.Connection,
    job_id: UUID,
    worker_id: str,
    status: str,
    *,
    result: dict | None = None,
    problem: dict | None = None,
) -> None:
    """İşi kapatır; başarılı işte önceki denemelerin hatası silinir."""
    row = conn.execute(
        "UPDATE scrape_jobs SET status = %(status)s, stage = %(status)s,"
        " progress_pct = CASE WHEN %(status)s = 'succeeded' THEN 100"
        "   ELSE progress_pct END,"
        " result = %(result)s, problem_detail = %(problem)s,"
        " completed_at = greatest(now(), created_at), lease_expires_at = NULL"
        " WHERE id = %(id)s AND worker_id = %(worker)s AND status = 'running'"
        " RETURNING id",
        {
            "status": status,
            "result": Jsonb(result) if result is not None else None,
            "problem": Jsonb(problem) if problem is not None else None,
            "id": job_id,
            "worker": worker_id,
        },
    ).fetchone()
    if row is None:
        raise LeaseLost(job_id)


def requeue(
    conn: psycopg.Connection,
    job_id: UUID,
    worker_id: str,
    *,
    stage: str,
    delay: timedelta,
    problem: dict | None = None,
    refund: bool = False,
) -> str:
    """İşi kuyruğa geri koyar ve yeni durumunu döndürür.

    `refund`: iş kendi hatası olmadan ertelendiyse deneme hakkı geri verilir.
    Bu arada iptal istendiyse iş kuyruğa dönmez, iptal edilir.
    """
    row = conn.execute(
        "UPDATE scrape_jobs SET"
        " status = CASE WHEN cancel_requested_at IS NULL"
        "   THEN 'queued' ELSE 'cancelled' END,"
        " stage = CASE WHEN cancel_requested_at IS NULL"
        "   THEN %(stage)s ELSE 'cancelled' END,"
        " completed_at = CASE WHEN cancel_requested_at IS NOT NULL"
        "   THEN greatest(now(), created_at) END,"
        " attempt = attempt - %(refund)s, progress_pct = 0,"
        " run_after = now() + %(delay)s,"
        " problem_detail = coalesce(%(problem)s, problem_detail),"
        " worker_id = NULL, heartbeat_at = NULL, lease_expires_at = NULL"
        " WHERE id = %(id)s AND worker_id = %(worker)s AND status = 'running'"
        " RETURNING status",
        {
            "stage": stage,
            "refund": int(refund),
            "delay": max(delay, timedelta(0)),
            "problem": Jsonb(problem) if problem is not None else None,
            "id": job_id,
            "worker": worker_id,
        },
    ).fetchone()
    if row is None:
        raise LeaseLost(job_id)
    return row[0]


def recover_stale(conn: psycopg.Connection) -> list[tuple[UUID, str]]:
    """Kirası dolmuş işleri (worker öldü) kuyruğa döndürür ya da kapatır."""
    problem = {
        "code": "worker_lost",
        "message": "İşi çalıştıran süreç beklenmedik biçimde kapandı.",
    }
    return conn.execute(
        "UPDATE scrape_jobs AS j SET status = n.status, stage = CASE n.status"
        "   WHEN 'queued' THEN %(retrying)s ELSE n.status END,"
        " completed_at = CASE WHEN n.status <> 'queued'"
        "   THEN greatest(now(), j.created_at) END,"
        " problem_detail = CASE WHEN n.status = 'cancelled'"
        "   THEN j.problem_detail ELSE %(problem)s END,"
        " run_after = now() + %(delay)s,"
        " worker_id = NULL, heartbeat_at = NULL, lease_expires_at = NULL"
        " FROM (SELECT id, CASE WHEN cancel_requested_at IS NOT NULL THEN 'cancelled'"
        "     WHEN attempt < max_attempts THEN 'queued' ELSE 'failed' END AS status"
        "   FROM scrape_jobs"
        "   WHERE status = 'running' AND lease_expires_at < now()"
        "   FOR UPDATE SKIP LOCKED) AS n"
        " WHERE j.id = n.id RETURNING j.id, j.status",
        {
            "retrying": RETRYING,
            "problem": Jsonb(problem),
            "delay": RECOVERY_DELAY,
        },
    ).fetchall()


def mark_waiting(conn: psycopg.Connection) -> int:
    """Kuyruktaki işlere zamanlanmış işin beklendiğini yazar; kaç iş bekliyor?"""
    conn.execute(
        "UPDATE scrape_jobs SET stage = %(stage)s"
        " WHERE status = 'queued' AND stage <> %(stage)s",
        {"stage": WAITING_SCHEDULE},
    )
    return conn.execute(
        "SELECT count(*) FROM scrape_jobs WHERE status = 'queued'"
    ).fetchone()[0]


def scheduled_tour_since(conn: psycopg.Connection, start: datetime) -> bool:
    return conn.execute(
        "SELECT EXISTS (SELECT 1 FROM collection_runs"
        " WHERE \"trigger\" = 'scheduled' AND started_at >= %s)",
        (start,),
    ).fetchone()[0]


def last_run_id(conn: psycopg.Connection) -> int:
    return conn.execute(
        "SELECT coalesce(max(run_id), 0) FROM collection_runs"
    ).fetchone()[0]


def run_outcomes(
    conn: psycopg.Connection, product_key: str, after_run_id: int
) -> tuple[int, dict[str, int]] | None:
    """Verilen turdan sonra bu ürün için yapılan elle turun sonuç sayıları."""
    rows = conn.execute(
        "SELECT r.run_id, coalesce(c.outcome, 'unchecked'), count(*)"
        " FROM listing_checks AS c JOIN collection_runs AS r USING (run_id)"
        " JOIN products AS p ON p.product_id = c.product_id"
        " WHERE p.product_key = %s AND r.run_id > %s AND r.\"trigger\" = 'manual'"
        " GROUP BY 1, 2 ORDER BY r.run_id DESC",
        (product_key, after_run_id),
    ).fetchall()
    if not rows:
        return None
    run_id = rows[0][0]
    return run_id, {outcome: n for run, outcome, n in rows if run == run_id}
