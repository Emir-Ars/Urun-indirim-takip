"""Satıcı fiyat önerisi ve 2026 Türkiye pazaryeri çift başabaş hesabı.

Saf ve deterministiktir: veritabanına, diske, ağa veya model dosyasına
dokunmaz; sayısal kütüphane yüklemez. Bütün parasal tutarlar TRY kuruş tam
sayıdır, oranlar 0..1 aralığında `float`'tır.

Hesap üç parçadan oluşur:

1. Tarife ve başabaş: komisyon (KDV dahil ya da hariç), kargo, hizmet bedeli,
   iade riski ve %1 e-ticaret stopajıyla ekonomik ve nakit hakediş tabanı.
2. Piyasa özeti: son turun teklifleri `detect_offer_outliers` ile platform
   başına temizlenir; temiz tekliflerden p1, p2 ve medyan, kıtlık ve 30
   günlük oynaklık çıkarılır.
3. Üç strateji bandı (`fast`, `balanced`, `margin`): çapa fiyatı ve kuruş
   katkı kırılımı, piyasa tavanı, nakit tabanı, psikolojik *99 TL yuvarlama
   ve en ucuz rakiple birebir eşitleme yasağı.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import math
from statistics import mean, median, pstdev
from typing import Literal, Protocol

from app.api.outliers import NOT_OUTLIER, OutlierFlag, detect_offer_outliers

VAT_RATE = 0.20
WITHHOLDING_RATE = 0.01
MIN_CASH_DENOMINATOR = 0.05

# Fiyatın en ucuz temiz rakibe bu kadar yakın olması birebir eşitleme sayılır.
BUYBOX_GAP_KURUS = 1000
STALE_HOURS = 18
HIGH_DROP_PROBABILITY = 0.50
HIGH_SCARCITY = 0.70
CROSS_PLATFORM_GAP = 0.03
CREDIT_LOWER_KURUS = 4_000_000
CREDIT_UPPER_KURUS = 4_160_000
CREDIT_TARGET_KURUS = 3_999_900

Strategy = Literal["fast", "balanced", "margin"]
STRATEGIES: tuple[Strategy, ...] = ("fast", "balanced", "margin")
RECOMMENDED_STRATEGY: Strategy = "balanced"
Severity = Literal["info", "warning", "critical"]
ConfidenceLevel = Literal["high", "medium", "low"]


# --- Tarife ve çift başabaş -------------------------------------------------


@dataclass(frozen=True)
class TariffDefaults:
    commission_rate: float
    commission_includes_vat: bool
    shipping_kurus: int
    service_fee_kurus: int
    same_day_service_fee_kurus: int | None = None


DEFAULT_TARIFF_KEY = "default"
PLATFORM_TARIFFS: dict[str, TariffDefaults] = {
    "trendyol": TariffDefaults(0.07, True, 9834, 1319, same_day_service_fee_kurus=599),
    "hepsiburada": TariffDefaults(0.07, True, 9834, 1140),
    DEFAULT_TARIFF_KEY: TariffDefaults(0.07, True, 9834, 1200),
}


@dataclass(frozen=True)
class Tariff:
    """Hesapta kullanılan, varsayılanlarla isteğin birleştiği tarife."""

    platform: str | None
    tariff_key: str
    commission_rate: float
    commission_includes_vat: bool
    shipping_kurus: int
    service_fee_kurus: int
    is_same_day_ship: bool
    return_risk_rate: float
    min_net_margin: float
    vat_rate: float = VAT_RATE
    withholding_rate: float = WITHHOLDING_RATE

    @property
    def effective_commission_rate(self) -> float:
        """KDV dahil komisyon oranı (`r_eff`)."""
        if self.commission_includes_vat:
            return self.commission_rate
        return self.commission_rate * (1.0 + self.vat_rate)

    @property
    def economic_denominator(self) -> float:
        return 1.0 - self.effective_commission_rate - self.min_net_margin

    @property
    def cash_denominator(self) -> float:
        # Stopaj KDV hariç tutar üzerinden kesilir; fiyat cinsinden payı
        # WITHHOLDING_RATE / (1 + KDV) olur.
        return (
            1.0
            - self.effective_commission_rate
            - self.withholding_rate / (1.0 + self.vat_rate)
            - self.min_net_margin
        )

    @property
    def risk_weighted_logistics_kurus(self) -> int:
        """İade riskiyle ağırlıklı kargo + hizmet bedeli (kuruş)."""
        return round(
            (1.0 + self.return_risk_rate)
            * (self.shipping_kurus + self.service_fee_kurus)
        )


def resolve_tariff(
    platform: str | None = None,
    *,
    commission_rate: float | None = None,
    commission_includes_vat: bool | None = None,
    shipping_kurus: int | None = None,
    service_fee_kurus: int | None = None,
    is_same_day_ship: bool = False,
    return_risk_rate: float = 0.0,
    min_net_margin: float = 0.0,
) -> Tariff:
    """Platform varsayılanını isteğin verdiği alanlarla tek tek geçersiz kılar.

    Aynı gün kargo indirimi yalnız tarifesinde tanımlı olan platformda (bugün
    Trendyol) hizmet bedelini değiştirir. Tarife, nakit paydası güvenlik
    sınırının altındaysa `ValueError` fırlatır.
    """
    key = platform if platform in PLATFORM_TARIFFS else DEFAULT_TARIFF_KEY
    defaults = PLATFORM_TARIFFS[key]
    if service_fee_kurus is None:
        service_fee_kurus = defaults.service_fee_kurus
        if is_same_day_ship and defaults.same_day_service_fee_kurus is not None:
            service_fee_kurus = defaults.same_day_service_fee_kurus
    tariff = Tariff(
        platform=platform,
        tariff_key=key,
        commission_rate=(
            defaults.commission_rate if commission_rate is None else commission_rate
        ),
        commission_includes_vat=(
            defaults.commission_includes_vat
            if commission_includes_vat is None
            else commission_includes_vat
        ),
        shipping_kurus=(
            defaults.shipping_kurus if shipping_kurus is None else shipping_kurus
        ),
        service_fee_kurus=service_fee_kurus,
        is_same_day_ship=is_same_day_ship,
        return_risk_rate=return_risk_rate,
        min_net_margin=min_net_margin,
    )
    validate_tariff(tariff)
    return tariff


def validate_tariff(tariff: Tariff) -> None:
    for name in ("commission_rate", "return_risk_rate", "min_net_margin"):
        value = getattr(tariff, name)
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{name} sıfır veya pozitif sonlu bir oran olmalı")
    for name in ("shipping_kurus", "service_fee_kurus"):
        value = getattr(tariff, name)
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} sıfır veya pozitif bir tam sayı olmalı")
    if tariff.cash_denominator <= MIN_CASH_DENOMINATOR:
        raise ValueError(
            "Komisyon, stopaj ve hedef marj toplamı fiyatın %95'ini aşıyor; "
            "başabaş fiyatı hesaplanamaz"
        )


@dataclass(frozen=True)
class Breakeven:
    floor_econ_kurus: int | None
    floor_cash_kurus: int | None


def breakeven_floors(cost_kurus: int | None, tariff: Tariff) -> Breakeven:
    """Ekonomik (KDV dahil marj) ve nakit hakediş (stopaj dahil) tabanı."""
    validate_tariff(tariff)
    if cost_kurus is None:
        return Breakeven(None, None)
    fixed_costs = cost_kurus + tariff.risk_weighted_logistics_kurus
    return Breakeven(
        floor_econ_kurus=math.ceil(fixed_costs / tariff.economic_denominator),
        floor_cash_kurus=math.ceil(fixed_costs / tariff.cash_denominator),
    )


@dataclass(frozen=True)
class Economics:
    price_kurus: int
    commission_kurus: int
    shipping_kurus: int
    service_fee_kurus: int
    withholding_kurus: int
    net_payout_kurus: int
    net_profit_ex_vat_kurus: int | None
    net_margin_pct: float | None
    cash_surplus_kurus: int | None


def calculate_economics(
    price_kurus: int, cost_kurus: int | None, tariff: Tariff
) -> Economics:
    """Verilen satış fiyatında hakediş, KDV hariç kâr, marj ve nakit fazlası."""
    if type(price_kurus) is not int or price_kurus <= 0:
        raise ValueError("price_kurus pozitif bir tam sayı olmalı")
    vat = 1.0 + tariff.vat_rate
    r_eff = tariff.effective_commission_rate
    commission = round(price_kurus * r_eff)
    withholding = round((price_kurus / vat) * tariff.withholding_rate)
    net_payout = (
        price_kurus
        - commission
        - tariff.shipping_kurus
        - tariff.service_fee_kurus
        - withholding
    )
    if cost_kurus is None:
        profit = margin = surplus = None
    else:
        revenue_ex_vat = price_kurus / vat
        cost_ex_vat = cost_kurus / vat
        ops_ex_vat = (
            (1.0 + tariff.return_risk_rate)
            * (tariff.shipping_kurus + tariff.service_fee_kurus)
            + price_kurus * r_eff
        ) / vat
        profit = round(revenue_ex_vat - cost_ex_vat - ops_ex_vat)
        margin = profit / revenue_ex_vat
        surplus = net_payout - cost_kurus
    return Economics(
        price_kurus=price_kurus,
        commission_kurus=commission,
        shipping_kurus=tariff.shipping_kurus,
        service_fee_kurus=tariff.service_fee_kurus,
        withholding_kurus=withholding,
        net_payout_kurus=net_payout,
        net_profit_ex_vat_kurus=profit,
        net_margin_pct=margin,
        cash_surplus_kurus=surplus,
    )


# --- Piyasa girdisi ve özeti ------------------------------------------------


class OfferLike(Protocol):
    listing_id: str
    platform: str
    outcome: str | None
    current_price: int | None
    stock_status: str | None


@dataclass(frozen=True)
class PlatformLow:
    platform: str
    low_10d_kurus: int


@dataclass(frozen=True)
class MarketInputs:
    """Bir ürünün son tur teklifleri ve geçmişten türetilen göstergeler."""

    offers: tuple[OfferLike, ...]
    low_30d_kurus: int | None = None
    high_30d_kurus: int | None = None
    volatility_30d: float | None = None
    history_days: float = 0.0
    price_age_hours: float | None = None
    platform_lows_10d: tuple[PlatformLow, ...] = ()
    drop_probability: float | None = None


def _priced(offer: OfferLike) -> bool:
    return offer.outcome == "offer" and offer.current_price is not None


def offer_outlier_flags(
    offers: Iterable[OfferLike], low_30d_kurus: int | None
) -> dict[str, OutlierFlag]:
    """Her platformun tekliflerini kendi kümesinde temizler (`/offers` ile aynı)."""
    offers = tuple(offers)
    flags: dict[str, OutlierFlag] = {}
    for platform in sorted({offer.platform for offer in offers}):
        group = tuple(offer for offer in offers if offer.platform == platform)
        for offer, flag in zip(
            group, detect_offer_outliers(group, low_30d_kurus=low_30d_kurus)
        ):
            flags[offer.listing_id] = flag
    return flags


def clean_prices(
    offers: Iterable[OfferLike], flags: dict[str, OutlierFlag]
) -> tuple[int, ...]:
    return tuple(
        sorted(
            offer.current_price
            for offer in offers
            if _priced(offer)
            and not flags.get(offer.listing_id, NOT_OUTLIER).is_outlier
        )
    )


def scarcity_ratio(offers: Sequence[OfferLike]) -> float:
    """`min(1, (tükendi + 0,5 × kritik stok) / toplam)`; sayfa yoksa 0."""
    total = len(offers)
    if not total:
        return 0.0
    sold_out = sum(1 for offer in offers if offer.outcome == "sold_out")
    critical = sum(
        1
        for offer in offers
        if offer.outcome == "offer" and offer.stock_status == "Kritik Stok"
    )
    return min(1.0, (sold_out + 0.5 * critical) / total)


@dataclass(frozen=True)
class MarketSummary:
    platform: str | None
    offers: tuple[OfferLike, ...]
    flags: dict[str, OutlierFlag]
    clean: tuple[int, ...]
    p1: int | None
    p2: int | None
    p_med: float | None
    low_30d_kurus: int | None
    high_30d_kurus: int | None
    volatility_30d: float | None
    sigma_30d: float
    scarcity_ratio: float
    outlier_count: int
    platform_cheapest: dict[str, int]
    platform_lows_10d: tuple[PlatformLow, ...]

    @property
    def clean_count(self) -> int:
        return len(self.clean)


def summarize_market(
    market: MarketInputs, platform: str | None = None
) -> MarketSummary:
    """Seçili platformun (yoksa bütün platformların) temiz piyasa özeti."""
    all_flags = offer_outlier_flags(market.offers, market.low_30d_kurus)
    offers = tuple(
        offer
        for offer in market.offers
        if platform is None or offer.platform == platform
    )
    flags = {offer.listing_id: all_flags[offer.listing_id] for offer in offers}
    clean = clean_prices(offers, flags)
    p1 = clean[0] if clean else None
    p2 = clean[1] if len(clean) >= 2 else p1
    p_med = float(median(clean)) if clean else None
    platform_cheapest: dict[str, int] = {}
    for key in sorted({offer.platform for offer in market.offers}):
        prices = clean_prices(
            (offer for offer in market.offers if offer.platform == key), all_flags
        )
        if prices:
            platform_cheapest[key] = prices[0]
    return MarketSummary(
        platform=platform,
        offers=offers,
        flags=flags,
        clean=clean,
        p1=p1,
        p2=p2,
        p_med=p_med,
        low_30d_kurus=market.low_30d_kurus,
        high_30d_kurus=market.high_30d_kurus,
        volatility_30d=market.volatility_30d,
        sigma_30d=(
            market.volatility_30d / 100.0 if market.volatility_30d is not None else 0.0
        ),
        scarcity_ratio=scarcity_ratio(offers),
        outlier_count=sum(1 for flag in flags.values() if flag.is_outlier),
        platform_cheapest=platform_cheapest,
        platform_lows_10d=tuple(
            low
            for low in market.platform_lows_10d
            if platform is None or low.platform == platform
        ),
    )


# --- Strateji bantları ------------------------------------------------------


@dataclass(frozen=True)
class StrategyCoefficients:
    w1: float
    w2: float
    w3: float
    delta_sc: float
    lambda_risk: float
    kappa_vol: float
    delta_pos: float
    undercut_kurus: int


COEFFICIENTS: dict[Strategy, StrategyCoefficients] = {
    "fast": StrategyCoefficients(0.70, 0.20, 0.10, 0.020, 0.60, 0.30, -0.004, 1000),
    "balanced": StrategyCoefficients(0.45, 0.30, 0.25, 0.030, 0.45, 0.15, 0.000, 0),
    "margin": StrategyCoefficients(0.20, 0.30, 0.50, 0.045, 0.20, 0.00, 0.012, 0),
}
SINGLE_COMPETITOR_WEIGHT = 0.60
GAP_RECOVERY_SHARE = 0.25
GAP_MIN_RATIO = 0.015
DROP_RISK_SCALE = 0.05


@dataclass(frozen=True)
class ContributionBreakdown:
    anchor_kurus: int
    scarcity_premium_kurus: int
    drop_risk_adjustment_kurus: int
    volatility_buffer_kurus: int
    gap_recovery_kurus: int
    positioning_kurus: int
    raw_kurus: int


@dataclass(frozen=True)
class MarketPosition:
    price_kurus: int
    rank: int
    total_active_competitors: int
    cheaper_count: int
    diff_vs_min_kurus: int | None
    diff_vs_min_pct: float | None


@dataclass(frozen=True)
class Band:
    strategy: Strategy
    recommended_price_kurus: int
    diff_vs_target_kurus: int | None
    economics: Economics
    breakdown: ContributionBreakdown
    position: MarketPosition
    rationale: str


def anchor_price(summary: MarketSummary, strategy: Strategy) -> float | None:
    """Çapa fiyat; temiz rakip yoksa geçmiş referansa düşülür (bkz. `_history_ref`)."""
    c = COEFFICIENTS[strategy]
    n = summary.clean_count
    if n == 0:
        return None
    if n == 1:
        hist_ref = summary.low_30d_kurus or summary.p1
        return (
            SINGLE_COMPETITOR_WEIGHT * summary.p1
            + (1.0 - SINGLE_COMPETITOR_WEIGHT) * hist_ref
        )
    return c.w1 * summary.p1 + c.w2 * summary.p2 + c.w3 * summary.p_med


def _history_ref(summary: MarketSummary, target_price_kurus: int | None) -> int | None:
    # Temiz rakip yokken sırayla 30 günlük dip, 30 günlük tepe ve satıcının
    # hedef fiyatı çapa olur; hiçbiri yoksa öneri üretilmez.
    for value in (summary.low_30d_kurus, summary.high_30d_kurus, target_price_kurus):
        if value is not None:
            return value
    return None


def contribution_breakdown(
    p_anchor: float,
    strategy: Strategy,
    summary: MarketSummary,
    drop_probability: float | None,
) -> ContributionBreakdown:
    c = COEFFICIENTS[strategy]
    p_drop = drop_probability if drop_probability is not None else 0.0
    anchor = round(p_anchor)
    scarcity = round(p_anchor * c.delta_sc * summary.scarcity_ratio)
    drop = -round(p_anchor * c.lambda_risk * (p_drop * DROP_RISK_SCALE))
    volatility = -round(p_anchor * c.kappa_vol * summary.sigma_30d)
    gap = 0
    if (
        strategy in ("balanced", "margin")
        and summary.clean_count >= 2
        and (summary.p2 - summary.p1) > GAP_MIN_RATIO * summary.p1
    ):
        gap = round(GAP_RECOVERY_SHARE * (summary.p2 - summary.p1))
    positioning = round(p_anchor * c.delta_pos) - c.undercut_kurus
    raw = max(100, anchor + scarcity + drop + volatility + gap + positioning)
    return ContributionBreakdown(
        anchor_kurus=anchor,
        scarcity_premium_kurus=scarcity,
        drop_risk_adjustment_kurus=drop,
        volatility_buffer_kurus=volatility,
        gap_recovery_kurus=gap,
        positioning_kurus=positioning,
        raw_kurus=raw,
    )


def market_cap(summary: MarketSummary, p_med: float) -> int:
    """Piyasa tavanı; kıtlıkta medyan sınırı kalkar, 30 günlük tepe %5 aşılabilir."""
    high = summary.high_30d_kurus
    if high is None:
        return round(1.08 * p_med)
    if summary.scarcity_ratio >= HIGH_SCARCITY:
        return round(1.05 * high)
    return min(round(1.02 * high), round(1.08 * p_med))


def _next_99_at_or_above(value: int) -> int:
    candidate = (value // 10000) * 10000 + 9900
    return candidate if candidate >= value else candidate + 10000


def psychological_price(clamped: int, p_cap: int | None, p_floor: int | None) -> int:
    """Fiyatı *99 TL sonuna yuvarlar; tavanı aşmaz, tabanın altına inmez.

    Kalan 10 TL veya azsa bir önceki *99'a iner, değilse aynı yüzlüğün
    *99'una çıkar; yukarı yuvarlama tavanı aşarsa yine aşağı iner. Taban
    baskındır: tabanın altına düşülürse tabanın üstündeki ilk *99 TL, o da
    tavanı aşarsa tabanın bir üst tam TL'si kullanılır.
    """
    base = (clamped // 10000) * 10000
    down, up = base - 100, base + 9900
    if clamped % 10000 <= 1000 or (p_cap is not None and up > p_cap):
        rounded = down
    else:
        rounded = up
    if rounded < 100:
        rounded = _next_99_at_or_above(max(clamped, 100))
    if p_floor is not None and rounded < p_floor:
        rounded = _next_99_at_or_above(p_floor)
        if p_cap is not None and rounded > max(p_cap, p_floor):
            rounded = math.ceil(p_floor / 100) * 100
    return rounded


def avoid_buybox_match(
    price: int, strategy: Strategy, p1: int | None, p_floor: int | None
) -> int:
    """En ucuz temiz rakiple 10 TL'den yakın fiyatı birebir eşitleme saymaz."""
    if p1 is None or abs(price - p1) >= BUYBOX_GAP_KURUS:
        return price
    if strategy == "fast":
        below = p1 - BUYBOX_GAP_KURUS
        if below >= 100 and (p_floor is None or below >= p_floor):
            return below
        above = p1 + BUYBOX_GAP_KURUS
        return max(p_floor, above) if p_floor is not None else above
    return p1 + BUYBOX_GAP_KURUS


