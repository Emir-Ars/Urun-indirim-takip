"""Satıcı portföyü, uyarılar ve iş kuyruğunun veritabanı işlemleri.

Yalnız `006` tablolarına yazar; piyasa tablolarını okur. Bağlantı çağıranındır
(autocommit). Kurulumda tek satıcı vardır; bütün sorgular yine de `SELLER_ID`
ile süzülür ki ikinci satıcı eklenirse kayıtlar karışmasın.
"""

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, fields
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from uuid import UUID

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.contracts import Product
from app.seller.alerts import Alert

SELLER_ID = 1
ACTIVE_JOB_STATUSES = ("queued", "running")


class StoreError(Exception):
    """İsteğin kayıtlarla çeliştiği, kullanıcıya anlatılabilir durum."""


class ProductNotFound(StoreError):
    pass


class UnknownPlatform(StoreError):
    pass


class ListingExists(StoreError):
    pass


class ListingNotFound(StoreError):
    pass


class VersionConflict(StoreError):
    """Kayıt, istemcinin gördüğü sürümden sonra değişmiş."""


class AlertNotFound(StoreError):
    pass


class AlertClosed(StoreError):
    pass


class ProductTracked(StoreError):
    """İstenen telefon zaten katalogda."""


class ProductInactive(StoreError):
    """İstenen telefon katalogda ama kapatılmış; açma kararı kullanıcınındır."""


class JobNotFound(StoreError):
    pass


class JobFinished(StoreError):
    pass


class JobCancelling(StoreError):
    """Aynı telefonun çalışan işi iptal ediliyor; henüz yenisi açılamaz."""


class IdempotencyMismatch(StoreError):
    """Aynı anahtar farklı içerikle yeniden kullanılmış."""


class IdempotencyInFlight(StoreError):
    pass


@dataclass(frozen=True, kw_only=True)
class ListingTerms:
    """Satıcının değiştirebildiği alanlar; adlar seller_listings sütunlarıdır."""

    platform: str | None
    target_price_kurus: int
    cost_inc_vat_kurus: int | None
    commission_rate_override: float | None
    commission_includes_vat: bool
    shipping_inc_vat_kurus: int
    service_fee_inc_vat_kurus: int
    is_same_day_ship: bool
    return_risk_rate: float
    min_net_margin: float
    strategy_mode: str
    is_refurbished: bool


@dataclass(frozen=True, kw_only=True)
class SellerListing(ListingTerms):
    id: int
    product: Product
    version: int
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class SellerAlert:
    id: int
    listing_id: int | None
    product_key: str | None
    alert_type: str
    severity: str
    payload: dict
    status: str
    created_at: datetime
    resolved_at: datetime | None


@dataclass(frozen=True)
class ScrapeJob:
    id: UUID
    job_type: str
    status: str
    stage: str
    progress_pct: int
    attempt: int
    max_attempts: int
    payload: dict
    cancel_requested_at: datetime | None
    result: dict | None
    problem_detail: dict | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


@dataclass(frozen=True)
class EnqueuedJob:
    job: ScrapeJob
    created: bool  # False: aynı telefonun bekleyen/çalışan işi döndü


TERM_COLUMNS = tuple(field.name for field in fields(ListingTerms))
_RATE_COLUMNS = ("commission_rate_override", "return_risk_rate", "min_net_margin")
_PRODUCT_COLUMNS = (
    "product_id",
    "product_key",
    "brand",
    "model",
    "storage_gb",
    "active",
)
_JOB_COLUMNS = sql.SQL(", ").join(
    sql.Identifier(field.name) for field in fields(ScrapeJob)
)
_LISTING_QUERY = sql.SQL(
    "SELECT l.id, l.version, l.created_at, l.updated_at, {terms}, {product}"
    " FROM seller_listings AS l JOIN products AS p USING (product_id)"
    " WHERE l.seller_id = %(seller)s AND l.deleted_at IS NULL"
).format(
    terms=sql.SQL(", ").join(sql.Identifier("l", name) for name in TERM_COLUMNS),
    product=sql.SQL(", ").join(sql.Identifier("p", name) for name in _PRODUCT_COLUMNS),
)
_ALERT_QUERY = """
SELECT a.id, a.listing_id, p.product_key, a.alert_type, a.severity, a.payload,
       a.status, a.created_at, a.resolved_at
FROM seller_alerts AS a
LEFT JOIN seller_listings AS l ON l.id = a.listing_id
LEFT JOIN products AS p ON p.product_id = l.product_id
WHERE a.seller_id = %(seller)s
"""


