"""API ve yerel istemcinin bağımsız, ortak cevap sözleşmeleri."""

from datetime import date, timedelta, timezone
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import (
    AfterValidator,
    AwareDatetime,
    ConfigDict,
    Field,
    FiniteFloat,
    model_validator,
)

from app.contracts import Contract, OfferURL, Product, Reason, Stock, URL

UTCDateTime = Annotated[
    AwareDatetime, AfterValidator(lambda value: value.astimezone(timezone.utc))
]
Count = Annotated[int, Field(ge=0)]
Price = Annotated[
    int,
    Field(
        gt=0,
        description="TRY kuruş cinsinden tam sayı (ör. 5724900 = 57.249,00 TL)",
    ),
]


class APIModel(Contract):
    model_config = ConfigDict(from_attributes=True)


class ErrorDetail(APIModel):
    code: str = Field(description="Makinece okunabilir kısa hata kodu")
    message: str = Field(description="Kullanıcıya güvenli Türkçe hata açıklaması")


class ErrorResponse(APIModel):
    detail: ErrorDetail


class HealthResponse(APIModel):
    ready: Literal[True] = Field(
        default=True,
        description="Veritabanı, okuma rolü ve şema hazır olduğunda true döner",
    )


class LivenessResponse(APIModel):
    alive: Literal[True] = Field(
        default=True,
        description="API süreci ayakta olduğunda veritabanına gitmeden true döner",
    )


class ForecastResponse(APIModel):
    probability: Annotated[FiniteFloat, Field(ge=0, le=1)]
    model_name: str = Field(min_length=1)
    anchor_day: date
    anchor_at: UTCDateTime
    reference_price_kurus: Price
    target_start: date
    target_end: date
    recorded_at: UTCDateTime
    listing_count: Annotated[int, Field(gt=0)]

    @model_validator(mode="after")
    def valid_period(self):
        if (
            self.target_start != self.anchor_day + timedelta(days=1)
            or self.target_end != self.anchor_day + timedelta(days=7)
            or self.recorded_at < self.anchor_at
            or self.anchor_at.astimezone(ZoneInfo("Europe/Istanbul")).date()
            != self.anchor_day
        ):
            raise ValueError("Tahmin dönemi veya kayıt zamanı tutarsız")
        return self


PredictionReason = Literal[
    "display_closed",
    "display_not_approved",
    "expected_daily_record_missing",
    "history_below_30",
    "recent_missing_over_30_percent",
    "family_not_in_training",
]


class PredictionResponse(APIModel):
    state: Literal["closed", "unavailable", "insufficient_data", "available"]
    reasons: tuple[PredictionReason, ...]
    forecast: ForecastResponse | None
    generated_at: UTCDateTime

    @model_validator(mode="after")
    def valid_state(self):
        allowed = {
            "closed": {"display_closed", "display_not_approved"},
            "unavailable": {"expected_daily_record_missing"},
            "insufficient_data": {
                "history_below_30",
                "recent_missing_over_30_percent",
                "family_not_in_training",
            },
            "available": set(),
        }[self.state]
        if (
            (self.forecast is not None) != (self.state == "available")
            or bool(self.reasons) != (self.state != "available")
            or not set(self.reasons) <= allowed
            or tuple(sorted(set(self.reasons))) != self.reasons
        ):
            raise ValueError("Tahmin durumu, gerekçeleri ve olasılığı tutarsız")
        if self.forecast is not None and (
            self.forecast.anchor_day
            != self.generated_at.astimezone(ZoneInfo("Europe/Istanbul")).date()
            - timedelta(days=1)
            or self.forecast.recorded_at > self.generated_at
        ):
            raise ValueError("Tahmin güncel güne ait değil")
        return self


ShadowPreviewReason = Literal[
    "shadow_record_missing",
    "history_below_30",
    "recent_missing_over_30_percent",
    "family_not_in_training",
]


class ShadowPreviewForecastResponse(ForecastResponse):
    baseline_probability: Annotated[FiniteFloat, Field(ge=0, le=1)] = Field(
        description="Aynı kayıttaki taban oranı (R0) olasılığı"
    )
    baseline_diff: Annotated[FiniteFloat, Field(ge=-1, le=1)] = Field(
        description="Model olasılığı ile taban oranı arasındaki fark"
    )

    @model_validator(mode="after")
    def valid_baseline(self):
        expected = self.probability - self.baseline_probability
        if abs(expected - self.baseline_diff) > 1e-9:
            raise ValueError("Taban oranı farkı olasılıklarla tutarsız")
        return self