def market_position(price_kurus: int, summary: MarketSummary) -> MarketPosition:
    cheaper = sum(1 for value in summary.clean if value < price_kurus)
    p1 = summary.p1
    return MarketPosition(
        price_kurus=price_kurus,
        rank=cheaper + 1,
        total_active_competitors=summary.clean_count,
        cheaper_count=cheaper,
        diff_vs_min_kurus=price_kurus - p1 if p1 is not None else None,
        diff_vs_min_pct=(price_kurus - p1) / p1 if p1 is not None else None,
    )


_STRATEGY_TEXT: dict[Strategy, str] = {
    "fast": "Hızlı satış: en ucuz rakiplere yakın, satış hızını öne alan fiyat.",
    "balanced": "Dengeli: rakip fiyatları, kıtlık ve düşüş riskini birlikte tartar.",
    "margin": "Marj: piyasa medyanına yaslanıp kâr payını korur.",
}


def _rationale(
    strategy: Strategy,
    raw: int,
    clamped: int,
    p_cap: int,
    p_floor: int | None,
    buybox_moved: bool,
) -> str:
    parts = [_STRATEGY_TEXT[strategy]]
    if p_floor is not None and clamped == p_floor and raw < p_floor:
        parts.append("Nakit başabaş tabanına yükseltildi.")
    elif raw > p_cap:
        parts.append("Piyasa tavanıyla sınırlandı.")
    if buybox_moved:
        parts.append("En ucuz rakiple birebir eşitlenmemek için 10 TL kaydırıldı.")
    return " ".join(parts)


