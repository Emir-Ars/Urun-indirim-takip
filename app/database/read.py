"""API için kayıtlı ürün, tur ve iki ayrı fiyat geçmişini yalnız okur."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

import psycopg
from psycopg.pq import TransactionStatus
from psycopg.rows import dict_row

from app.contracts import Product


@dataclass(frozen=True)
class RunInfo:
    run_id: int
    trigger: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    planned_count: int
    note: str | None


@dataclass(frozen=True)
class RunStatus:
    running: RunInfo | None
    completed: RunInfo | None


@dataclass(frozen=True)
class ListingResult:
    run_id: int
    listing_id: str
    product_id: int
    platform: str
    platform_name: str
    platform_active: bool
    url: str
    color: str
    listing_active: bool
    checked_at: datetime | None
    outcome: str | None
    current_price: int | None
    original_price: int | None
    seller_name: str | None
    seller_rating: Decimal | None
    seller_rating_scale: Decimal | None
    stock_status: str | None
    error_code: str | None
    error_message: str | None
    offer_url: str | None = None


@dataclass(frozen=True)
class ProductRun:
    run_id: int
    product_id: int
    run_started_at: datetime
    run_finished_at: datetime
    planned_pages: int
    answered_pages: int
    offer_pages: int
    sold_out_pages: int
    error_pages: int
    best_price: int | None
    best_listing_id: str | None
    best_checked_at: datetime | None
    last_checked_at: datetime | None
    previous_run_id: int | None
    previous_best_price: int | None
    hours_since_previous: Decimal | None
    comparable_with_previous: bool
    planned_listing_ids: tuple[str, ...]

    @property
    def unchecked_pages(self) -> int:
        return self.planned_pages - self.answered_pages - self.error_pages

    @property
    def partial(self) -> bool:
        return self.answered_pages < self.planned_pages


@dataclass(frozen=True)
class MarketPoint:
    day: date
    price_kurus: int | None
    source: str
    source_product_id: str
    source_url: str
    captured_at: datetime


@dataclass(frozen=True)
class ProductSnapshot:
    product: Product
    current: ProductRun | None
    checks: tuple[ListingResult, ...]
    best_offer: ListingResult | None
    last_successful_offer: ListingResult | None
    history: tuple[ProductRun, ...]
    all_history: tuple[ProductRun, ...]
    cimri_history: tuple[MarketPoint, ...]

    @property
    def state(self) -> Literal["offer", "sold_out", "unverified", "no_history"]:
        if self.current is None:
            return "no_history"
        if self.current.best_price is not None:
            return "offer"
        if self.current.sold_out_pages == self.current.planned_pages:
            return "sold_out"
        return "unverified"


@dataclass(frozen=True)
class ProductSummaryRow:
    product: Product
    run_id: int | None
    best_price: int | None
    previous_best_price: int | None
    comparable_with_previous: bool
    platform: str | None
    platform_name: str | None
    seller_name: str | None
    stock_status: str | None
    checked_at: datetime | None
    planned_pages: int
    answered_pages: int
    sold_out_pages: int
    error_pages: int
    low_30d_price: int | None
    offer_url: str | None
    url: str | None

    @property
    def partial(self) -> bool:
        return self.answered_pages < self.planned_pages

    @property
    def state(self) -> Literal["offer", "sold_out", "unverified", "no_history"]:
        if self.run_id is None:
            return "no_history"
        if self.best_price is not None:
            return "offer"
        if self.sold_out_pages == self.planned_pages and self.planned_pages > 0:
            return "sold_out"
        return "unverified"


@dataclass(frozen=True)
class RunSummaryRow:
    run_id: int
    trigger: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    planned_count: int
    offer_count: int
    sold_out_count: int
    error_count: int
    unchecked_count: int
    error_codes: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class OverviewSnapshot:
    summary: tuple[ProductSummaryRow, ...]
    last_run: RunSummaryRow | None


@dataclass(frozen=True)
class PlatformLow10d:
    """Bir platformda son 10 gündeki tamamlanmış turların en düşük teklif fiyatı."""

    platform: str
    platform_name: str
    low_10d_kurus: int
    observations: int
    period_started_at: datetime
    period_ended_at: datetime


@dataclass(frozen=True)
class ProductStatisticsSnapshot:
    snapshot: ProductSnapshot
    platform_lows_10d: tuple[PlatformLow10d, ...]


@dataclass(frozen=True)
class PlatformOfferRow:
    platform: str
    platform_name: str
    offered_products: int


@dataclass(frozen=True)
class PlatformBreakdownSnapshot:
    summary: tuple[ProductSummaryRow, ...]
    platforms: tuple[PlatformOfferRow, ...]


_PRODUCT_QUERY = (
    "SELECT product_id, product_key, brand, model, storage_gb, active FROM products"
)
_RUN_QUERY = (
    'SELECT run_id, "trigger", status, started_at, finished_at, planned_count, note'
    " FROM collection_runs WHERE status = %s ORDER BY run_id DESC LIMIT 1"
)
_CHECK_SELECT = """
SELECT c.run_id, c.listing_id, c.product_id, l.platform,
       p.name AS platform_name, p.active AS platform_active,
       l.url, l.color, l.active AS listing_active,
       c.checked_at, c.outcome, c.current_price, c.original_price,
       c.seller_name, c.seller_rating, c.seller_rating_scale, c.stock_status,
       c.error_code, c.error_message, c.offer_url