class ShadowPreviewResponse(APIModel):
    state: Literal["preview", "insufficient_data", "unavailable"]
    reasons: tuple[ShadowPreviewReason, ...]
    forecast: ShadowPreviewForecastResponse | None
    generated_at: UTCDateTime

    @model_validator(mode="after")
    def valid_state(self):
        allowed = {
            "unavailable": {"shadow_record_missing"},
            "insufficient_data": {
                "history_below_30",
                "recent_missing_over_30_percent",
                "family_not_in_training",
            },
            "preview": set(),
        }[self.state]
        if (
            (self.forecast is not None) != (self.state == "preview")
            or bool(self.reasons) != (self.state != "preview")
            or not set(self.reasons) <= allowed
            or tuple(sorted(set(self.reasons))) != self.reasons
        ):
            raise ValueError("Ön izleme durumu, gerekçeleri ve olasılığı tutarsız")
        if self.forecast is not None and self.forecast.recorded_at > self.generated_at:
            raise ValueError("Ön izleme kaydı istek zamanından sonra")
        return self


class RunResponse(APIModel):
    run_id: int
    trigger: Literal["manual", "scheduled"]
    status: Literal["running", "completed", "interrupted"]
    started_at: UTCDateTime
    finished_at: UTCDateTime | None
    planned_count: Count


class StatusResponse(APIModel):
    running: RunResponse | None
    completed: RunResponse | None


class ListingResponse(APIModel):
    run_id: int
    listing_id: str
    product_id: int
    platform: str
    platform_name: str
    platform_active: bool
    url: URL
    offer_url: OfferURL | None
    color: str
    listing_active: bool
    checked_at: UTCDateTime | None
    outcome: Literal["offer", "sold_out", "error"] | None
    current_price: Price | None
    original_price: Price | None
    seller_name: str | None
    seller_rating: FiniteFloat | None
    seller_rating_scale: FiniteFloat | None
    stock_status: Stock | None
    error_code: str | None


class HistoryResponse(APIModel):
    run_id: int
    product_id: int
    run_started_at: UTCDateTime
    run_finished_at: UTCDateTime
    planned_pages: Count
    answered_pages: Count
    offer_pages: Count
    sold_out_pages: Count
    error_pages: Count
    best_price: Price | None
    best_listing_id: str | None
    best_checked_at: UTCDateTime | None
    last_checked_at: UTCDateTime | None
    previous_run_id: int | None
    previous_best_price: Price | None
    hours_since_previous: FiniteFloat | None
    comparable_with_previous: bool
    planned_listing_ids: tuple[str, ...]
    partial: bool
    unchecked_pages: Count


class MarketResponse(APIModel):
    day: date
    price_kurus: Price | None
    source: Literal["cimri"]
    source_product_id: str
    source_url: URL
    captured_at: UTCDateTime


class IndicatorResponse[T](APIModel):
    value: T | None
    reasons: tuple[Reason, ...]
    period_started_at: UTCDateTime | None
    period_ended_at: UTCDateTime | None
    observations: Count


class VolatilityResponse(IndicatorResponse[FiniteFloat]):
    transitions: Count
    days: Count


class StatisticsResponse(APIModel):
    source_run_id: int | None
    scope_started_at: UTCDateTime | None
    scope_ended_at: UTCDateTime | None
    scope_runs: Count
    planned_listing_ids: tuple[str, ...]
    low_30d: IndicatorResponse[Price]
    high_in_scope: IndicatorResponse[Price]
    volatility_30d: VolatilityResponse


class ProductResponse(APIModel):
    product: Product
    state: Literal["offer", "sold_out", "unverified", "no_history"]
    current: HistoryResponse | None
    checks: tuple[ListingResponse, ...]
    best_offer: ListingResponse | None
    last_successful_offer: ListingResponse | None
    history: tuple[HistoryResponse, ...]
    cimri_history: tuple[MarketResponse, ...]
    statistics: StatisticsResponse
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"
    price_age_seconds: Annotated[FiniteFloat, Field(ge=0)] | None
    is_stale: bool | None


SummaryState = Literal["offer", "sold_out", "unverified", "no_history"]
SummarySort = Literal["price_asc", "price_desc", "drop_pct", "near_low_30d", "name"]


