"""Toplama turlarının veritabanı işlemleri: aç, sayfa sonucunu yaz, kapat.

Ayrıca sürekli hata veren etkin sayfaları salt okunur olarak bulur.
"""

from collections.abc import Mapping
from dataclasses import dataclass, fields
from datetime import datetime

import psycopg
from psycopg import sql

# Veritabanı düzeyindeki tur kilidi. Dosya kilidi (app/scrape_lock.py) aynı
# bilgisayardaki süreçleri ayırır; bu kilit aynı veritabanını kullanan her
# süreci (ör. ileride Docker) ayırır. Bağlantı kapanınca kendiliğinden düşer.
# Advisory kilit numaraları veritabanı başına tek ad alanıdır: migrate.py'deki
# _LOCK_ID (2026_0928) ve testlerin kilidi (tests/conftest.py, 2026_0930) ile
# aynı olmamalı. Oturum kilidi yeniden girilebilir (reentrant): aynı bağlantı
# kilidi ikinci kez isterse yine alır; başka bir sürecin kilidi tuttuğunu
# sınamak için ayrı bağlantı gerekir.
_RUN_LOCK_ID = 2026_0929


@dataclass(frozen=True)
class CheckResult:
    """Bir sayfanın bu turdaki sonucu; alanlar listing_checks sütunlarıdır."""

    outcome: str  # offer | sold_out | error
    checked_at: datetime
    current_price: int | None = None
    original_price: int | None = None
    seller_name: str | None = None
    seller_rating: float | None = None
    seller_rating_scale: float | None = None
    stock_status: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    offer_url: str | None = None


_RESULT_COLUMNS = [f.name for f in fields(CheckResult)]


@dataclass(frozen=True)
class RunSummary:
    outcomes: dict[str, int]  # offer / sold_out / error / unchecked
    error_codes: dict[str, int]


def try_lock_runs(conn: psycopg.Connection) -> bool:
    """Veritabanı tur kilidini almayı dener; başka bir bağlantı tutuyorsa False."""
    row = conn.execute("SELECT pg_try_advisory_lock(%s)", (_RUN_LOCK_ID,)).fetchone()
    return row[0]


def unlock_runs(conn: psycopg.Connection) -> None:
    conn.execute("SELECT pg_advisory_unlock(%s)", (_RUN_LOCK_ID,))


def close_stale_runs(conn: psycopg.Connection) -> list[int]:
    """'running' görünen turları 'interrupted' yapar.

    Yalnızca veritabanı tur kilidini tutan tur çağırır: kilit bizdeyse başka
    tur çalışmıyor, 'running' kalan her tur yarıda kalmıştır (ör. bilgisayar
    kapandı).
    """
    # greatest(now(), started_at): sistem saati geri alınmışsa now() turun
    # başlangıcından küçük olabilir; CHECK (finished_at >= started_at) bozulmasın
    # diye büyük olan yazılır (finish_run da aynı ifadeyi kullanır).
    rows = conn.execute(
        "UPDATE collection_runs"
        " SET status = 'interrupted', finished_at = greatest(now(), started_at),"
        " note = concat_ws('; ', note, 'Yarıda kaldı; sonraki tur başlarken kapatıldı')"
        " WHERE status = 'running' RETURNING run_id"
    ).fetchall()
    return [row[0] for row in rows]


def start_run(
    conn: psycopg.Connection,
    *,
    trigger: str,
    catalog_sha256: str,
    listings: list[tuple[str, int]],
    note: str | None = None,
) -> int:
    """Tur satırını ve planlanan sayfaları (sonuçsuz) tek transaction'da yazar."""
    with conn.transaction():
        run_id = conn.execute(
            "INSERT INTO collection_runs"
            " (trigger, status, catalog_sha256, planned_count, note)"
            " VALUES (%s, 'running', %s, %s, %s) RETURNING run_id",
            (trigger, catalog_sha256, len(listings), note),
        ).fetchone()[0]
        with conn.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO listing_checks (run_id, listing_id, product_id)"
                " VALUES (%s, %s, %s)",
                [(run_id, *listing) for listing in listings],
            )
    return run_id