# --- Güven, uyarı ve doğal sıklık -------------------------------------------


@dataclass(frozen=True)
class Confidence:
    score: int
    level: ConfidenceLevel
    c_n: float
    c_fresh: float
    c_disp: float
    c_plat: float
    c_hist: float


def confidence(
    clean: Sequence[int],
    price_age_hours: float | None,
    active_platforms: int,
    history_days: float,
) -> Confidence:
    n = len(clean)
    c_n = min(1.0, math.log(1 + n) / math.log(9))
    c_fresh = (
        math.exp(-max(0.0, price_age_hours) / 24.0)
        if price_age_hours is not None
        else 0.0
    )
    if n < 2:
        c_disp = 0.2
    else:
        cv = pstdev(clean) / mean(clean)
        c_disp = max(0.2, min(1.0, 1.0 - cv / 0.15))
    c_plat = 1.0 if active_platforms >= 2 else 0.65 if active_platforms == 1 else 0.0
    c_hist = min(1.0, max(0.0, history_days) / 30.0)
    score = round(
        100
        * (0.30 * c_n + 0.25 * c_fresh + 0.15 * c_disp + 0.15 * c_plat + 0.15 * c_hist)
    )
    level: ConfidenceLevel = (
        "high" if score >= 75 else "medium" if score >= 45 else "low"
    )
    return Confidence(score, level, c_n, c_fresh, c_disp, c_plat, c_hist)