class ProductSummaryItem(APIModel):
    product: Product
    state: SummaryState
    run_id: int | None
    best_price: Price | None
    previous_best_price: Price | None
    price_change_kurus: int | None
    price_change_pct: FiniteFloat | None
    comparable_with_previous: bool
    platform: str | None
    platform_name: str | None
    seller_name: str | None
    stock_status: Stock | None
    checked_at: UTCDateTime | None
    planned_pages: Count
    answered_pages: Count
    error_pages: Count
    partial: bool
    is_stale: bool | None
    low_30d_price: Price | None
    offer_url: OfferURL | None
    url: URL | None


class ProductSummaryResponse(APIModel):
    items: tuple[ProductSummaryItem, ...]
    total_count: Count = Field(description="Filtreden önce bütün etkin ürün sayısı")
    filtered_count: Count = Field(
        description="Filtreden geçen ürün sayısı (sayfalamadan önce)"
    )
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"

    @model_validator(mode="after")
    def consistent_counts(self):
        if not len(self.items) <= self.filtered_count <= self.total_count:
            raise ValueError("Özet sayıları tutarsız")
        return self


class ErrorCodeCount(APIModel):
    code: str = Field(min_length=1)
    count: Count


class RunSummaryItem(APIModel):
    run_id: int
    trigger: Literal["manual", "scheduled"]
    status: Literal["running", "completed", "interrupted"]
    started_at: UTCDateTime
    finished_at: UTCDateTime | None
    duration_seconds: Annotated[FiniteFloat, Field(ge=0)] | None
    planned_count: Count
    offer_count: Count
    sold_out_count: Count
    error_count: Count
    unchecked_count: Count
    error_codes: tuple[ErrorCodeCount, ...]


class RunsResponse(APIModel):
    runs: tuple[RunSummaryItem, ...]
    generated_at: UTCDateTime


class OverviewCounts(APIModel):
    total: Count = Field(description="Etkin ürün sayısı")
    offer: Count
    sold_out: Count
    unverified: Count
    no_history: Count
    stale: Count = Field(description="En ucuz fiyatı 18 saatten eski ürün sayısı")

    @model_validator(mode="after")
    def states_add_up(self):
        states = self.offer + self.sold_out + self.unverified + self.no_history
        if states != self.total or self.stale > self.offer:
            raise ValueError("Durum sayıları toplamı tutmuyor")
        return self


class BrandCount(APIModel):
    brand: str = Field(min_length=1)
    products: Annotated[int, Field(gt=0)]
    offers: Count = Field(description="Bu markada güncel teklifi olan ürün sayısı")


class PlatformLeader(APIModel):
    platform: str = Field(min_length=1)
    platform_name: str = Field(min_length=1)
    products: Annotated[int, Field(gt=0)] = Field(
        description="En ucuz teklifin bu platformda olduğu ürün sayısı"
    )


class OverviewResponse(APIModel):
    counts: OverviewCounts
    brands: tuple[BrandCount, ...]
    platform_leaders: tuple[PlatformLeader, ...]
    top_drops: tuple[ProductSummaryItem, ...] = Field(
        max_length=5,
        description=(
            "Önceki turla karşılaştırılabilir ve fiyatı düşen en çok 5 ürün "
            "(en büyük yüzde düşüş önce)"
        ),
    )
    near_low: tuple[ProductSummaryItem, ...] = Field(
        max_length=5,
        description="En ucuz fiyatı 30 günlük dibine oranla en yakın en çok 5 ürün",
    )
    last_run: RunSummaryItem | None
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"


class CompareResponse(APIModel):
    items: tuple[ProductResponse, ...] = Field(min_length=2, max_length=4)
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"

    @model_validator(mode="after")
    def distinct_products(self):
        keys = [item.product.product_key for item in self.items]
        if len(set(keys)) != len(keys):
            raise ValueError("Karşılaştırmada aynı ürün iki kez olamaz")
        return self


class DeliveryResponse(APIModel):
    mode: Literal["local", "delivery"] = Field(
        description="local: normal kurulum; delivery: Docker teslim kopyası"
    )
    verified: bool = Field(
        description="Teslim kaydı okunup doğrulandıysa true; local modda false"
    )
    database: str | None
    captured_at: UTCDateTime | None = Field(description="Veri aktarım zamanı")
    prepared_at: UTCDateTime | None = Field(description="Kopyanın hazırlanma zamanı")
    code_commit: str | None = Field(default=None, pattern=r"^[0-9a-f]{40}$")
    bundle_sha256_short: str | None = Field(default=None, pattern=r"^[0-9a-f]{12}$")
    generated_at: UTCDateTime

    @model_validator(mode="after")
    def consistent_state(self):
        details = (
            self.database,
            self.captured_at,
            self.prepared_at,
            self.code_commit,
            self.bundle_sha256_short,
        )
        complete = self.mode == "delivery" and self.verified
        if (self.mode == "local" and self.verified) or (
            any(value is None for value in details)
            if complete
            else any(value is not None for value in details)
        ):
            raise ValueError("Teslim durumu ve ayrıntıları tutarsız")
        return self