def _write_result(
    conn: psycopg.Connection,
    run_id: int,
    listing_id: str,
    result: CheckResult,
    row_state: str,
) -> int:
    """Sayfa satırının sonuç sütunlarını yazar; etkilenen satır sayısını döndürür.

    `row_state`, satırın yazılabileceği durumu söyleyen sabit bir SQL koşuludur.
    Satır her durumda yalnız süren turdaki bir satırdır. Sonuç sütunlarının
    hepsi (boş olanlar dahil) yazılır: eski sonucun alanı yenisine karışmaz.
    """
    query = sql.SQL(
        "UPDATE listing_checks SET {} WHERE run_id = %s AND listing_id = %s AND "
        + row_state
        + " AND EXISTS (SELECT 1 FROM collection_runs r"
        " WHERE r.run_id = listing_checks.run_id AND r.status = 'running')"
    ).format(
        sql.SQL(", ").join(
            sql.SQL("{} = %s").format(sql.Identifier(column))
            for column in _RESULT_COLUMNS
        )
    )
    cursor = conn.execute(
        query,
        [getattr(result, column) for column in _RESULT_COLUMNS] + [run_id, listing_id],
    )
    return cursor.rowcount


def record_result(
    conn: psycopg.Connection, run_id: int, listing_id: str, result: CheckResult
) -> None:
    """Sayfanın sonucunu yazar; bağlantı autocommit olduğu için hemen kalıcıdır.

    Yalnızca süren turun planlanmış ve henüz sonuçsuz satırına yazılır: aynı
    sayfaya bir turda ikinci kez, kapanmış bir tura hiç sonuç yazılamaz.
    """
    if _write_result(conn, run_id, listing_id, result, "outcome IS NULL") != 1:
        raise RuntimeError(
            f"{listing_id} tur {run_id} için yazılamadı: sayfa planlı değil, "
            "sonucu zaten yazılmış veya tur kapanmış"
        )


def rewrite_network_result(
    conn: psycopg.Connection, run_id: int, listing_id: str, result: CheckResult
) -> None:
    """Süren turdaki `network` hatası satırını ikinci okumanın sonucuyla değiştirir.

    Tur sonu ikinci geçişin (collection/service.py) kullandığı tek istisnadır:
    yazılmış sonuç başka hiçbir durumda değişmez. Satır `network` hatası olmaktan
    çıkınca (ya da başka kodlu bir hataya dönünce) artık bu işleve uymaz; yani bir
    sayfa bir turda en çok bir kez yeniden yazılır. Veritabanı tetikleyicisi (002)
    aynı kuralı ayrıca zorlar.
    """
    state = "outcome = 'error' AND error_code = 'network'"
    if _write_result(conn, run_id, listing_id, result, state) != 1:
        raise RuntimeError(
            f"{listing_id} tur {run_id} için yeniden yazılamadı: satır network "
            "hatası değil veya tur kapanmış"
        )


def finish_run(
    conn: psycopg.Connection, run_id: int, status: str, note: str | None = None
) -> None:
    """Süren turu kapatır; tur zaten kapanmışsa hata verir (sessiz geçmez)."""
    # concat_ws bütün parçalar NULL olunca '' döndürür; not yoksa NULL kalsın.
    # greatest(now(), started_at): nedeni close_stale_runs'ta.
    cursor = conn.execute(
        "UPDATE collection_runs"
        " SET status = %s, finished_at = greatest(now(), started_at),"
        " note = nullif(concat_ws('; ', note, %s::text), '')"
        " WHERE run_id = %s AND status = 'running'",
        (status, note, run_id),
    )
    if cursor.rowcount != 1:
        raise RuntimeError(f"Tur {run_id} kapatılamadı: artık 'running' değil")


def run_summary(conn: psycopg.Connection, run_id: int) -> RunSummary:
    outcomes, error_codes = {}, {}
    rows = conn.execute(
        "SELECT coalesce(outcome, 'unchecked'), error_code, count(*)"
        " FROM listing_checks WHERE run_id = %s GROUP BY 1, 2 ORDER BY 1, 2",
        (run_id,),
    ).fetchall()
    for outcome, error_code, count in rows:
        outcomes[outcome] = outcomes.get(outcome, 0) + count
        if error_code:
            error_codes[error_code] = count
    return RunSummary(outcomes, error_codes)


# Kalıcı sayılan hata: sayfa kaldırılmış (HTTP 404), başka bir ürüne dönmüş,
# biçimi değişmiş, alan adı izin dışı ya da site bizi engelliyor. Geçici ağ ve
# 5xx hataları bir sonraki turda kendiliğinden düzelebildiği için sayılmaz.
_PERSISTENT_FAILURE = """outcome = 'error' AND (
    error_code IN ('identity', 'parse', 'invalid_host', 'blocked')
    OR (error_code = 'http_error' AND error_message ~ 'HTTP 404([^0-9]|$)'))"""


@dataclass(frozen=True)
class ListingProduct:
    """Etkin bir sayfanın ait olduğu ürün; uyarıda ürünü adıyla göstermek için."""

    product_id: int
    product_key: str
    product_name: str