def natural_frequency(probability: float | None) -> int | None:
    """Benzer 10 durumun kaçında piyasa dibinin 7 günde %5+ düştüğü."""
    return round(probability * 10) if probability is not None else None


def natural_frequency_text(probability: float | None) -> str | None:
    out_of_10 = natural_frequency(probability)
    if out_of_10 is None:
        return None
    return (
        f"Benzer 10 durumun yaklaşık {out_of_10}'inde piyasa dibi 7 günde "
        "%5+ düştü (gölge ön izleme)."
    )


@dataclass(frozen=True)
class SellerWarning:
    code: str
    severity: Severity
    message: str


def format_try(kurus: int) -> str:
    """5724900 -> '57.249,00 TL'."""
    sign = "-" if kurus < 0 else ""
    lira, rest = divmod(abs(kurus), 100)
    return f"{sign}{lira:,}".replace(",", ".") + f",{rest:02d} TL"


# --- Ana hesap --------------------------------------------------------------


@dataclass(frozen=True)
class PricingAdvice:
    tariff: Tariff
    summary: MarketSummary
    breakeven: Breakeven
    target_price_kurus: int | None
    target_economics: Economics | None
    bands: dict[Strategy, Band] | None
    recommended_strategy: Strategy
    position: MarketPosition | None
    confidence: Confidence
    drop_probability: float | None
    natural_frequency_out_of_10: int | None
    warnings: tuple[SellerWarning, ...]

    @property
    def recommended_price_kurus(self) -> int | None:
        if self.bands is None:
            return None
        return self.bands[self.recommended_strategy].recommended_price_kurus

    @property
    def warning_codes(self) -> tuple[str, ...]:
        return tuple(warning.code for warning in self.warnings)