def _rows(conn: psycopg.Connection, query, params) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(query, params).fetchall()


# --- Portföy -------------------------------------------------------------------


def _listing(row: dict) -> SellerListing:
    product = Product(**{name: row.pop(name) for name in _PRODUCT_COLUMNS})
    for name in _RATE_COLUMNS:
        if row[name] is not None:
            row[name] = float(row[name])
    return SellerListing(product=product, **row)


def _term_params(values: Mapping) -> dict:
    # numeric(5,4) sütununa ikili kayan nokta artığı gitmesin.
    return {
        name: (
            Decimal(str(value))
            if name in _RATE_COLUMNS and value is not None
            else value
        )
        for name, value in values.items()
    }


def _require_platform(conn: psycopg.Connection, platform: str | None) -> None:
    if platform is None:
        return
    if not conn.execute(
        "SELECT 1 FROM platforms WHERE key = %s", (platform,)
    ).fetchone():
        raise UnknownPlatform(platform)


def list_listings(conn: psycopg.Connection) -> tuple[SellerListing, ...]:
    """Silinmemiş portföy kayıtları, son değişen önce."""
    rows = _rows(
        conn,
        _LISTING_QUERY + sql.SQL(" ORDER BY l.updated_at DESC, l.id DESC"),
        {"seller": SELLER_ID},
    )
    return tuple(_listing(row) for row in rows)


def read_listing(conn: psycopg.Connection, listing_id: int) -> SellerListing:
    rows = _rows(
        conn,
        _LISTING_QUERY + sql.SQL(" AND l.id = %(id)s"),
        {"seller": SELLER_ID, "id": listing_id},
    )
    if not rows:
        raise ListingNotFound(listing_id)
    return _listing(rows[0])


def create_listing(
    conn: psycopg.Connection, product_key: str, terms: ListingTerms
) -> SellerListing:
    values = _term_params({name: getattr(terms, name) for name in TERM_COLUMNS})
    with conn.transaction():
        product = conn.execute(
            "SELECT product_id FROM products WHERE product_key = %s", (product_key,)
        ).fetchone()
        if product is None:
            raise ProductNotFound(product_key)
        _require_platform(conn, terms.platform)
        values.update(seller_id=SELLER_ID, product_id=product[0])
        # Tekillik kısmi indeksle korunur: silinen kayıt yeniden eklemeyi engellemez.
        row = conn.execute(
            sql.SQL(
                "INSERT INTO seller_listings ({}) VALUES ({})"
                " ON CONFLICT (seller_id, product_id) WHERE deleted_at IS NULL"
                " DO NOTHING RETURNING id"
            ).format(
                sql.SQL(", ").join(map(sql.Identifier, values)),
                sql.SQL(", ").join(map(sql.Placeholder, values)),
            ),
            values,
        ).fetchone()
        if row is None:
            raise ListingExists(product_key)
        return read_listing(conn, row[0])


def update_listing(
    conn: psycopg.Connection, listing_id: int, version: int, changes: Mapping
) -> SellerListing:
    """Yalnız verilen sütunları değiştirir; sürüm eskiyse hiçbir şey yazmaz."""
    if not changes or not set(changes) <= set(TERM_COLUMNS):
        raise ValueError("Değişecek portföy alanları geçersiz")
    values = _term_params(changes)
    with conn.transaction():
        _require_platform(conn, values.get("platform"))
        row = conn.execute(
            sql.SQL(
                "UPDATE seller_listings SET {}, version = version + 1,"
                " updated_at = greatest(now(), updated_at)"
                " WHERE id = %(id)s AND seller_id = %(seller)s"
                " AND deleted_at IS NULL AND version = %(version)s RETURNING id"
            ).format(
                sql.SQL(", ").join(
                    sql.SQL("{} = {}").format(sql.Identifier(n), sql.Placeholder(n))
                    for n in values
                )
            ),
            {**values, "id": listing_id, "seller": SELLER_ID, "version": version},
        ).fetchone()
        # Kayıt yoksa read_listing ListingNotFound verir; varsa sürüm eskidir.
        current = read_listing(conn, listing_id)
        if row is None:
            raise VersionConflict(listing_id)
        return current