@dataclass(frozen=True)
class PersistentListingAlert:
    """Son çevrimiçi turların hepsinde kalıcı hata veren etkin sayfa."""

    listing_id: str
    product_id: int
    product_key: str
    product_name: str
    consecutive_runs: int
    first_failed_run_id: int
    first_failed_at: datetime
    errors: tuple[str, ...]  # son `threshold` çevrimiçi tur, yeniden eskiye
    remaining_healthy_listings: int
    product_unreadable: bool


def online_scheduled_runs(
    conn: psycopg.Connection,
    *,
    now: datetime | None = None,
    limit: int | None = None,
) -> list[tuple[int, datetime]]:
    """Çevrimiçi tamamlanmış zamanlanmış turlar, yeniden eskiye (run_id, başlangıç).

    Yalnız `network` hatası alan tur bağlantısız geçmiştir; sayfalar hakkında
    bilgi taşımadığı için ne alarmı doğurur ne de ardışık seriyi böler.
    """
    return conn.execute(
        """SELECT r.run_id, r.started_at FROM public.collection_runs r
           WHERE r.trigger = 'scheduled' AND r.status = 'completed'
             AND (%(now)s::timestamptz IS NULL OR r.finished_at <= %(now)s)
             AND EXISTS (
                SELECT 1 FROM public.listing_checks c WHERE c.run_id = r.run_id
                AND (c.outcome IN ('offer', 'sold_out') OR c.error_code IN
                     ('http_error', 'identity', 'parse', 'blocked')))
           ORDER BY r.started_at DESC, r.run_id DESC LIMIT %(limit)s""",
        {"now": now, "limit": limit},
    ).fetchall()


def _persistent_failures(conn, listing_ids, run_ids) -> dict[str, dict[int, str]]:
    rows = conn.execute(
        "SELECT listing_id, run_id, error_code FROM public.listing_checks"
        " WHERE listing_id = ANY(%s) AND run_id = ANY(%s) AND " + _PERSISTENT_FAILURE,
        (list(listing_ids), list(run_ids)),
    ).fetchall()
    failures: dict[str, dict[int, str]] = {}
    for listing_id, run_id, code in rows:
        failures.setdefault(listing_id, {})[run_id] = code
    return failures


def find_persistent_listing_alerts(
    conn: psycopg.Connection,
    active: Mapping[str, ListingProduct],
    *,
    threshold: int = 3,
    now: datetime | None = None,
) -> tuple[PersistentListingAlert, ...]:
    """Son `threshold` çevrimiçi turun hepsinde kalıcı hata veren etkin sayfalar.

    Yalnız okur; çağıran taraf salt okunur bir işlem içinde çağırır. `active`
    katalogdaki etkin sayfalardır (listing_id → ürün): pasif sayfa uyarı vermez.
    Ardışık sayı eşikle kesilmez, seri gerçekte nerede başladıysa oraya kadar
    sayılır; böylece sorunun ne zamandır sürdüğü görülür.
    """
    if threshold < 1:
        raise ValueError("threshold pozitif olmalı")
    online = online_scheduled_runs(conn, now=now)
    if len(online) < threshold or not active:
        return ()
    recent = [run_id for run_id, _ in online[:threshold]]
    failures = _persistent_failures(conn, active, recent)
    candidates = sorted(
        listing for listing, by_run in failures.items() if set(by_run) == set(recent)
    )
    if not candidates:
        return ()
    history = _persistent_failures(conn, candidates, [r for r, _ in online])
    products = {active[listing].product_id for listing in candidates}
    siblings = [k for k, v in active.items() if v.product_id in products]
    healthy_rows = conn.execute(
        "SELECT listing_id FROM public.listing_checks WHERE run_id = %s"
        " AND listing_id = ANY(%s) AND outcome IN ('offer', 'sold_out')",
        (online[0][0], siblings),
    ).fetchall()
    healthy: dict[int, int] = {}
    for (listing_id,) in healthy_rows:
        product_id = active[listing_id].product_id
        healthy[product_id] = healthy.get(product_id, 0) + 1
    alerts = []
    for listing in candidates:
        by_run = history[listing]
        streak = 0
        for run_id, _ in online:
            if run_id not in by_run:
                break
            streak += 1
        first_run, first_at = online[streak - 1]
        product = active[listing]
        remaining = healthy.get(product.product_id, 0)
        alerts.append(
            PersistentListingAlert(
                listing_id=listing,
                product_id=product.product_id,
                product_key=product.product_key,
                product_name=product.product_name,
                consecutive_runs=streak,
                first_failed_run_id=first_run,
                first_failed_at=first_at,
                errors=tuple(by_run[r] for r in recent),
                remaining_healthy_listings=remaining,
                product_unreadable=remaining == 0,
            )
        )
    return tuple(alerts)