Milliseconds = Annotated[FiniteFloat, Field(ge=0)]


class EndpointMetrics(APIModel):
    route: str = Field(
        min_length=1, description="Uç şablonu (ör. /api/v1/products/{product_key})"
    )
    method: str = Field(min_length=1)
    count: Count = Field(description="Süreç açılışından beri istek sayısı")
    window_count: Count = Field(description="Süre ölçümüne giren son istek sayısı")
    avg_ms: Milliseconds
    p95_ms: Milliseconds

    @model_validator(mode="after")
    def window_within_count(self):
        if not 1 <= self.window_count <= self.count:
            raise ValueError("Ölçüm penceresi istek sayısıyla tutarsız")
        return self


class MetricsResponse(APIModel):
    started_at: UTCDateTime
    uptime_seconds: Annotated[FiniteFloat, Field(ge=0)]
    total_requests: Count
    status_2xx: Count
    status_3xx: Count
    status_4xx: Count
    status_5xx: Count
    etag_responses: Count = Field(description="ETag taşıyan 200 ve 304 cevapları")
    not_modified: Count = Field(description="Gövdesiz 304 cevapları")
    not_modified_ratio: Annotated[FiniteFloat, Field(ge=0, le=1)] | None
    window_size: Annotated[int, Field(gt=0)]
    endpoints: tuple[EndpointMetrics, ...]
    generated_at: UTCDateTime

    @model_validator(mode="after")
    def consistent_counts(self):
        classes = self.status_2xx + self.status_3xx + self.status_4xx
        if (
            classes + self.status_5xx != self.total_requests
            or sum(item.count for item in self.endpoints) != self.total_requests
            or self.not_modified > self.etag_responses
            or self.not_modified > self.status_3xx
            or (self.not_modified_ratio is None) != (self.etag_responses == 0)
            or any(item.window_count > self.window_size for item in self.endpoints)
        ):
            raise ValueError("Metrik sayıları tutarsız")
        return self


OutlierReason = Literal["hampel_low", "ratio_low"]


class OfferWithOutlierResponse(ListingResponse):
    is_outlier: bool = Field(
        description="Fiyat, aynı kümedeki tekliflere göre aşağı yönlü aykırıysa true"
    )
    outlier_reason: OutlierReason | None = Field(
        description=(
            "hampel_low: 5+ teklifte Hampel/MAD kuralı; ratio_low: 2–4 teklifte "
            "en düşük fiyat ikinciye veya 30 günlük dibe göre fazla düşük"
        )
    )

    @model_validator(mode="after")
    def consistent_flag(self):
        if (self.outlier_reason is not None) != self.is_outlier or (
            self.is_outlier and (self.outcome != "offer" or self.current_price is None)
        ):
            raise ValueError("Aykırılık bayrağı ve gerekçesi tutarsız")
        return self


class ProductOffersResponse(APIModel):
    product: Product
    state: SummaryState
    run_id: int | None = Field(description="Ürünün son toplama turu")
    checked_at: UTCDateTime | None = Field(
        description="Son turda bu ürünün en geç kontrol edildiği zaman"
    )
    best_offer: ListingResponse | None = Field(
        description=(
            "Ürünün son turdaki kayıtlı en ucuz teklifi; platform süzgecinden ve "
            "aykırılık işaretinden bağımsızdır"
        )
    )
    offers: tuple[OfferWithOutlierResponse, ...]
    total_count: Count = Field(
        description=(
            "Platform süzgecinden sonra, aykırılar çıkarılmadan önceki sayfa sayısı"
        )
    )
    outlier_count: Count = Field(
        description=(
            "Tespit edilen aykırı teklif sayısı; include_outliers=false ile "
            "aykırılar listeden çıkarılsa da bu sayı korunur"
        )
    )
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"

    @model_validator(mode="after")
    def consistent_counts(self):
        listed = sum(1 for offer in self.offers if offer.is_outlier)
        with_outliers = len(self.offers) == self.total_count and (
            listed == self.outlier_count
        )
        without_outliers = (
            listed == 0 and len(self.offers) == self.total_count - self.outlier_count
        )
        if self.outlier_count > self.total_count or not (
            with_outliers or without_outliers
        ):
            raise ValueError("Teklif ve aykırı sayıları tutarsız")
        return self