FROM listing_checks c
JOIN listings l ON l.listing_id = c.listing_id
JOIN platforms p ON p.key = l.platform
"""
_CHECK_QUERY = _CHECK_SELECT + "WHERE c.product_id = %s AND c.run_id = %s\n"
_HISTORY_QUERY = """
SELECT v.*, r.finished_at AS run_finished_at,
       b.checked_at AS best_checked_at,
       pages.last_checked_at, pages.planned_listing_ids
FROM product_run_prices v
JOIN collection_runs r ON r.run_id = v.run_id
JOIN (
    SELECT run_id, max(checked_at) AS last_checked_at,
           array_agg(listing_id ORDER BY listing_id) AS planned_listing_ids
    FROM listing_checks WHERE product_id = %s GROUP BY run_id
) pages ON pages.run_id = v.run_id
LEFT JOIN listing_checks b ON b.run_id = v.run_id
    AND b.product_id = v.product_id AND b.listing_id = v.best_listing_id
WHERE v.product_id = %s ORDER BY v.run_id
"""
_MARKET_QUERY = """
WITH latest AS (
    SELECT max(day) AS day FROM market_history
    WHERE product_id = %s AND source = 'cimri'
)
SELECT m.day, m.price_kurus, m.source, m.source_product_id,
       m.source_url, m.captured_at
FROM market_history m CROSS JOIN latest
WHERE m.product_id = %s AND m.source = 'cimri'
  AND m.day BETWEEN latest.day - (%s::integer - 1) AND latest.day
ORDER BY m.day
"""
_SUMMARY_QUERY = """
WITH latest AS (
    SELECT DISTINCT ON (product_id)
           product_id, run_id, run_started_at, planned_pages, answered_pages,
           sold_out_pages, error_pages, best_price, best_listing_id,
           previous_best_price, comparable_with_previous
    FROM product_run_prices
    ORDER BY product_id, run_id DESC
),
lows AS (
    SELECT v.product_id, min(v.best_price) AS low_30d_price
    FROM product_run_prices v
    JOIN latest l ON l.product_id = v.product_id
    WHERE v.answered_pages = v.planned_pages
      AND v.best_price IS NOT NULL
      AND v.run_started_at >= l.run_started_at - interval '30 days'
    GROUP BY v.product_id
)
SELECT p.product_id, p.product_key, p.brand, p.model, p.storage_gb, p.active,
       l.run_id, l.best_price, l.previous_best_price,
       coalesce(l.comparable_with_previous, false) AS comparable_with_previous,
       li.platform, pl.name AS platform_name,
       b.seller_name, b.stock_status, b.checked_at,
       coalesce(l.planned_pages, 0) AS planned_pages,
       coalesce(l.answered_pages, 0) AS answered_pages,
       coalesce(l.sold_out_pages, 0) AS sold_out_pages,
       coalesce(l.error_pages, 0) AS error_pages,
       lows.low_30d_price,
       b.offer_url, li.url