def delete_listing(conn: psycopg.Connection, listing_id: int, version: int) -> None:
    """Kaydı gizler (soft delete) ve açık uyarılarını kapatır."""
    with conn.transaction():
        row = conn.execute(
            "UPDATE seller_listings SET deleted_at = greatest(now(), created_at),"
            " updated_at = greatest(now(), updated_at), version = version + 1"
            " WHERE id = %s AND seller_id = %s AND deleted_at IS NULL"
            " AND version = %s RETURNING id",
            (listing_id, SELLER_ID, version),
        ).fetchone()
        if row is None:
            read_listing(conn, listing_id)
            raise VersionConflict(listing_id)
        conn.execute(
            "UPDATE seller_alerts SET status = 'resolved',"
            " resolved_at = greatest(now(), created_at)"
            " WHERE listing_id = %s AND seller_id = %s AND status = 'open'",
            (listing_id, SELLER_ID),
        )


# --- Uyarılar ------------------------------------------------------------------


def list_alerts(
    conn: psycopg.Connection, status: str = "open", limit: int = 50
) -> tuple[SellerAlert, ...]:
    rows = _rows(
        conn,
        _ALERT_QUERY + " AND a.status = %(status)s"
        " ORDER BY a.created_at DESC, a.id DESC LIMIT %(limit)s",
        {"seller": SELLER_ID, "status": status, "limit": limit},
    )
    return tuple(SellerAlert(**row) for row in rows)


def dismiss_alert(conn: psycopg.Connection, alert_id: int) -> SellerAlert:
    """Açık uyarıyı kapatır; zaten kapatılmışsa aynı kaydı döndürür."""
    with conn.transaction():
        conn.execute(
            "UPDATE seller_alerts SET status = 'dismissed',"
            " resolved_at = greatest(now(), created_at)"
            " WHERE id = %s AND seller_id = %s AND status = 'open'",
            (alert_id, SELLER_ID),
        )
        rows = _rows(
            conn,
            _ALERT_QUERY + " AND a.id = %(id)s",
            {"seller": SELLER_ID, "id": alert_id},
        )
        if not rows:
            raise AlertNotFound(alert_id)
        alert = SellerAlert(**rows[0])
        if alert.status != "dismissed":
            raise AlertClosed(alert_id)
        return alert


def portfolio_state(conn: psycopg.Connection) -> tuple[datetime | None, int]:
    """Son biten tur ve portföyün değişim sayacı; aynıysa uyarılar da aynıdır."""
    return conn.execute(
        "SELECT (SELECT max(finished_at) FROM collection_runs),"
        " (SELECT coalesce(sum(version), 0)::bigint FROM seller_listings"
        " WHERE seller_id = %s)",
        (SELLER_ID,),
    ).fetchone()


def ongoing_alerts(conn: psycopg.Connection) -> dict[int, dict[str, dict]]:
    """Durumu süren uyarılar: kayıt → tür → içerik.

    Satıcının kapattığı uyarı `dismissed` kaldığı sürece durumu da sürüyordur;
    durum bitince `resolved` olur (`sync_alerts`).
    """
    found: dict[int, dict[str, dict]] = {}
    for listing_id, alert_type, payload in conn.execute(
        "SELECT listing_id, alert_type, payload FROM seller_alerts"
        " WHERE seller_id = %s AND listing_id IS NOT NULL"
        " AND status IN ('open', 'dismissed')",
        (SELLER_ID,),
    ):
        found.setdefault(listing_id, {})[alert_type] = payload
    return found