def _bands(
    summary: MarketSummary,
    tariff: Tariff,
    cost_kurus: int | None,
    target_price_kurus: int | None,
    p_floor: int | None,
    drop_probability: float | None,
) -> dict[Strategy, Band] | None:
    hist_ref = None
    if summary.clean_count == 0:
        hist_ref = _history_ref(summary, target_price_kurus)
        if hist_ref is None:
            return None
    p_med = summary.p_med if summary.p_med is not None else float(hist_ref)
    p_cap = market_cap(summary, p_med)
    prices: dict[Strategy, tuple[int, ContributionBreakdown, int, bool]] = {}
    for strategy in STRATEGIES:
        p_anchor = anchor_price(summary, strategy)
        if p_anchor is None:
            p_anchor = float(hist_ref)
        breakdown = contribution_breakdown(
            p_anchor, strategy, summary, drop_probability
        )
        clamped = min(breakdown.raw_kurus, p_cap)
        if p_floor is not None:
            clamped = max(clamped, p_floor)
        rounded = psychological_price(clamped, p_cap, p_floor)
        final = avoid_buybox_match(rounded, strategy, summary.p1, p_floor)
        prices[strategy] = (final, breakdown, clamped, final != rounded)
    # Bantlar hiçbir durumda çaprazlanmaz: hızlı <= dengeli <= marj.
    fast = prices["fast"][0]
    balanced = max(prices["balanced"][0], fast)
    margin = max(prices["margin"][0], balanced)
    finals: dict[Strategy, int] = {"fast": fast, "balanced": balanced, "margin": margin}
    bands: dict[Strategy, Band] = {}
    for strategy in STRATEGIES:
        _, breakdown, clamped, moved = prices[strategy]
        price = finals[strategy]
        bands[strategy] = Band(
            strategy=strategy,
            recommended_price_kurus=price,
            diff_vs_target_kurus=(
                price - target_price_kurus if target_price_kurus is not None else None
            ),
            economics=calculate_economics(price, cost_kurus, tariff),
            breakdown=breakdown,
            position=market_position(price, summary),
            rationale=_rationale(
                strategy, breakdown.raw_kurus, clamped, p_cap, p_floor, moved
            ),
        )
    return bands