class ProductHistoryResponse(APIModel):
    product: Product
    days: Annotated[int, Field(ge=1, le=366)]
    points: tuple[HistoryResponse, ...] = Field(
        description="Ürünün son turundan geriye istenen gün aralığındaki turlar"
    )
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"


class ProductCimriHistoryResponse(APIModel):
    product: Product
    days: Annotated[int, Field(ge=1, le=366)]
    points: tuple[MarketResponse, ...] = Field(
        description="Son Cimri gününden geriye istenen gün aralığındaki günlük fiyatlar"
    )
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"


class PlatformLow10dResponse(APIModel):
    platform: str = Field(min_length=1)
    platform_name: str = Field(min_length=1)
    low_10d_kurus: Price = Field(
        description="Son 10 günde tamamlanmış turlardaki en düşük teklif fiyatı"
    )
    observations: Annotated[int, Field(gt=0)] = Field(
        description="Pencere içindeki fiyatlı teklif kontrolü sayısı"
    )
    period_started_at: UTCDateTime = Field(
        description=(
            "Pencere içindeki ilk gözlem (pencere ürünün son tamamlanmış "
            "turundan geriye 10 gün)"
        )
    )
    period_ended_at: UTCDateTime = Field(description="Pencere içindeki son gözlem")

    @model_validator(mode="after")
    def ordered_period(self):
        if self.period_started_at > self.period_ended_at:
            raise ValueError("Dönem başlangıcı bitişten sonra")
        return self


class OfferSummaryResponse(APIModel):
    total_listings: Count = Field(description="Son turda planlanan sayfa sayısı")
    in_stock_count: Count = Field(description="Teklifi 'Stokta Var' olan sayfalar")
    critical_stock_count: Count = Field(description="Teklifi 'Kritik Stok' olanlar")
    sold_out_count: Count
    error_count: Count
    scarcity_ratio: Annotated[FiniteFloat, Field(ge=0, le=1)] = Field(
        description=(
            "Kıtlık oranı: min(1, (tükendi + 0,5 × kritik stok) / toplam); "
            "sayfa yoksa 0"
        )
    )

    @model_validator(mode="after")
    def consistent_counts(self):
        counted = (
            self.in_stock_count
            + self.critical_stock_count
            + self.sold_out_count
            + self.error_count
        )
        expected = (
            min(
                1.0,
                (self.sold_out_count + 0.5 * self.critical_stock_count)
                / self.total_listings,
            )
            if self.total_listings
            else 0.0
        )
        if counted > self.total_listings or abs(self.scarcity_ratio - expected) > 1e-9:
            raise ValueError("Teklif özeti sayıları tutarsız")
        return self


class ProductStatisticsResponse(APIModel):
    product: Product
    statistics: StatisticsResponse
    platform_low_10d: tuple[PlatformLow10dResponse, ...] = Field(
        description=(
            "Fiyat Etiketi Yönetmeliği'nin 10 gün kuralına uygun, platform bazlı "
            "son 10 günlük en düşük fiyat"
        )
    )
    offer_summary: OfferSummaryResponse
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"

    @model_validator(mode="after")
    def distinct_platforms(self):
        platforms = [item.platform for item in self.platform_low_10d]
        if len(set(platforms)) != len(platforms):
            raise ValueError("Aynı platform iki kez olamaz")
        return self


class BrandBreakdownItem(APIModel):
    brand: str = Field(min_length=1)
    products: Annotated[int, Field(gt=0)] = Field(description="Etkin ürün sayısı")
    offers: Count = Field(description="Bu markada güncel teklifi olan ürün sayısı")
    min_price: Price | None = Field(description="Markadaki en düşük güncel fiyat")
    max_price: Price | None = Field(
        description="Markadaki ürünlerin en ucuz fiyatlarının en yükseği"
    )
    storages_gb: tuple[int, ...] = Field(
        description="Markadaki depolama kapasiteleri (GB, artan)"
    )

    @model_validator(mode="after")
    def consistent_prices(self):
        if (
            self.offers > self.products
            or (self.min_price is None) != (self.offers == 0)
            or (self.max_price is None) != (self.offers == 0)
            or (
                self.min_price is not None
                and self.max_price is not None
                and self.min_price > self.max_price
            )
            or list(self.storages_gb) != sorted(set(self.storages_gb))
        ):
            raise ValueError("Marka özeti tutarsız")
        return self


class BrandsResponse(APIModel):
    brands: tuple[BrandBreakdownItem, ...] = Field(
        description="Ürün sayısına göre azalan; eşitlikte marka adı sırası"
    )
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"


