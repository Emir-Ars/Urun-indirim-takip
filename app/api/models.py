"""Veritabanı görüntüsünü ortak API cevabına dönüştürür."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import unicodedata

from app.api.schemas import (
    ProductResponse,
    ProductSummaryResponse,
    RunsResponse,
    SummarySort,
    SummaryState,
)
from app.database.read import ProductSnapshot, ProductSummaryRow, RunSummaryRow
from app.price_statistics import calculate_statistics

STALE_AFTER = timedelta(hours=18)


@dataclass(frozen=True)
class SummaryQuery:
    """Özet listesinin isteğe bağlı arama, filtre, sıralama ve sayfa ayarı.

    Varsayılan değerler hiçbir şeyi süzmez ve katalog sırasını korur; böylece
    parametresiz istek eski cevabın aynısını verir.
    """

    q: str | None = None
    brand: str | None = None
    storage_gb: int | None = None
    state: SummaryState | None = None
    platform: str | None = None
    min_price: int | None = None
    max_price: int | None = None
    sort: SummarySort | None = None
    limit: int | None = None
    offset: int = 0


def fold_text(text: str) -> str:
    """Aramada büyük/küçük harf, Türkçe I/İ/ı ve aksan farkını yok sayar."""
    # casefold "İ" harfini "i" + birleşik nokta yapar ve "I"yı "ı" saymaz;
    # bu yüzden üç I biçimi önce düz "i"ye çevrilir, aksanlar sonra atılır.
    text = text.replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _search_text(item: dict) -> str:
    product = item["product"]
    capacity = product.storage_gb
    parts = [product.brand, product.model, f"{capacity} GB", f"{capacity}GB"]
    if capacity % 1024 == 0:
        parts += [f"{capacity // 1024} TB", f"{capacity // 1024}TB"]
    return fold_text(" ".join(parts))


def _matches(item: dict, query: SummaryQuery, terms: tuple[str, ...]) -> bool:
    product = item["product"]
    price = item["best_price"]
    if terms and not all(term in _search_text(item) for term in terms):
        return False
    if query.brand is not None and fold_text(product.brand) != fold_text(query.brand):
        return False
    if query.storage_gb is not None and product.storage_gb != query.storage_gb:
        return False
    if query.state is not None and item["state"] != query.state:
        return False
    if query.platform is not None and item["platform"] != query.platform:
        return False
    if query.min_price is not None and (price is None or price < query.min_price):
        return False
    if query.max_price is not None and (price is None or price > query.max_price):
        return False
    return True


def _near_low_ratio(item: dict) -> float | None:
    price, low = item["best_price"], item["low_30d_price"]
    return price / low if price is not None and low else None


def _sort_key(sort: SummarySort):
    # Değeri olmayan ürünler her sıralamada sona gider; eşitlikte katalog
    # kimliği kullanılır, böylece aynı veri her istekte aynı sırayı verir.
    def missing_last(value, product_id):
        return (value is None, value if value is not None else 0, product_id)

    if sort == "price_asc":
        return lambda item: missing_last(item["best_price"], item["product"].product_id)
    if sort == "price_desc":
        return lambda item: missing_last(
            -item["best_price"] if item["best_price"] is not None else None,
            item["product"].product_id,
        )
    if sort == "drop_pct":
        return lambda item: missing_last(
            item["price_change_pct"], item["product"].product_id
        )
    if sort == "near_low_30d":
        return lambda item: missing_last(
            _near_low_ratio(item), item["product"].product_id
        )
    return lambda item: (
        fold_text(item["product"].brand),
        fold_text(item["product"].model),
        item["product"].storage_gb,
        item["product"].product_id,
    )


def select_summary_items(
    items: list[dict], query: SummaryQuery
) -> tuple[list[dict], int]:
    """Filtreleri uygular, sıralar ve sayfayı keser; (sayfa, filtrelenen sayı)."""
    terms = tuple(fold_text(query.q).split()) if query.q else ()
    selected = [item for item in items if _matches(item, query, terms)]
    if query.sort is not None:
        selected.sort(key=_sort_key(query.sort))
    end = None if query.limit is None else query.offset + query.limit
    return selected[query.offset : end], len(selected)


def product_response(
    snapshot: ProductSnapshot, generated_at: datetime
) -> ProductResponse:
    checked_at = snapshot.best_offer.checked_at if snapshot.best_offer else None
    age = generated_at - checked_at if checked_at is not None else None
    return ProductResponse.model_validate(
        {
            "product": snapshot.product,
            "state": snapshot.state,
            "current": snapshot.current,
            "checks": snapshot.checks,
            "best_offer": snapshot.best_offer,
            "last_successful_offer": snapshot.last_successful_offer,
            "history": snapshot.history,
            "cimri_history": snapshot.cimri_history,
            "statistics": calculate_statistics(snapshot),
            "generated_at": generated_at,
            "price_age_seconds": (
                max(0.0, age.total_seconds()) if age is not None else None
            ),
            "is_stale": age >= STALE_AFTER if age is not None else None,
        }
    )


def products_summary_response(
    rows: tuple[ProductSummaryRow, ...],
    generated_at: datetime,
    query: SummaryQuery = SummaryQuery(),
) -> ProductSummaryResponse:
    items = []
    for row in rows:
        change_kurus = None
        change_pct = None
        if (
            row.comparable_with_previous
            and row.best_price is not None
            and row.previous_best_price is not None
            and row.previous_best_price > 0
        ):
            change_kurus = row.best_price - row.previous_best_price
            change_pct = round((change_kurus / row.previous_best_price) * 100, 2)
        age = generated_at - row.checked_at if row.checked_at is not None else None
        items.append(
            {
                "product": row.product,
                "state": row.state,
                "run_id": row.run_id,
                "best_price": row.best_price,
                "previous_best_price": row.previous_best_price,
                "price_change_kurus": change_kurus,
                "price_change_pct": change_pct,
                "comparable_with_previous": row.comparable_with_previous,
                "platform": row.platform,
                "platform_name": row.platform_name,
                "seller_name": row.seller_name,
                "stock_status": row.stock_status,
                "checked_at": row.checked_at,
                "planned_pages": row.planned_pages,
                "answered_pages": row.answered_pages,
                "error_pages": row.error_pages,
                "partial": row.partial,
                "is_stale": age >= STALE_AFTER if age is not None else None,
                "low_30d_price": row.low_30d_price,
                "offer_url": row.offer_url,
                "url": row.url,
            }
        )
    page, filtered_count = select_summary_items(items, query)
    return ProductSummaryResponse.model_validate(
        {
            "items": tuple(page),
            "total_count": len(items),
            "filtered_count": filtered_count,
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def runs_response(
    rows: tuple[RunSummaryRow, ...], generated_at: datetime
) -> RunsResponse:
    runs = []
    for row in rows:
        duration = (
            max(0.0, (row.finished_at - row.started_at).total_seconds())
            if row.finished_at is not None
            else None
        )
        runs.append(
            {
                "run_id": row.run_id,
                "trigger": row.trigger,
                "status": row.status,
                "started_at": row.started_at,
                "finished_at": row.finished_at,
                "duration_seconds": duration,
                "planned_count": row.planned_count,
                "offer_count": row.offer_count,
                "sold_out_count": row.sold_out_count,
                "error_count": row.error_count,
                "unchecked_count": row.unchecked_count,
                "error_codes": tuple(
                    {"code": code, "count": count} for code, count in row.error_codes
                ),
            }
        )
    return RunsResponse.model_validate(
        {"runs": tuple(runs), "generated_at": generated_at}
    )