def sync_alerts(
    conn: psycopg.Connection,
    listing: SellerListing,
    alerts: Iterable[Alert],
    *,
    held: Collection[str] = (),
) -> tuple[list[str], list[str]]:
    """Kaydın uyarılarını verilen kümeye eşitler; (açılan, kapanan) türler.

    Süren uyarının tutarları güncellenir, satıcının kapattığı yeniden açılmaz.
    `held` türlerine dokunulmaz.
    """
    opened: list[str] = []
    closed: list[str] = []
    with conn.transaction():
        # Kayıt hesap sırasında değiştiyse sonuç eskidir; silindiyse uyarısı
        # listede sahipsiz kalırdı.
        current = conn.execute(
            "SELECT 1 FROM seller_listings WHERE id = %s AND seller_id = %s"
            " AND version = %s AND deleted_at IS NULL FOR UPDATE",
            (listing.id, SELLER_ID, listing.version),
        ).fetchone()
        if current is None:
            return opened, closed
        ongoing = {
            alert_type: alert_id
            for alert_id, alert_type in conn.execute(
                "SELECT id, alert_type FROM seller_alerts WHERE listing_id = %s"
                " AND seller_id = %s AND status IN ('open', 'dismissed')",
                (listing.id, SELLER_ID),
            )
        }
        for alert in alerts:
            alert_id = ongoing.pop(alert.alert_type, None)
            if alert_id is not None:
                conn.execute(
                    "UPDATE seller_alerts SET payload = %s WHERE id = %s",
                    (Jsonb(alert.payload), alert_id),
                )
                continue
            conn.execute(
                "INSERT INTO seller_alerts"
                " (seller_id, listing_id, alert_type, severity, payload)"
                " VALUES (%s, %s, %s, %s, %s)",
                (
                    SELLER_ID,
                    listing.id,
                    alert.alert_type,
                    alert.severity,
                    Jsonb(alert.payload),
                ),
            )
            opened.append(alert.alert_type)
        for alert_type, alert_id in ongoing.items():
            if alert_type in held:
                continue
            conn.execute(
                "UPDATE seller_alerts SET status = 'resolved',"
                " resolved_at = greatest(now(), created_at) WHERE id = %s",
                (alert_id,),
            )
            closed.append(alert_type)
    return opened, closed


# --- İş kuyruğu ----------------------------------------------------------------


def onboarding_dedupe_key(target: Mapping) -> str:
    """Katalogdaki tekillik kuralı: marka + model + kapasite, harf duyarsız."""
    return "onboard_product:{}|{}|{}".format(
        target["brand"].casefold(), target["model"].casefold(), target["storage_gb"]
    )