FROM products p
LEFT JOIN latest l ON l.product_id = p.product_id
LEFT JOIN listing_checks b
       ON b.run_id = l.run_id
      AND b.product_id = l.product_id
      AND b.listing_id = l.best_listing_id
LEFT JOIN listings li ON li.listing_id = l.best_listing_id
LEFT JOIN platforms pl ON pl.key = li.platform
LEFT JOIN lows ON lows.product_id = p.product_id
WHERE p.active
ORDER BY p.product_id
"""
_RECENT_RUNS_QUERY = """
WITH recent AS (
    SELECT run_id, "trigger", status, started_at, finished_at, planned_count
    FROM collection_runs
    ORDER BY run_id DESC
    LIMIT %s
)
SELECT r.run_id, r."trigger", r.status, r.started_at, r.finished_at, r.planned_count,
       count(c.listing_id) FILTER (WHERE c.outcome = 'offer') AS offer_count,
       count(c.listing_id) FILTER (WHERE c.outcome = 'sold_out') AS sold_out_count,
       count(c.listing_id) FILTER (WHERE c.outcome = 'error') AS error_count,
       count(c.listing_id) FILTER (WHERE c.outcome IS NULL) AS unchecked_count
FROM recent r
LEFT JOIN listing_checks c ON c.run_id = r.run_id
GROUP BY r.run_id, r."trigger", r.status, r.started_at, r.finished_at, r.planned_count
ORDER BY r.run_id DESC
"""
_RUN_ERROR_CODES_QUERY = """
SELECT run_id, error_code, count(*) AS cnt
FROM listing_checks
WHERE run_id = ANY(%s) AND outcome = 'error' AND error_code IS NOT NULL
GROUP BY run_id, error_code
ORDER BY run_id DESC, cnt DESC, error_code
"""

PLATFORM_LOW_DAYS = 10
_PLATFORM_LOWS_QUERY = """
SELECT l.platform, p.name AS platform_name,
       min(c.current_price) AS low_10d_kurus,
       count(*) AS observations,
       min(c.checked_at) AS period_started_at,
       max(c.checked_at) AS period_ended_at
FROM listing_checks c
JOIN collection_runs r ON r.run_id = c.run_id
JOIN listings l ON l.listing_id = c.listing_id
JOIN platforms p ON p.key = l.platform
WHERE c.product_id = %s
  AND r.status = 'completed'
  AND c.outcome = 'offer'
  AND c.current_price IS NOT NULL
  AND c.checked_at BETWEEN %s AND %s
GROUP BY l.platform, p.name
ORDER BY l.platform
"""
_PLATFORM_OFFERS_QUERY = """
WITH latest AS (
    SELECT DISTINCT ON (v.product_id) v.product_id, v.run_id
    FROM product_run_prices v
    JOIN products pr ON pr.product_id = v.product_id
    WHERE pr.active
    ORDER BY v.product_id, v.run_id DESC
),
offered AS (
    SELECT li.platform, count(DISTINCT c.product_id) AS offered_products
    FROM latest lt
    JOIN listing_checks c ON c.run_id = lt.run_id AND c.product_id = lt.product_id
    JOIN listings li ON li.listing_id = c.listing_id
    WHERE c.outcome = 'offer' AND c.current_price IS NOT NULL
    GROUP BY li.platform
)
SELECT pl.key AS platform, pl.name AS platform_name,
       coalesce(o.offered_products, 0) AS offered_products
FROM platforms pl
LEFT JOIN offered o ON o.platform = pl.key
ORDER BY pl.key
"""

# Satıcı özeti için bütün etkin ürünler birkaç toplu sorguyla okunur; tek tek
# ürün okuması 60 ürün için yüzlerce sorgu demektir.
_ACTIVE_PRODUCTS_QUERY = _PRODUCT_QUERY + " WHERE active ORDER BY product_id"
_ACTIVE_HISTORY_QUERY = """
SELECT v.*, r.finished_at AS run_finished_at,
       b.checked_at AS best_checked_at,
       pages.last_checked_at, pages.planned_listing_ids