def _ten_day_low(summary: MarketSummary, platform: str | None) -> PlatformLow | None:
    lows = summary.platform_lows_10d
    if platform is not None:
        lows = tuple(low for low in lows if low.platform == platform)
    if not lows:
        return None
    return min(lows, key=lambda low: (low.low_10d_kurus, low.platform))


def _warnings(
    *,
    summary: MarketSummary,
    cost_kurus: int | None,
    floor_cash: int | None,
    target_price_kurus: int | None,
    drop_probability: float | None,
    recommended: int | None,
    evaluation_price: int | None,
    is_refurbished: bool,
    price_age_hours: float | None,
) -> tuple[SellerWarning, ...]:
    warnings: list[SellerWarning] = []

    def add(code: str, severity: Severity, message: str) -> None:
        warnings.append(SellerWarning(code, severity, message))

    if cost_kurus is None:
        add(
            "cost_missing",
            "info",
            "Maliyet girilmediği için başabaş koruması devre dışıdır.",
        )
    if floor_cash is not None and summary.p1 is not None and summary.p1 < floor_cash:
        add(
            "price_war_below_floor",
            "critical",
            "En ucuz temiz rakip nakit tabanınızın altında.",
        )
    if (
        floor_cash is not None
        and target_price_kurus is not None
        and target_price_kurus < floor_cash
    ):
        add(
            "target_below_floor",
            "critical",
            "Girilen hedef fiyat nakit tabanınızın altında.",
        )
    if drop_probability is not None and drop_probability >= HIGH_DROP_PROBABILITY:
        add(
            "high_drop_risk",
            "warning",
            "7 günde ≥%5 piyasa düşüş riski yüksek.",
        )
    if summary.clean_count == 1:
        add(
            "single_competitor",
            "warning",
            "Yalnız tek temiz rakip bulundu; fiyat geçmişi ağırlığı artırıldı.",
        )
    if summary.clean_count == 0:
        add(
            "no_active_competitors",
            "warning",
            "Stokta temiz rakip teklifi yok; öneri geçmiş verilere dayandı.",
        )
    if summary.scarcity_ratio >= HIGH_SCARCITY:
        add(
            "high_scarcity",
            "info",
            "Rakip arz daralıyor; marj koruma fırsatı.",
        )
    trendyol = summary.platform_cheapest.get("trendyol")
    hepsiburada = summary.platform_cheapest.get("hepsiburada")
    if (
        trendyol is not None
        and hepsiburada is not None
        and abs(trendyol - hepsiburada)
        > CROSS_PLATFORM_GAP * min(trendyol, hepsiburada)
    ):
        add(
            "cross_platform_gap",
            "info",
            (
                "Trendyol ve Hepsiburada en ucuz fiyatları arasında %3'ten büyük "
                "makas var."
            ),
        )
    if (
        not is_refurbished
        and recommended is not None
        and CREDIT_LOWER_KURUS < recommended <= CREDIT_UPPER_KURUS
        and (floor_cash is None or floor_cash <= CREDIT_TARGET_KURUS)
    ):
        add(
            "credit_threshold_40k",
            "info",
            "39.999 TL ile tüketici kredisi vade üst sınırı 3 aydan 12 aya çıkabilir.",
        )
    low = _ten_day_low(summary, summary.platform)
    if low is not None and evaluation_price is not None:
        add(
            "ten_day_rule_reference",
            "warning",
            (
                f"Son 10 günün en düşük fiyatı {format_try(low.low_10d_kurus)} "
                f"({low.platform}). İndirim ilan edilecekse indirimli fiyat bu "
                "tutarın altında olmalı ve indirim bu tutara göre gösterilmelidir "
                "(Ticaret Bakanlığı 10 gün kuralı)."
            ),
        )
    if price_age_hours is not None and price_age_hours >= STALE_HOURS:
        add(
            "stale_data",
            "warning",
            "Veri yaşı 18 saatten eski.",
        )
    return tuple(warnings)