class PlatformBreakdownItem(APIModel):
    platform: str = Field(min_length=1)
    platform_name: str = Field(min_length=1)
    leader_products: Count = Field(
        description="En ucuz teklifi bu platformda olan etkin ürün sayısı"
    )
    offered_products: Count = Field(
        description="Son turunda bu platformda fiyatlı teklifi olan etkin ürün sayısı"
    )


class PlatformsResponse(APIModel):
    platforms: tuple[PlatformBreakdownItem, ...] = Field(
        description=(
            "Fiyat liderliğine, sonra teklif veren ürün sayısına göre azalan; "
            "eşitlikte platform anahtarı sırası"
        )
    )
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"


# --- Satıcı karar destek sözleşmeleri ---------------------------------------

Kurus = Annotated[int, Field(description="TRY kuruş; negatif olabilir")]
Ratio = Annotated[FiniteFloat, Field(ge=0, le=1)]
SellerStrategy = Literal["fast", "balanced", "margin"]
ConfidenceLevel = Literal["high", "medium", "low"]
SellerShadowState = Literal["preview", "insufficient_data", "unavailable"]
SellerShadowReason = Literal[
    "shadow_record_missing",
    "history_below_30",
    "recent_missing_over_30_percent",
    "family_not_in_training",
    "shadow_read_error",
]
SellerWarningCode = Literal[
    "cost_missing",
    "price_war_below_floor",
    "target_below_floor",
    "high_drop_risk",
    "single_competitor",
    "no_active_competitors",
    "high_scarcity",
    "cross_platform_gap",
    "credit_threshold_40k",
    "ten_day_rule_reference",
    "stale_data",
]


class SellerWarningResponse(APIModel):
    code: SellerWarningCode
    severity: Literal["info", "warning", "critical"]
    message: str = Field(min_length=1, description="Türkçe kısa açıklama")


class SellerTariffResponse(APIModel):
    platform: str | None = Field(
        description="Seçilen platform; verilmezse bütün platformlar birlikte"
    )
    tariff_key: str = Field(
        min_length=1, description="Kullanılan varsayılan tarife (bilinmeyen: default)"
    )
    commission_rate: Annotated[FiniteFloat, Field(ge=0, le=0.5)]
    commission_includes_vat: bool
    effective_commission_rate: Annotated[FiniteFloat, Field(ge=0, le=1)] = Field(
        description="KDV dahil fiyata uygulanan etkin komisyon oranı"
    )
    shipping_inc_vat_kurus: Count
    service_fee_inc_vat_kurus: Count
    is_same_day_ship: bool
    return_risk_rate: Annotated[FiniteFloat, Field(ge=0, le=0.3)]
    min_net_margin: Annotated[FiniteFloat, Field(ge=0, le=0.5)]
    vat_rate: Ratio
    withholding_rate: Ratio = Field(description="E-ticaret stopaj oranı (KDV hariç)")


class SellerEconomicsResponse(APIModel):
    price_kurus: Price
    commission_kurus: Kurus
    shipping_kurus: Count
    service_fee_kurus: Count
    withholding_kurus: Kurus
    net_payout_kurus: Kurus = Field(
        description="Komisyon, kargo, hizmet bedeli ve stopaj sonrası hakediş"
    )
    net_profit_ex_vat_kurus: Kurus | None = Field(
        description="KDV hariç net kâr; maliyet yoksa null"
    )
    net_margin_pct: FiniteFloat | None = Field(
        description=(
            "KDV hariç net kâr / KDV hariç ciro (0,12 = %12); maliyet yoksa null"
        )
    )
    cash_surplus_kurus: Kurus | None = Field(
        description="Hakediş eksi KDV dahil maliyet; maliyet yoksa null"
    )


class SellerBreakevenResponse(APIModel):
    floor_econ_kurus: Price | None = Field(
        description="Ekonomik başabaş (KDV ve iade riski dahil); maliyet yoksa null"
    )
    floor_cash_kurus: Price | None = Field(
        description="Nakit başabaş (stopaj dahil, öneri tabanı); maliyet yoksa null"
    )
    target_economics: SellerEconomicsResponse | None = Field(
        description="Hedef fiyat verildiyse o fiyattaki ekonomi"
    )