FROM product_run_prices v
JOIN products pr ON pr.product_id = v.product_id AND pr.active
JOIN collection_runs r ON r.run_id = v.run_id
JOIN (
    SELECT product_id, run_id, max(checked_at) AS last_checked_at,
           array_agg(listing_id ORDER BY listing_id) AS planned_listing_ids
    FROM listing_checks
    WHERE product_id IN (SELECT product_id FROM products WHERE active)
    GROUP BY product_id, run_id
) pages ON pages.run_id = v.run_id AND pages.product_id = v.product_id
LEFT JOIN listing_checks b ON b.run_id = v.run_id
    AND b.product_id = v.product_id AND b.listing_id = v.best_listing_id
ORDER BY v.product_id, v.run_id
"""
_BATCH_CHECK_QUERY = (
    _CHECK_SELECT + """JOIN unnest(%s::integer[], %s::bigint[]) AS w(product_id, run_id)
    ON w.product_id = c.product_id AND w.run_id = c.run_id
ORDER BY c.product_id, c.listing_id
"""
)
_BATCH_BEST_CHECK_QUERY = (
    _CHECK_SELECT + """JOIN unnest(%s::integer[], %s::bigint[], %s::text[])
    AS w(product_id, run_id, listing_id)
    ON w.product_id = c.product_id AND w.run_id = c.run_id
   AND w.listing_id = c.listing_id
ORDER BY c.product_id
"""
)
_BATCH_PLATFORM_LOWS_QUERY = """
SELECT w.product_id, l.platform, p.name AS platform_name,
       min(c.current_price) AS low_10d_kurus,
       count(*) AS observations,
       min(c.checked_at) AS period_started_at,
       max(c.checked_at) AS period_ended_at
FROM unnest(%s::integer[], %s::timestamptz[], %s::timestamptz[])
    AS w(product_id, start_at, end_at)
JOIN listing_checks c ON c.product_id = w.product_id
    AND c.checked_at BETWEEN w.start_at AND w.end_at
JOIN collection_runs r ON r.run_id = c.run_id
JOIN listings l ON l.listing_id = c.listing_id
JOIN platforms p ON p.key = l.platform
WHERE r.status = 'completed'
  AND c.outcome = 'offer'
  AND c.current_price IS NOT NULL