def _request_hash(job_type: str, payload: Mapping) -> str:
    canonical = json.dumps(
        [job_type, payload], sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def read_job(conn: psycopg.Connection, job_id: UUID) -> ScrapeJob:
    rows = _rows(
        conn,
        sql.SQL("SELECT {} FROM scrape_jobs WHERE id = %s AND seller_id = %s").format(
            _JOB_COLUMNS
        ),
        (job_id, SELLER_ID),
    )
    if not rows:
        raise JobNotFound(job_id)
    return ScrapeJob(**rows[0])


def list_jobs(
    conn: psycopg.Connection, status: str | None = None, limit: int = 20
) -> tuple[ScrapeJob, ...]:
    """Son işler, en yeni önce; `status` verilirse yalnız o durumdakiler."""
    rows = _rows(
        conn,
        sql.SQL(
            "SELECT {} FROM scrape_jobs WHERE seller_id = %(seller)s"
            " AND (%(status)s::text IS NULL OR status = %(status)s)"
            " ORDER BY created_at DESC, id LIMIT %(limit)s"
        ).format(_JOB_COLUMNS),
        {"seller": SELLER_ID, "status": status, "limit": limit},
    )
    return tuple(ScrapeJob(**row) for row in rows)


def enqueue_onboarding(
    conn: psycopg.Connection, target: Mapping, idempotency_key: str
) -> EnqueuedJob:
    """Telefon ekleme işini kuyruğa yazar; tekrar eden istek ikinci iş açmaz.

    Anahtar ve iş aynı işlemde kalıcı olur: hata dönen istek anahtarı tüketmez,
    aynı anahtarla yeniden denenebilir. Aynı anda gelen ikinci istek, ilkinin
    işlemi bitene kadar anahtarın tekil indeksinde bekler.
    """
    payload = dict(target)
    request_hash = _request_hash("onboard_product", payload)
    with conn.transaction():
        conn.execute(
            "DELETE FROM idempotency_keys WHERE (seller_id, idempotency_key) IN ("
            "SELECT seller_id, idempotency_key FROM idempotency_keys"
            " WHERE expires_at <= now() FOR UPDATE SKIP LOCKED)"
        )
        claimed = conn.execute(
            "INSERT INTO idempotency_keys"
            " (seller_id, idempotency_key, request_hash, state)"
            " VALUES (%s, %s, %s, 'in_flight') ON CONFLICT DO NOTHING RETURNING 1",
            (SELLER_ID, idempotency_key, request_hash),
        ).fetchone()
        if claimed is None:
            return _replay(conn, idempotency_key, request_hash)
        product = conn.execute(
            "SELECT active FROM products WHERE lower(brand) = lower(%(brand)s)"
            " AND lower(model) = lower(%(model)s) AND storage_gb = %(storage_gb)s",
            payload,
        ).fetchone()
        if product is not None:
            error = ProductTracked if product[0] else ProductInactive
            raise error(idempotency_key)
        result = _insert_or_reuse(conn, payload)
        conn.execute(
            "UPDATE idempotency_keys SET state = 'completed', status_code = 202,"
            " response_body = %s, job_id = %s"
            " WHERE seller_id = %s AND idempotency_key = %s",
            (
                Jsonb({"created": result.created}),
                result.job.id,
                SELLER_ID,
                idempotency_key,
            ),
        )
        return result


def _replay(
    conn: psycopg.Connection, idempotency_key: str, request_hash: str
) -> EnqueuedJob:
    row = conn.execute(
        "SELECT request_hash, state, response_body, job_id FROM idempotency_keys"
        " WHERE seller_id = %s AND idempotency_key = %s",
        (SELLER_ID, idempotency_key),
    ).fetchone()
    if row is None:
        raise IdempotencyInFlight(idempotency_key)
    stored_hash, state, body, job_id = row
    if stored_hash != request_hash:
        raise IdempotencyMismatch(idempotency_key)
    if state != "completed" or job_id is None:
        raise IdempotencyInFlight(idempotency_key)
    return EnqueuedJob(read_job(conn, job_id), bool((body or {}).get("created")))


def _insert_or_reuse(conn: psycopg.Connection, payload: dict) -> EnqueuedJob:
    dedupe_key = onboarding_dedupe_key(payload)
    # Aktif iş, INSERT ile SELECT arasında bitebilir; o zaman yeniden eklenir.
    for _ in range(3):
        row = conn.execute(
            "INSERT INTO scrape_jobs (seller_id, job_type, dedupe_key, payload)"
            " VALUES (%s, 'onboard_product', %s, %s)"
            " ON CONFLICT (dedupe_key) WHERE status IN ('queued', 'running')"
            " DO NOTHING RETURNING id",
            (SELLER_ID, dedupe_key, Jsonb(payload)),
        ).fetchone()
        if row is not None:
            return EnqueuedJob(read_job(conn, row[0]), True)
        active = conn.execute(
            "SELECT id FROM scrape_jobs WHERE dedupe_key = %s"
            " AND status IN ('queued', 'running')",
            (dedupe_key,),
        ).fetchone()
        if active is not None:
            job = read_job(conn, active[0])
            if job.cancel_requested_at is not None:
                raise JobCancelling(job.id)
            return EnqueuedJob(job, False)
    raise IdempotencyInFlight(dedupe_key)


def cancel_job(conn: psycopg.Connection, job_id: UUID) -> ScrapeJob:
    """Bekleyen işi hemen iptal eder; çalışan işten durmasını ister.

    Çalışan işi worker güvenli bir noktada kendisi durdurur. Yinelenen iptal
    isteği zararsızdır; başarıyla ya da hatayla bitmiş iş iptal edilemez.
    """
    with conn.transaction():
        conn.execute(
            "UPDATE scrape_jobs SET"
            " cancel_requested_at = coalesce(cancel_requested_at, now()),"
            " completed_at = CASE WHEN status = 'queued'"
            "   THEN greatest(now(), created_at) END,"
            " stage = CASE WHEN status = 'queued' THEN 'cancelled' ELSE stage END,"
            " status = CASE WHEN status = 'queued' THEN 'cancelled' ELSE status END"
            " WHERE id = %s AND seller_id = %s AND status IN ('queued', 'running')",
            (job_id, SELLER_ID),
        )
        job = read_job(conn, job_id)
        if job.status in ("succeeded", "failed"):
            raise JobFinished(job_id)
        return job
