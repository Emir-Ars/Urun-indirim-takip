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
    SellerOverviewResponse,
    SellerPricingAdviceResponse,
    ShadowPreviewResponse,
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
from app.price_statistics import ProductStatistics, calculate_statistics
from app.seller.pricing import (
    Band,
    Economics,
    MarketInputs,
    PlatformLow,
    PricingAdvice,
    Tariff,
    build_pricing_advice,
    natural_frequency,
    natural_frequency_text,
    resolve_tariff,
)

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


# --- Satıcı karar destek ----------------------------------------------------

SHADOW_READ_ERROR = "shadow_read_error"


@dataclass(frozen=True)
class SellerQuery:
    """Fiyat önerisi isteğinin isteğe bağlı tarife ve satıcı girdileri."""

    platform: str | None = None
    target_price_kurus: int | None = None
    cost_inc_vat_kurus: int | None = None
    shipping_inc_vat_kurus: int | None = None
    service_fee_inc_vat_kurus: int | None = None
    commission_rate: float | None = None
    commission_includes_vat: bool | None = None
    is_same_day_ship: bool = False
    return_risk_rate: float = 0.0
    min_net_margin: float = 0.0
    is_refurbished: bool = False

    def tariff(self) -> Tariff:
        return resolve_tariff(
            self.platform,
            commission_rate=self.commission_rate,
            commission_includes_vat=self.commission_includes_vat,
            shipping_kurus=self.shipping_inc_vat_kurus,
            service_fee_kurus=self.service_fee_inc_vat_kurus,
            is_same_day_ship=self.is_same_day_ship,
            return_risk_rate=self.return_risk_rate,
            min_net_margin=self.min_net_margin,
        )