class SellerBreakdownResponse(APIModel):
    anchor_kurus: Kurus
    scarcity_premium_kurus: Kurus
    drop_risk_adjustment_kurus: Kurus
    volatility_buffer_kurus: Kurus
    gap_recovery_kurus: Kurus
    positioning_kurus: Kurus
    raw_kurus: Kurus = Field(
        description="Taban/tavan ve yuvarlamadan önceki ham fiyat (en az 1 TL)"
    )

    @model_validator(mode="after")
    def consistent_total(self):
        parts = (
            self.anchor_kurus
            + self.scarcity_premium_kurus
            + self.drop_risk_adjustment_kurus
            + self.volatility_buffer_kurus
            + self.gap_recovery_kurus
            + self.positioning_kurus
        )
        # Ham fiyat 1 TL'nin altına inmez; kırılım bu sınıra kadar toplanır.
        if self.raw_kurus != max(100, parts):
            raise ValueError("Katkı kırılımı ham fiyatla tutarsız")
        return self


class SellerPositionResponse(APIModel):
    price_kurus: Price
    rank: Annotated[int, Field(ge=1)] = Field(
        description="Temiz rakipler arasındaki sıra (1 = en ucuz)"
    )
    total_active_competitors: Count
    cheaper_count: Count
    diff_vs_min_kurus: Kurus | None
    diff_vs_min_pct: FiniteFloat | None = Field(
        description="En ucuz temiz rakibe göre oran (0,02 = %2)"
    )

    @model_validator(mode="after")
    def consistent_rank(self):
        if (
            self.cheaper_count > self.total_active_competitors
            or self.rank != self.cheaper_count + 1
        ):
            raise ValueError("Piyasa konumu tutarsız")
        return self


class SellerBandResponse(APIModel):
    strategy: SellerStrategy
    recommended_price_kurus: Price = Field(description="Sonu *99 TL ile biten öneri")
    diff_vs_target_kurus: Kurus | None
    economics: SellerEconomicsResponse
    breakdown: SellerBreakdownResponse
    position: SellerPositionResponse
    rationale: str = Field(min_length=1)


class SellerBandsResponse(APIModel):
    fast: SellerBandResponse
    balanced: SellerBandResponse
    margin: SellerBandResponse

    @model_validator(mode="after")
    def monotonic(self):
        if not (
            self.fast.strategy == "fast"
            and self.balanced.strategy == "balanced"
            and self.margin.strategy == "margin"
            and self.fast.recommended_price_kurus
            <= self.balanced.recommended_price_kurus
            <= self.margin.recommended_price_kurus
        ):
            raise ValueError("Bantlar hızlı ≤ dengeli ≤ marj sırasında olmalı")
        return self


class SellerMarketSummaryResponse(APIModel):
    platform: str | None
    p1_kurus: Price | None = Field(description="En ucuz temiz teklif")
    p2_kurus: Price | None = Field(description="İkinci en ucuz temiz teklif")
    p_med_kurus: Price | None = Field(description="Temiz tekliflerin medyanı")
    low_30d_kurus: Price | None
    high_30d_kurus: Price | None
    volatility_30d: FiniteFloat | None = Field(
        description="Günlük log değişimlerin standart sapması (yüzde)"
    )
    scarcity_ratio: Ratio
    clean_count: Count = Field(description="Aykırılar dışındaki fiyatlı teklif sayısı")
    outlier_count: Count
    platform_low_10d: tuple[PlatformLow10dResponse, ...]


class SellerConfidenceResponse(APIModel):
    score: Annotated[int, Field(ge=0, le=100)]
    level: ConfidenceLevel
    c_n: Ratio = Field(description="Temiz teklif sayısı bileşeni")
    c_fresh: Ratio = Field(description="Veri tazeliği bileşeni")
    c_disp: Ratio = Field(description="Fiyat dağınıklığı bileşeni")
    c_plat: Ratio = Field(description="Platform çeşitliliği bileşeni")
    c_hist: Ratio = Field(description="Geçmiş uzunluğu bileşeni")


class SellerRiskSignalResponse(APIModel):
    state: SellerShadowState
    reasons: tuple[SellerShadowReason, ...]
    probability: Ratio | None = Field(
        description="Piyasa dibinin 7 günde %5+ düşme olasılığı (gölge ön izleme)"
    )
    baseline_probability: Ratio | None
    baseline_diff: Annotated[FiniteFloat, Field(ge=-1, le=1)] | None
    natural_frequency_out_of_10: Annotated[int, Field(ge=0, le=10)] | None
    natural_frequency_text: str | None
    anchor_day: date | None
    target_start: date | None
    target_end: date | None
    is_shadow_preview: bool = Field(
        description="Olasılık resmî onaylı tahmin değil, gölge ön izlemedir"
    )

    @model_validator(mode="after")
    def consistent_state(self):
        values = (
            self.probability,
            self.baseline_probability,
            self.baseline_diff,
            self.natural_frequency_out_of_10,
            self.natural_frequency_text,
            self.anchor_day,
            self.target_start,
            self.target_end,
        )
        if self.state == "preview":
            if any(value is None for value in values) or self.reasons:
                raise ValueError("Ön izleme olasılığı eksik")
        elif any(value is not None for value in values) or not self.reasons:
            raise ValueError("Ön izleme yokken olasılık verilemez")
        return self