GROUP BY w.product_id, l.platform, p.name
ORDER BY w.product_id, l.platform
"""


@contextmanager
def _read_transaction(conn: psycopg.Connection) -> Iterator[None]:
    if conn.closed:
        raise psycopg.InterfaceError("Veritabanı bağlantısı kapalı")
    if conn.info.transaction_status != TransactionStatus.IDLE:
        raise ValueError("Okuma için bağlantıda açık bir işlem bulunmamalı")
    with conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        conn.execute("SET LOCAL statement_timeout = '5s'")
        conn.execute("SET LOCAL TimeZone = 'UTC'")
        yield


def _rows(conn, query, params=()):
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(query, params)
        return cursor.fetchall()


def _checks(conn, product_id, run_id, listing_id=None):
    query = _CHECK_QUERY
    params = (product_id, run_id)
    if listing_id is not None:
        query += " AND c.listing_id = %s"
        params += (listing_id,)
    rows = _rows(conn, query + " ORDER BY c.listing_id", params)
    return tuple(ListingResult(**row) for row in rows)


def list_products(conn: psycopg.Connection) -> tuple[Product, ...]:
    with _read_transaction(conn):
        rows = _rows(conn, _PRODUCT_QUERY + " WHERE active ORDER BY product_id")
        return tuple(Product(**row) for row in rows)


def read_product_identity(conn: psycopg.Connection, product_key: str) -> Product | None:
    with _read_transaction(conn):
        rows = _rows(conn, _PRODUCT_QUERY + " WHERE product_key = %s", (product_key,))
        return Product(**rows[0]) if rows else None


def read_run_status(conn: psycopg.Connection) -> RunStatus:
    with _read_transaction(conn):
        results = []
        for status in ("running", "completed"):
            rows = _rows(conn, _RUN_QUERY, (status,))
            results.append(RunInfo(**rows[0]) if rows else None)
        return RunStatus(*results)


def read_products_summary(conn: psycopg.Connection) -> tuple[ProductSummaryRow, ...]:
    with _read_transaction(conn):
        return _summary_rows(conn)


def _summary_rows(conn) -> tuple[ProductSummaryRow, ...]:
    rows = _rows(conn, _SUMMARY_QUERY)
    result: list[ProductSummaryRow] = []
    for row in rows:
        product = Product(
            product_id=row["product_id"],
            product_key=row["product_key"],
            brand=row["brand"],
            model=row["model"],
            storage_gb=row["storage_gb"],
            active=row["active"],
        )
        result.append(
            ProductSummaryRow(
                product=product,
                run_id=row["run_id"],
                best_price=row["best_price"],
                previous_best_price=row["previous_best_price"],
                comparable_with_previous=row["comparable_with_previous"],
                platform=row["platform"],
                platform_name=row["platform_name"],
                seller_name=row["seller_name"],
                stock_status=row["stock_status"],
                checked_at=row["checked_at"],
                planned_pages=row["planned_pages"],
                answered_pages=row["answered_pages"],
                sold_out_pages=row["sold_out_pages"],
                error_pages=row["error_pages"],
                low_30d_price=row["low_30d_price"],
                offer_url=row["offer_url"],
                url=row["url"],
            )
        )
    return tuple(result)


def read_recent_runs(
    conn: psycopg.Connection, limit: int = 20
) -> tuple[RunSummaryRow, ...]:
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit, 1–100 arasında bir tam sayı olmalı")
    with _read_transaction(conn):
        return _recent_runs(conn, limit)


def _recent_runs(conn, limit: int) -> tuple[RunSummaryRow, ...]:
    rows = _rows(conn, _RECENT_RUNS_QUERY, (limit,))
    if not rows:
        return ()
    run_ids = [row["run_id"] for row in rows]
    code_rows = _rows(conn, _RUN_ERROR_CODES_QUERY, (run_ids,))
    codes_by_run: dict[int, list[tuple[str, int]]] = {}
    for item in code_rows:
        codes_by_run.setdefault(item["run_id"], []).append(
            (item["error_code"], item["cnt"])
        )
    return tuple(
        RunSummaryRow(
            run_id=row["run_id"],
            trigger=row["trigger"],
            status=row["status"],
            started_at=row["started_at"],
            finished_at=row["finished_at"],
            planned_count=row["planned_count"],
            offer_count=row["offer_count"],
            sold_out_count=row["sold_out_count"],
            error_count=row["error_count"],
            unchecked_count=row["unchecked_count"],
            error_codes=tuple(codes_by_run.get(row["run_id"], ())),
        )
        for row in rows
    )


def read_product(
    conn: psycopg.Connection,
    product_key: str,
    history_days: int = 30,
    cimri_days: int = 366,
) -> ProductSnapshot | None:
    _validate_days(history_days, cimri_days)
    with _read_transaction(conn):
        return _product_snapshot(conn, product_key, history_days, cimri_days)


def read_products(
    conn: psycopg.Connection,
    product_keys: tuple[str, ...],
    history_days: int = 30,
    cimri_days: int = 90,
) -> tuple[ProductSnapshot | None, ...]:
    """Birden çok ürünü tek okuma işleminde, yani aynı veri anından okur.

    Ayrı işlemlerle okunsaydı aradaki bir tur kapanışı ürünleri farklı
    turlardan karşılaştırırdı. Bilinmeyen anahtarın yerinde None döner.
    """
    if not 1 <= len(product_keys) <= 4:
        raise ValueError("product_keys 1–4 ürün içermeli")
    _validate_days(history_days, cimri_days)
    with _read_transaction(conn):
        return tuple(
            _product_snapshot(conn, key, history_days, cimri_days)
            for key in product_keys
        )


def read_overview(conn: psycopg.Connection) -> OverviewSnapshot:
    """Ana sayfa özetini ve son turu tek okuma işleminde, aynı veri anından okur."""
    with _read_transaction(conn):
        summary = _summary_rows(conn)
        last_runs = _recent_runs(conn, 1)
        return OverviewSnapshot(summary, last_runs[0] if last_runs else None)


def _validate_days(history_days: int, cimri_days: int) -> None:
    for name, value in (("history_days", history_days), ("cimri_days", cimri_days)):
        if type(value) is not int or not 1 <= value <= 366:
            raise ValueError(f"{name}, 1–366 arasında bir tam sayı olmalı")


def _product_snapshot(
    conn, product_key: str, history_days: int, cimri_days: int
) -> ProductSnapshot | None:
    rows = _rows(conn, _PRODUCT_QUERY + " WHERE product_key = %s", (product_key,))
    if not rows:
        return None
    product = Product(**rows[0])
    rows = _rows(conn, _HISTORY_QUERY, (product.product_id, product.product_id))
    for row in rows:
        row["planned_listing_ids"] = tuple(row["planned_listing_ids"])
    all_history = tuple(ProductRun(**row) for row in rows)
    current = all_history[-1] if all_history else None
    checks = _checks(conn, product.product_id, current.run_id) if current else ()
    best_offer = next(
        (check for check in checks if check.listing_id == current.best_listing_id),
        None,
    )
    successful = next(
        (run for run in reversed(all_history) if run.best_price is not None), None
    )
    if successful is None:
        last_successful_offer = None
    elif successful == current:
        last_successful_offer = best_offer
    else:
        last_successful_offer = _checks(
            conn, product.product_id, successful.run_id, successful.best_listing_id
        )[0]
    history = ()
    if current:
        start = current.run_started_at - timedelta(days=history_days)
        history = tuple(
            run
            for run in all_history
            if start <= run.run_started_at <= current.run_started_at
        )
    cimri_history = tuple(
        MarketPoint(**row)
        for row in _rows(
            conn,
            _MARKET_QUERY,
            (product.product_id, product.product_id, cimri_days),
        )
    )
    return ProductSnapshot(
        product,
        current,
        checks,
        best_offer,
        last_successful_offer,
        history,
        all_history,
        cimri_history,
    )


def _platform_window(reference_at: datetime) -> tuple[datetime, datetime]:
    if not isinstance(reference_at, datetime) or reference_at.utcoffset() is None:
        raise ValueError("reference_at saat dilimi bilgisi olan bir zaman olmalı")
    return reference_at - timedelta(days=PLATFORM_LOW_DAYS), reference_at


def _platform_lows(
    conn, product_id: int, reference_at: datetime
) -> tuple[PlatformLow10d, ...]:
    start, end = _platform_window(reference_at)
    rows = _rows(conn, _PLATFORM_LOWS_QUERY, (product_id, start, end))
    return tuple(PlatformLow10d(**row) for row in rows)


def read_platform_lows_10d(
    conn: psycopg.Connection, product_id: int, reference_at: datetime
) -> tuple[PlatformLow10d, ...]:
    """Ürünün platform bazında `[reference_at - 10 gün, reference_at]` dibini okur.

    Yalnız tamamlanmış turların fiyatlı `offer` kontrolleri sayılır; süren veya
    yarıda kalan turun fiyatı dibi belirlemez. Gözlemi olmayan platform dönmez.
    """
    _platform_window(reference_at)
    with _read_transaction(conn):
        return _platform_lows(conn, product_id, reference_at)


def _latest_reference(snapshot: ProductSnapshot) -> datetime | None:
    """Ürünün son tamamlanan turunun zamanı (en geç kontrol, yoksa tur bitişi)."""
    current = snapshot.current
    if current is None:
        return None
    return current.last_checked_at or current.run_finished_at


def read_product_statistics(
    conn: psycopg.Connection,
    product_key: str,
    reference_at: datetime | None = None,
) -> ProductStatisticsSnapshot | None:
    """Ürün görüntüsünü ve platform bazlı 10 günlük dibi aynı veri anından okur.

    `reference_at` verilmezse pencere ürünün son tamamlanan turuna sabitlenir;
    böylece eski bir teslim paketinde de dip, istek anına göre boş düşmez.
    Ürünün hiç turu yoksa dip boş döner.
    """
    if reference_at is not None:
        _platform_window(reference_at)
    with _read_transaction(conn):
        snapshot = _product_snapshot(conn, product_key, 30, 1)
        if snapshot is None:
            return None
        reference = reference_at or _latest_reference(snapshot)
        lows = (
            _platform_lows(conn, snapshot.product.product_id, reference)
            if reference is not None
            else ()
        )
        return ProductStatisticsSnapshot(snapshot, lows)


def read_platform_breakdown(conn: psycopg.Connection) -> PlatformBreakdownSnapshot:
    """Katalog özetini ve platform başına teklif veren ürün sayısını birlikte okur.

    Teklif sayısı, her etkin ürünün son turunda o platformda fiyatlı en az bir
    `offer` sonucu olup olmadığına bakar; kayıtlı her platform (teklifsiz de) döner.
    """
    with _read_transaction(conn):
        summary = _summary_rows(conn)
        rows = _rows(conn, _PLATFORM_OFFERS_QUERY)
        return PlatformBreakdownSnapshot(
            summary, tuple(PlatformOfferRow(**row) for row in rows)
        )


def read_seller_overview(
    conn: psycopg.Connection,
) -> tuple[ProductStatisticsSnapshot, ...]:
    """Bütün etkin ürünlerin satıcı özeti girdilerini tek işlemde okur.

    Her ürün için `read_product_statistics(conn, key)` ile aynı görüntüyü
    (30 günlük geçmiş penceresi, son tur teklifleri, son başarılı teklif ve
    son tura sabitlenmiş platform 10 günlük dibi) verir; yalnız Cimri geçmişi
    okunmaz. Sorgu sayısı ürün sayısından bağımsızdır.
    """
    with _read_transaction(conn):
        products = tuple(Product(**row) for row in _rows(conn, _ACTIVE_PRODUCTS_QUERY))
        histories: dict[int, list[ProductRun]] = {}
        for row in _rows(conn, _ACTIVE_HISTORY_QUERY):
            row["planned_listing_ids"] = tuple(row["planned_listing_ids"])
            histories.setdefault(row["product_id"], []).append(ProductRun(**row))
        currents = {key: runs[-1] for key, runs in histories.items()}
        checks: dict[int, list[ListingResult]] = {}
        if currents:
            ids = list(currents)
            for row in _rows(
                conn,
                _BATCH_CHECK_QUERY,
                (ids, [currents[key].run_id for key in ids]),
            ):
                checks.setdefault(row["product_id"], []).append(ListingResult(**row))
        successful = {
            key: next(run for run in reversed(runs) if run.best_price is not None)
            for key, runs in histories.items()
            if any(run.best_price is not None for run in runs)
        }
        older = {key: run for key, run in successful.items() if run != currents[key]}
        older_best: dict[int, ListingResult] = {}
        if older:
            ids = list(older)
            for row in _rows(
                conn,
                _BATCH_BEST_CHECK_QUERY,
                (
                    ids,
                    [older[key].run_id for key in ids],
                    [older[key].best_listing_id for key in ids],
                ),
            ):
                older_best[row["product_id"]] = ListingResult(**row)
        snapshots: list[ProductSnapshot] = []
        for product in products:
            all_history = tuple(histories.get(product.product_id, ()))
            current = all_history[-1] if all_history else None
            product_checks = tuple(checks.get(product.product_id, ()))
            best_offer = next(
                (
                    check
                    for check in product_checks
                    if current is not None
                    and check.listing_id == current.best_listing_id
                ),
                None,
            )
            if product.product_id not in successful:
                last_successful_offer = None
            elif product.product_id in older:
                last_successful_offer = older_best[product.product_id]
            else:
                last_successful_offer = best_offer
            history = ()
            if current is not None:
                start = current.run_started_at - timedelta(days=30)
                history = tuple(
                    run
                    for run in all_history
                    if start <= run.run_started_at <= current.run_started_at
                )
            snapshots.append(
                ProductSnapshot(
                    product,
                    current,
                    product_checks,
                    best_offer,
                    last_successful_offer,
                    history,
                    all_history,
                    (),
                )
            )
        windows = [
            (snapshot.product.product_id, _latest_reference(snapshot))
            for snapshot in snapshots
        ]
        windows = [(key, ref) for key, ref in windows if ref is not None]
        lows: dict[int, list[PlatformLow10d]] = {}
        if windows:
            rows = _rows(
                conn,
                _BATCH_PLATFORM_LOWS_QUERY,
                (
                    [key for key, _ in windows],
                    [_platform_window(ref)[0] for _, ref in windows],
                    [ref for _, ref in windows],
                ),
            )
            for row in rows:
                product_id = row.pop("product_id")
                lows.setdefault(product_id, []).append(PlatformLow10d(**row))
        return tuple(
            ProductStatisticsSnapshot(
                snapshot, tuple(lows.get(snapshot.product.product_id, ()))
            )
            for snapshot in snapshots
        )