def _seller_market(
    data: ProductStatisticsSnapshot,
    stats: ProductStatistics,
    generated_at: datetime,
    drop_probability: float | None,
) -> MarketInputs:
    snapshot = data.snapshot
    high = None
    history_days = 0.0
    start, end = stats.scope_started_at, stats.scope_ended_at
    if start is not None and end is not None:
        # İstatistik yalnız kapsam boyunca tepeyi verir; tavan için 30 günlük
        # dip ile aynı pencere (aynı sayfa kümesi, son 30 gün) kullanılır.
        window_start = max(start, end - timedelta(days=30))
        high = max(
            (
                run.best_price
                for run in snapshot.all_history
                if window_start <= run.run_started_at <= end
                and run.best_price is not None
            ),
            default=None,
        )
        history_days = (end - start).total_seconds() / 86400
    checked_at = snapshot.best_offer.checked_at if snapshot.best_offer else None
    # Veri yaşı tam saate indirilir: güven skoru her saniye değişmez ve aynı
    # veri saat içinde aynı ETag'i üretir (304 ile yeniden doğrulanabilir).
    age_hours = (
        float(max(0, int((generated_at - checked_at).total_seconds() // 3600)))
        if checked_at is not None
        else None
    )
    return MarketInputs(
        offers=snapshot.checks,
        low_30d_kurus=stats.low_30d.value,
        high_30d_kurus=high,
        volatility_30d=stats.volatility_30d.value,
        history_days=history_days,
        price_age_hours=age_hours,
        platform_lows_10d=tuple(
            PlatformLow(low.platform, low.low_10d_kurus)
            for low in data.platform_lows_10d
        ),
        drop_probability=drop_probability,
    )


def _risk_signal(preview: ShadowPreviewResponse | None) -> dict:
    """Gölge ön izlemeyi satıcı risk sinyaline çevirir; okunamazsa güvenli düşer."""
    empty = {
        "probability": None,
        "baseline_probability": None,
        "baseline_diff": None,
        "natural_frequency_out_of_10": None,
        "natural_frequency_text": None,
        "anchor_day": None,
        "target_start": None,
        "target_end": None,
        "is_shadow_preview": True,
    }
    if preview is None:
        return {**empty, "state": "unavailable", "reasons": (SHADOW_READ_ERROR,)}
    forecast = preview.forecast
    if forecast is None:
        return {**empty, "state": preview.state, "reasons": preview.reasons}
    probability = forecast.probability
    return {
        "state": "preview",
        "reasons": (),
        "probability": probability,
        "baseline_probability": forecast.baseline_probability,
        "baseline_diff": forecast.baseline_diff,
        "natural_frequency_out_of_10": natural_frequency(probability),
        "natural_frequency_text": natural_frequency_text(probability),
        "anchor_day": forecast.anchor_day,
        "target_start": forecast.target_start,
        "target_end": forecast.target_end,
        "is_shadow_preview": True,
    }


def seller_advice(
    data: ProductStatisticsSnapshot,
    preview: ShadowPreviewResponse | None,
    generated_at: datetime,
    query: SellerQuery,
) -> tuple[PricingAdvice, dict]:
    signal = _risk_signal(preview)
    stats = calculate_statistics(data.snapshot)
    market = _seller_market(data, stats, generated_at, signal["probability"])
    advice = build_pricing_advice(
        market,
        query.tariff(),
        cost_kurus=query.cost_inc_vat_kurus,
        target_price_kurus=query.target_price_kurus,
        is_refurbished=query.is_refurbished,
    )
    return advice, signal


def seller_overview_response(
    rows: tuple[ProductStatisticsSnapshot, ...],
    previews: dict[int, ShadowPreviewResponse] | None,
    generated_at: datetime,
) -> SellerOverviewResponse:
    """Bütün etkin ürünler için varsayılan tarifeyle, maliyetsiz satıcı özeti.

    `previews` None ise gölge kayıtları okunamamıştır; olasılıklar boş kalır
    ve uç yine 200 döner.
    """
    items = []
    for data in rows:
        snapshot = data.snapshot
        preview = (
            previews.get(snapshot.product.product_id) if previews is not None else None
        )
        advice, signal = seller_advice(data, preview, generated_at, SellerQuery())
        summary = advice.summary
        bands = advice.bands
        checked_at = snapshot.best_offer.checked_at if snapshot.best_offer else None
        age = generated_at - checked_at if checked_at is not None else None
        lows = [low.low_10d_kurus for low in data.platform_lows_10d]
        items.append(
            {
                "product": snapshot.product,
                "state": snapshot.state,
                "market_min_kurus": summary.p1,
                "market_median_kurus": (
                    round(summary.p_med) if summary.p_med is not None else None
                ),
                **{
                    f"recommended_{strategy}_kurus": (
                        bands[strategy].recommended_price_kurus if bands else None
                    )
                    for strategy in ("fast", "balanced", "margin")
                },
                "scarcity_ratio": summary.scarcity_ratio,
                "active_competitor_count": summary.clean_count,
                "outlier_count": summary.outlier_count,
                "drop_probability": signal["probability"],
                "shadow_state": signal["state"],
                "shadow_reasons": signal["reasons"],
                "natural_frequency_out_of_10": signal["natural_frequency_out_of_10"],
                "confidence_score": advice.confidence.score,
                "confidence_level": advice.confidence.level,
                "platform_low_10d": min(lows, default=None),
                "warning_codes": advice.warning_codes,
                "is_stale": age >= STALE_AFTER if age is not None else None,
                "checked_at": checked_at,
            }
        )
    totals = {
        "total_products": len(items),
        "ready_advice_count": sum(
            1 for item in items if item["recommended_balanced_kurus"] is not None
        ),
        "high_drop_risk_count": sum(
            1
            for item in items
            if item["drop_probability"] is not None and item["drop_probability"] >= 0.5
        ),
        "high_scarcity_count": sum(
            1 for item in items if item["scarcity_ratio"] >= 0.7
        ),
        "stale_count": sum(1 for item in items if item["is_stale"]),
    }
    return SellerOverviewResponse.model_validate(
        {
            "items": tuple(items),
            "totals": totals,
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )


def _economics(value: Economics) -> dict:
    return {
        "price_kurus": value.price_kurus,
        "commission_kurus": value.commission_kurus,
        "shipping_kurus": value.shipping_kurus,
        "service_fee_kurus": value.service_fee_kurus,
        "withholding_kurus": value.withholding_kurus,
        "net_payout_kurus": value.net_payout_kurus,
        "net_profit_ex_vat_kurus": value.net_profit_ex_vat_kurus,
        "net_margin_pct": value.net_margin_pct,
        "cash_surplus_kurus": value.cash_surplus_kurus,
    }


def _band(band: Band) -> dict:
    breakdown = band.breakdown
    position = band.position
    return {
        "strategy": band.strategy,
        "recommended_price_kurus": band.recommended_price_kurus,
        "diff_vs_target_kurus": band.diff_vs_target_kurus,
        "economics": _economics(band.economics),
        "breakdown": {
            "anchor_kurus": breakdown.anchor_kurus,
            "scarcity_premium_kurus": breakdown.scarcity_premium_kurus,
            "drop_risk_adjustment_kurus": breakdown.drop_risk_adjustment_kurus,
            "volatility_buffer_kurus": breakdown.volatility_buffer_kurus,
            "gap_recovery_kurus": breakdown.gap_recovery_kurus,
            "positioning_kurus": breakdown.positioning_kurus,
            "raw_kurus": breakdown.raw_kurus,
        },
        "position": {
            "price_kurus": position.price_kurus,
            "rank": position.rank,
            "total_active_competitors": position.total_active_competitors,
            "cheaper_count": position.cheaper_count,
            "diff_vs_min_kurus": position.diff_vs_min_kurus,
            "diff_vs_min_pct": position.diff_vs_min_pct,
        },
        "rationale": band.rationale,
    }


def seller_pricing_advice_response(
    data: ProductStatisticsSnapshot,
    preview: ShadowPreviewResponse | None,
    generated_at: datetime,
    query: SellerQuery,
) -> SellerPricingAdviceResponse:
    """Tek ürünün çift başabaş, üç bant ve risk sinyali cevabı.

    Geçersiz tarife veya satıcı girdisi `ValueError` fırlatır (422).
    """
    advice, signal = seller_advice(data, preview, generated_at, query)
    tariff = advice.tariff
    summary = advice.summary
    snapshot = data.snapshot
    offers = []
    for check in summary.offers:
        flag = summary.flags.get(check.listing_id, NOT_OUTLIER)
        offers.append(
            {
                **_listing_fields(check),
                "is_outlier": flag.is_outlier,
                "outlier_reason": flag.outlier_reason,
            }
        )
    bands = advice.bands
    return SellerPricingAdviceResponse.model_validate(
        {
            "product": snapshot.product,
            "state": snapshot.state,
            "applied_tariff": {
                "platform": tariff.platform,
                "tariff_key": tariff.tariff_key,
                "commission_rate": tariff.commission_rate,
                "commission_includes_vat": tariff.commission_includes_vat,
                "effective_commission_rate": tariff.effective_commission_rate,
                "shipping_inc_vat_kurus": tariff.shipping_kurus,
                "service_fee_inc_vat_kurus": tariff.service_fee_kurus,
                "is_same_day_ship": tariff.is_same_day_ship,
                "return_risk_rate": tariff.return_risk_rate,
                "min_net_margin": tariff.min_net_margin,
                "vat_rate": tariff.vat_rate,
                "withholding_rate": tariff.withholding_rate,
            },
            "market_summary": {
                "platform": summary.platform,
                "p1_kurus": summary.p1,
                "p2_kurus": summary.p2,
                "p_med_kurus": (
                    round(summary.p_med) if summary.p_med is not None else None
                ),
                "low_30d_kurus": summary.low_30d_kurus,
                "high_30d_kurus": summary.high_30d_kurus,
                "volatility_30d": summary.volatility_30d,
                "scarcity_ratio": summary.scarcity_ratio,
                "clean_count": summary.clean_count,
                "outlier_count": summary.outlier_count,
                "platform_low_10d": tuple(
                    low
                    for low in data.platform_lows_10d
                    if query.platform is None or low.platform == query.platform
                ),
            },
            "offers": tuple(offers),
            "breakeven": {
                "floor_econ_kurus": advice.breakeven.floor_econ_kurus,
                "floor_cash_kurus": advice.breakeven.floor_cash_kurus,
                "target_economics": (
                    _economics(advice.target_economics)
                    if advice.target_economics is not None
                    else None
                ),
            },
            "bands": (
                {strategy: _band(band) for strategy, band in bands.items()}
                if bands
                else None
            ),
            "recommended_strategy": advice.recommended_strategy,
            "confidence": {
                "score": advice.confidence.score,
                "level": advice.confidence.level,
                "c_n": advice.confidence.c_n,
                "c_fresh": advice.confidence.c_fresh,
                "c_disp": advice.confidence.c_disp,
                "c_plat": advice.confidence.c_plat,
                "c_hist": advice.confidence.c_hist,
            },
            "risk_signal": signal,
            "warnings": tuple(
                {"code": item.code, "severity": item.severity, "message": item.message}
                for item in advice.warnings
            ),
            "generated_at": generated_at,
            "currency": "TRY",
        }
    )