class SellerPricingAdviceResponse(APIModel):
    product: Product
    state: SummaryState
    applied_tariff: SellerTariffResponse
    market_summary: SellerMarketSummaryResponse
    offers: tuple[OfferWithOutlierResponse, ...]
    breakeven: SellerBreakevenResponse
    bands: SellerBandsResponse | None = Field(
        description="Rakip ve geçmiş fiyatı yoksa null"
    )
    recommended_strategy: Literal["balanced"] = "balanced"
    confidence: SellerConfidenceResponse
    risk_signal: SellerRiskSignalResponse
    warnings: tuple[SellerWarningResponse, ...]
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"


class SellerOverviewItem(APIModel):
    product: Product
    state: SummaryState
    market_min_kurus: Price | None = Field(description="En ucuz temiz teklif")
    market_median_kurus: Price | None = Field(description="Temiz tekliflerin medyanı")
    recommended_fast_kurus: Price | None
    recommended_balanced_kurus: Price | None
    recommended_margin_kurus: Price | None
    scarcity_ratio: Ratio
    active_competitor_count: Count
    outlier_count: Count
    drop_probability: Ratio | None = Field(
        description="Gölge ön izleme olasılığı; gösterilemiyorsa null"
    )
    shadow_state: SellerShadowState
    shadow_reasons: tuple[SellerShadowReason, ...]
    natural_frequency_out_of_10: Annotated[int, Field(ge=0, le=10)] | None
    confidence_score: Annotated[int, Field(ge=0, le=100)]
    confidence_level: ConfidenceLevel
    platform_low_10d: Price | None = Field(
        description="Platformlar arasındaki en düşük 10 günlük dip"
    )
    warning_codes: tuple[SellerWarningCode, ...]
    is_stale: bool | None
    checked_at: UTCDateTime | None

    @model_validator(mode="after")
    def consistent_item(self):
        bands = (
            self.recommended_fast_kurus,
            self.recommended_balanced_kurus,
            self.recommended_margin_kurus,
        )
        if (
            (self.drop_probability is not None) != (self.shadow_state == "preview")
            or bool(self.shadow_reasons) != (self.shadow_state != "preview")
            or (self.natural_frequency_out_of_10 is None)
            != (self.drop_probability is None)
            or len({value is None for value in bands}) != 1
            or (
                bands[0] is not None
                and not bands[0] <= bands[1] <= bands[2]  # type: ignore[operator]
            )
        ):
            raise ValueError("Satıcı özet satırı tutarsız")
        return self


class SellerOverviewTotals(APIModel):
    total_products: Count
    ready_advice_count: Count = Field(description="Fiyat bandı üretilebilen ürünler")
    high_drop_risk_count: Count = Field(description="Düşüş olasılığı %50 ve üzeri")
    high_scarcity_count: Count = Field(description="Kıtlık oranı 0,70 ve üzeri")
    stale_count: Count = Field(description="En ucuz fiyatı 18 saatten eski ürünler")


class SellerOverviewResponse(APIModel):
    items: tuple[SellerOverviewItem, ...] = Field(description="Katalog sırasında")
    totals: SellerOverviewTotals
    generated_at: UTCDateTime
    currency: Literal["TRY"] = "TRY"

    @model_validator(mode="after")
    def consistent_totals(self):
        items = self.items
        expected = (
            len(items),
            sum(1 for item in items if item.recommended_balanced_kurus is not None),
            sum(
                1
                for item in items
                if item.drop_probability is not None and item.drop_probability >= 0.5
            ),
            sum(1 for item in items if item.scarcity_ratio >= 0.7),
            sum(1 for item in items if item.is_stale),
        )
        totals = self.totals
        if expected != (
            totals.total_products,
            totals.ready_advice_count,
            totals.high_drop_risk_count,
            totals.high_scarcity_count,
            totals.stale_count,
        ):
            raise ValueError("Satıcı özeti toplamları tutarsız")
        return self
