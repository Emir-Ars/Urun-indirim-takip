"""Veritabanı görüntüsünü ortak API cevabına dönüştürür."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
import unicodedata

from app.api.outliers import NOT_OUTLIER, OutlierFlag, detect_offer_outliers
from app.api.schemas import (
    BrandsResponse,
    CompareResponse,
    DeliveryResponse,
    ListingResponse,
    OverviewResponse,
    PlatformsResponse,
    ProductCimriHistoryResponse,
    ProductHistoryResponse,
    ProductOffersResponse,
    ProductResponse,
    ProductStatisticsResponse,
    ProductSummaryResponse,
    RunsResponse,
    SummarySort,
    SummaryState,
)
from app.delivery.state import DeliveryState
from app.database.read import (
    ListingResult,
    OverviewSnapshot,
    PlatformBreakdownSnapshot,
    ProductSnapshot,
    ProductStatisticsSnapshot,
    ProductSummaryRow,
    RunSummaryRow,
)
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


def _summary_items(
    rows: tuple[ProductSummaryRow, ...], generated_at: datetime
) -> list[dict]:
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
    return items


def products_summary_response(
    rows: tuple[ProductSummaryRow, ...],
    generated_at: datetime,
    query: SummaryQuery = SummaryQuery(),
) -> ProductSummaryResponse:
    items = _summary_items(rows, generated_at)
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


def _run_item(row: RunSummaryRow) -> dict:
    duration = (
        max(0.0, (row.finished_at - row.started_at).total_seconds())
        if row.finished_at is not None
        else None
    )
    return {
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


def runs_response(
    rows: tuple[RunSummaryRow, ...], generated_at: datetime
) -> RunsResponse:
    return RunsResponse.model_validate(
        {"runs": tuple(_run_item(row) for row in rows), "generated_at": generated_at}
    )


OVERVIEW_LIST_SIZE = 5


def overview_response(
    snapshot: OverviewSnapshot, generated_at: datetime
) -> OverviewResponse:
    items = _summary_items(snapshot.summary, generated_at)
    states = Counter(item["state"] for item in items)
    brands: dict[str, list[int]] = {}
    leaders: dict[tuple[str, str], int] = {}
    for item in items:
        counts = brands.setdefault(item["product"].brand, [0, 0])
        counts[0] += 1
        if item["state"] == "offer":
            counts[1] += 1
            key = (item["platform"], item["platform_name"])
            leaders[key] = leaders.get(key, 0) + 1
    drops = [
        item
        for item in items
        if item["price_change_pct"] is not None and item["price_change_pct"] < 0
    ]
    drops.sort(key=_sort_key("drop_pct"))
    near_low = [item for item in items if _near_low_ratio(item) is not None]
    near_low.sort(key=_sort_key("near_low_30d"))
    return OverviewResponse.model_validate(
        {
            "counts": {
                "total": len(items),
                "offer": states["offer"],
                "sold_out": states["sold_out"],
                "unverified": states["unverified"],
                "no_history": states["no_history"],
                "stale": sum(1 for item in items if item["is_stale"]),
            },
            # Çok üründen aza; eşitlikte ad sırası, böylece sıra her istekte aynı.
            "brands": tuple(
                {"brand": brand, "products": total, "offers": offers}
                for brand, (total, offers) in sorted(
                    brands.items(),
                    key=lambda entry: (-entry[1][0], fold_text(entry[0])),
                )
            ),
            "platform_leaders": tuple(
                {"platform": platform, "platform_name": name, "products": count}
                for (platform, name), count in sorted(
                    leaders.items(), key=lambda entry: (-entry[1], entry[0][0])
                )
            ),
            "top_drops": tuple(drops[:OVERVIEW_LIST_SIZE]),
            "near_low": tuple(near_low[:OVERVIEW_LIST_SIZE]),
            "last_run": (
                _run_item(snapshot.last_run) if snapshot.last_run is not None else None
            ),
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def compare_response(
    snapshots: tuple[ProductSnapshot, ...], generated_at: datetime
) -> CompareResponse:
    # Bütün ürünler aynı generated_at ile hesaplanır; fiyat yaşı ve bayatlık
    # aynı ana göre karşılaştırılır.
    return CompareResponse.model_validate(
        {
            "items": tuple(
                product_response(snapshot, generated_at) for snapshot in snapshots
            ),
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def delivery_response(
    configured: bool, state: DeliveryState | None, generated_at: datetime
) -> DeliveryResponse:
    # Parola, dosya yolu ve kodun tam parmak izi dışarı verilmez; ekranın
    # gösterdiği kısa paket özeti ve zaman bilgisi yeterlidir.
    details = {
        "database": None,
        "captured_at": None,
        "prepared_at": None,
        "code_commit": None,
        "bundle_sha256_short": None,
    }
    if state is not None:
        details = {
            "database": state.database,
            "captured_at": state.captured_at,
            "prepared_at": state.prepared_at,
            "code_commit": state.code_commit,
            "bundle_sha256_short": state.bundle_sha256[:12],
        }
    return DeliveryResponse.model_validate(
        {
            "mode": "delivery" if configured else "local",
            "verified": configured and state is not None,
            **details,
            "generated_at": generated_at,
        }
    )


def _offer_flags(
    checks: tuple[ListingResult, ...], low_30d_kurus: int | None
) -> dict[str, OutlierFlag]:
    # Platformlar fiyatlandırmada birbirinden bağımsızdır: her platformun
    # teklifleri kendi kümesinde değerlendirilir.
    flags: dict[str, OutlierFlag] = {}
    platforms = sorted({check.platform for check in checks})
    for platform in platforms:
        group = tuple(check for check in checks if check.platform == platform)
        for check, flag in zip(
            group, detect_offer_outliers(group, low_30d_kurus=low_30d_kurus)
        ):
            flags[check.listing_id] = flag
    return flags


def product_offers_response(
    snapshot: ProductSnapshot,
    generated_at: datetime,
    *,
    platform: str | None = None,
    include_outliers: bool = True,
) -> ProductOffersResponse:
    """Son turun sayfalarını aykırılık bayraklarıyla döndürür.

    `platform` verilirse yalnız o platformun sayfaları alınır; verilmezse her
    platform ayrı küme olarak değerlendirilir. `outlier_count` her zaman tespit
    edilen aykırı sayısıdır; `include_outliers=False` yalnız listeden çıkarır.
    """
    checks = tuple(
        check
        for check in snapshot.checks
        if platform is None or check.platform == platform
    )
    low_30d = calculate_statistics(snapshot).low_30d.value
    flags = _offer_flags(checks, low_30d)
    offers = []
    for check in checks:
        flag = flags.get(check.listing_id, NOT_OUTLIER)
        if flag.is_outlier and not include_outliers:
            continue
        offers.append(
            {
                **_listing_fields(check),
                "is_outlier": flag.is_outlier,
                "outlier_reason": flag.outlier_reason,
            }
        )
    current = snapshot.current
    return ProductOffersResponse.model_validate(
        {
            "product": snapshot.product,
            "state": snapshot.state,
            "run_id": current.run_id if current else None,
            "checked_at": current.last_checked_at if current else None,
            "best_offer": snapshot.best_offer,
            "offers": tuple(offers),
            "total_count": len(checks),
            "outlier_count": sum(1 for flag in flags.values() if flag.is_outlier),
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def _listing_fields(check: ListingResult) -> dict:
    # Ortak teklif sözleşmesinden geçirilir: iç hata metni gibi alanlar dışarı
    # verilmez ve iki şema hiçbir zaman ayrışmaz.
    return ListingResponse.model_validate(check).model_dump()


def product_history_response(
    snapshot: ProductSnapshot, days: int, generated_at: datetime
) -> ProductHistoryResponse:
    return ProductHistoryResponse.model_validate(
        {
            "product": snapshot.product,
            "days": days,
            "points": snapshot.history,
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def product_cimri_history_response(
    snapshot: ProductSnapshot, days: int, generated_at: datetime
) -> ProductCimriHistoryResponse:
    return ProductCimriHistoryResponse.model_validate(
        {
            "product": snapshot.product,
            "days": days,
            "points": snapshot.cimri_history,
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def _offer_summary(checks: tuple[ListingResult, ...]) -> dict:
    total = len(checks)
    offers = [check for check in checks if check.outcome == "offer"]
    in_stock = sum(1 for check in offers if check.stock_status == "Stokta Var")
    critical = sum(1 for check in offers if check.stock_status == "Kritik Stok")
    sold_out = sum(1 for check in checks if check.outcome == "sold_out")
    errors = sum(1 for check in checks if check.outcome == "error")
    scarcity = min(1.0, (sold_out + 0.5 * critical) / total) if total else 0.0
    return {
        "total_listings": total,
        "in_stock_count": in_stock,
        "critical_stock_count": critical,
        "sold_out_count": sold_out,
        "error_count": errors,
        "scarcity_ratio": scarcity,
    }


def product_statistics_response(
    data: ProductStatisticsSnapshot, generated_at: datetime
) -> ProductStatisticsResponse:
    snapshot = data.snapshot
    return ProductStatisticsResponse.model_validate(
        {
            "product": snapshot.product,
            "statistics": calculate_statistics(snapshot),
            "platform_low_10d": data.platform_lows_10d,
            "offer_summary": _offer_summary(snapshot.checks),
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def brands_response(
    rows: tuple[ProductSummaryRow, ...], generated_at: datetime
) -> BrandsResponse:
    brands: dict[str, dict] = {}
    for row in rows:
        entry = brands.setdefault(
            row.product.brand, {"products": 0, "prices": [], "storages": set()}
        )
        entry["products"] += 1
        entry["storages"].add(row.product.storage_gb)
        if row.state == "offer":
            entry["prices"].append(row.best_price)
    ordered = sorted(
        brands.items(), key=lambda item: (-item[1]["products"], fold_text(item[0]))
    )
    return BrandsResponse.model_validate(
        {
            "brands": tuple(
                {
                    "brand": brand,
                    "products": entry["products"],
                    "offers": len(entry["prices"]),
                    "min_price": min(entry["prices"], default=None),
                    "max_price": max(entry["prices"], default=None),
                    "storages_gb": tuple(sorted(entry["storages"])),
                }
                for brand, entry in ordered
            ),
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def platforms_response(
    data: PlatformBreakdownSnapshot, generated_at: datetime
) -> PlatformsResponse:
    names = {row.platform: row.platform_name for row in data.platforms}
    offered = {row.platform: row.offered_products for row in data.platforms}
    leaders: Counter[str] = Counter()
    for row in data.summary:
        if row.state == "offer" and row.platform is not None:
            leaders[row.platform] += 1
            names.setdefault(row.platform, row.platform_name or row.platform)
    items = [
        {
            "platform": platform,
            "platform_name": name,
            "leader_products": leaders[platform],
            "offered_products": offered.get(platform, 0),
        }
        for platform, name in names.items()
    ]
    items.sort(
        key=lambda item: (
            -item["leader_products"],
            -item["offered_products"],
            item["platform"],
        )
    )
    return PlatformsResponse.model_validate(
        {"platforms": tuple(items), "generated_at": generated_at, "currency": "TRY"}
    )