def build_pricing_advice(
    market: MarketInputs,
    tariff: Tariff,
    *,
    cost_kurus: int | None = None,
    target_price_kurus: int | None = None,
    is_refurbished: bool = False,
) -> PricingAdvice:
    """Tek ürün için çift başabaş, üç bant, güven skoru ve uyarıları üretir.

    Tarifenin platformu verilmişse piyasa yalnız o platformun tekliflerinden
    özetlenir. Geçersiz tarife `ValueError` fırlatır.
    """
    for name, value in (("cost_kurus", cost_kurus), ("target", target_price_kurus)):
        if value is not None and (type(value) is not int or value <= 0):
            raise ValueError(f"{name} pozitif bir tam sayı olmalı")
    breakeven = breakeven_floors(cost_kurus, tariff)
    summary = summarize_market(market, tariff.platform)
    p_floor = breakeven.floor_cash_kurus
    bands = _bands(
        summary,
        tariff,
        cost_kurus,
        target_price_kurus,
        p_floor,
        market.drop_probability,
    )
    recommended = bands[RECOMMENDED_STRATEGY].recommended_price_kurus if bands else None
    evaluation_price = target_price_kurus or recommended
    active_platforms = len(
        {offer.platform for offer in market.offers if _priced(offer)}
    )
    return PricingAdvice(
        tariff=tariff,
        summary=summary,
        breakeven=breakeven,
        target_price_kurus=target_price_kurus,
        target_economics=(
            calculate_economics(target_price_kurus, cost_kurus, tariff)
            if target_price_kurus is not None
            else None
        ),
        bands=bands,
        recommended_strategy=RECOMMENDED_STRATEGY,
        position=(
            market_position(evaluation_price, summary)
            if evaluation_price is not None
            else None
        ),
        confidence=confidence(
            summary.clean,
            market.price_age_hours,
            active_platforms,
            market.history_days,
        ),
        drop_probability=market.drop_probability,
        natural_frequency_out_of_10=natural_frequency(market.drop_probability),
        warnings=_warnings(
            summary=summary,
            cost_kurus=cost_kurus,
            floor_cash=p_floor,
            target_price_kurus=target_price_kurus,
            drop_probability=market.drop_probability,
            recommended=recommended,
            evaluation_price=evaluation_price,
            is_refurbished=is_refurbished,
            price_age_hours=market.price_age_hours,
        ),
    )


__all__ = [
    "Band",
    "Breakeven",
    "COEFFICIENTS",
    "Confidence",
    "ContributionBreakdown",
    "Economics",
    "MarketInputs",
    "MarketPosition",
    "MarketSummary",
    "PLATFORM_TARIFFS",
    "PlatformLow",
    "PricingAdvice",
    "SellerWarning",
    "Tariff",
    "VAT_RATE",
    "WITHHOLDING_RATE",
    "breakeven_floors",
    "build_pricing_advice",
    "calculate_economics",
    "confidence",
    "natural_frequency",
    "psychological_price",
    "resolve_tariff",
    "summarize_market",
]
