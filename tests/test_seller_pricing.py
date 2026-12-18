"""Satıcı fiyat motoru: çift başabaş, üç bant, uç durumlar, güven ve uyarılar.

Veritabanı, ağ veya model gerekmez; bütün girdiler bellekteki sahte
tekliflerdir. Beklenen değerlerin hesabı yanlarındaki yorumlarda yazılıdır.
"""

from dataclasses import dataclass
import math

import pytest

from app.seller import pricing
from app.seller.pricing import (
    MarketInputs,
    PlatformLow,
    breakeven_floors,
    build_pricing_advice,
    calculate_economics,
    confidence,
    market_cap,
    natural_frequency,
    natural_frequency_text,
    psychological_price,
    resolve_tariff,
    summarize_market,
)


@dataclass(frozen=True)
class Offer:
    listing_id: str
    platform: str
    current_price: int | None
    outcome: str | None = "offer"
    stock_status: str | None = "Stokta Var"


def offers(*prices, platform="trendyol", prefix="t"):
    return tuple(
        Offer(f"{prefix}{index}", platform, price)
        for index, price in enumerate(prices, start=1)
    )


def market(items, **kwargs):
    defaults = {
        "low_30d_kurus": 4_000_000,
        "high_30d_kurus": 4_400_000,
        "volatility_30d": 1.0,
        "history_days": 30.0,
        "price_age_hours": 2.0,
        "drop_probability": 0.2,
    }
    return MarketInputs(offers=tuple(items), **{**defaults, **kwargs})


BASE_OFFERS = offers(4_100_000, 4_150_000, 4_200_000, 4_300_000)


def advice(items=BASE_OFFERS, *, platform="trendyol", tariff=None, **kwargs):
    advice_args = {
        key: kwargs.pop(key)
        for key in ("cost_kurus", "target_price_kurus", "is_refurbished")
        if key in kwargs
    }
    return build_pricing_advice(
        market(items, **kwargs),
        tariff or resolve_tariff(platform),
        **advice_args,
    )


def codes(result):
    return result.warning_codes


# --- Tarife ve çift başabaş -------------------------------------------------


def test_breakeven_separates_economic_and_cash_floors():
    tariff = resolve_tariff("trendyol")
    floors = breakeven_floors(3_500_000, tariff)
    # Sabit gider: 3.500.000 + 9.834 kargo + 1.319 hizmet = 3.511.153.
    # Ekonomik payda 1 - 0,07 = 0,93; nakit payda stopajı da (0,01 / 1,2) düşer.
    assert floors.floor_econ_kurus == math.ceil(3_511_153 / 0.93) == 3_775_434
    assert floors.floor_cash_kurus == math.ceil(3_511_153 / (0.93 - 0.01 / 1.2))
    assert floors.floor_cash_kurus == 3_809_570
    assert floors.floor_cash_kurus > floors.floor_econ_kurus


def test_cash_floor_is_where_payout_covers_cost():
    tariff = resolve_tariff("trendyol")
    floor = breakeven_floors(3_500_000, tariff).floor_cash_kurus
    at_floor = calculate_economics(floor, 3_500_000, tariff)
    below = calculate_economics(floor - 100, 3_500_000, tariff)
    assert 0 <= at_floor.cash_surplus_kurus <= 2
    assert below.cash_surplus_kurus < 0


def test_economics_include_withholding_on_price_without_vat():
    tariff = resolve_tariff("trendyol")
    result = calculate_economics(4_000_000, 3_500_000, tariff)
    assert result.commission_kurus == 280_000
    # Stopaj KDV hariç tutarın %1'i: 4.000.000 / 1,2 × 0,01 = 33.333.
    assert result.withholding_kurus == 33_333
    assert result.net_payout_kurus == 4_000_000 - 280_000 - 9_834 - 1_319 - 33_333
    # KDV hariç kâr: (4.000.000 - 3.500.000 - 11.153 - 280.000) / 1,2.
    assert result.net_profit_ex_vat_kurus == round(208_847 / 1.2) == 174_039
    assert result.net_margin_pct == pytest.approx(174_039 / (4_000_000 / 1.2))
    assert result.cash_surplus_kurus == result.net_payout_kurus - 3_500_000


@pytest.mark.parametrize(
    "includes_vat, effective, floor_econ",
    [
        (True, 0.07, math.ceil(3_511_153 / 0.93)),
        # KDV hariç komisyon oranı KDV dahil fiyata 1,2 katıyla uygulanır.
        (False, 0.084, math.ceil(3_511_153 / (1 - 0.084))),
    ],
)
def test_commission_vat_mode_changes_effective_rate(
    includes_vat, effective, floor_econ
):
    tariff = resolve_tariff("trendyol", commission_includes_vat=includes_vat)
    assert tariff.effective_commission_rate == pytest.approx(effective)
    assert breakeven_floors(3_500_000, tariff).floor_econ_kurus == floor_econ
    assert calculate_economics(1_000_000, None, tariff).commission_kurus == round(
        1_000_000 * effective
    )


@pytest.mark.parametrize(
    "platform, same_day, fee",
    [
        ("trendyol", False, 1319),
        ("trendyol", True, 599),
        # Aynı gün indirimi yalnız tarifesinde tanımlı platformda uygulanır.
        ("hepsiburada", False, 1140),
        ("hepsiburada", True, 1140),
        (None, True, 1200),
        ("n11", False, 1200),
    ],
)
def test_same_day_shipping_changes_only_trendyol_service_fee(platform, same_day, fee):
    tariff = resolve_tariff(platform, is_same_day_ship=same_day)
    assert tariff.service_fee_kurus == fee
    assert tariff.tariff_key == (
        platform if platform in pricing.PLATFORM_TARIFFS else "default"
    )
    floors = breakeven_floors(3_500_000, tariff)
    assert floors.floor_econ_kurus == math.ceil((3_500_000 + 9_834 + fee) / 0.93)


def test_request_values_override_platform_defaults_and_return_risk_weights_logistics():
    tariff = resolve_tariff(
        "trendyol",
        commission_rate=0.10,
        shipping_kurus=5_000,
        service_fee_kurus=1_000,
        return_risk_rate=0.1,
        min_net_margin=0.05,
    )
    assert tariff.risk_weighted_logistics_kurus == round(1.1 * 6_000) == 6_600
    floors = breakeven_floors(1_000_000, tariff)
    assert floors.floor_econ_kurus == math.ceil(1_006_600 / (1 - 0.10 - 0.05))
    assert floors.floor_cash_kurus == math.ceil(
        1_006_600 / (1 - 0.10 - 0.01 / 1.2 - 0.05)
    )


def test_missing_cost_leaves_floors_and_profit_empty():
    result = advice()
    assert result.breakeven.floor_econ_kurus is None
    assert result.breakeven.floor_cash_kurus is None
    economics = result.bands["balanced"].economics
    assert economics.net_profit_ex_vat_kurus is None
    assert economics.net_margin_pct is None
    assert economics.cash_surplus_kurus is None
    assert economics.net_payout_kurus > 0
    assert codes(result)[0] == "cost_missing"


@pytest.mark.parametrize(
    "commission, margin",
    [(0.5, 0.5), (0.5, 0.45), (0.0, 0.95)],
)
def test_too_high_commission_and_margin_raise_value_error(commission, margin):
    with pytest.raises(ValueError, match="%95"):
        resolve_tariff("trendyol", commission_rate=commission, min_net_margin=margin)


def test_just_above_cash_denominator_limit_is_accepted():
    # 1 - 0,5 - 0,0083 - 0,44 = 0,0517 > 0,05.
    tariff = resolve_tariff("trendyol", commission_rate=0.5, min_net_margin=0.44)
    assert tariff.cash_denominator > pricing.MIN_CASH_DENOMINATOR


@pytest.mark.parametrize(
    "kwargs",
    [{"cost_kurus": 0}, {"cost_kurus": -1}, {"target_price_kurus": 0}],
)
def test_non_positive_cost_or_target_raise_value_error(kwargs):
    with pytest.raises(ValueError):
        advice(**kwargs)


def test_invalid_tariff_values_raise_value_error():
    with pytest.raises(ValueError):
        resolve_tariff("trendyol", shipping_kurus=-1)
    with pytest.raises(ValueError):
        resolve_tariff("trendyol", return_risk_rate=float("nan"))


# --- Bantlar, kırılım ve yuvarlama ------------------------------------------


def test_balanced_band_follows_documented_formula():
    result = advice()
    band = result.bands["balanced"]
    breakdown = band.breakdown
    # Çapa: 0,45 × p1 + 0,30 × p2 + 0,25 × medyan(4.175.000) = 4.133.750.
    assert breakdown.anchor_kurus == 4_133_750
    assert breakdown.scarcity_premium_kurus == 0
    # Düşüş riski: -(çapa × 0,45 × 0,2 × 0,05); oynaklık: -(çapa × 0,15 × 0,01).
    assert breakdown.drop_risk_adjustment_kurus == -round(4_133_750 * 0.45 * 0.2 * 0.05)
    assert breakdown.volatility_buffer_kurus == -round(4_133_750 * 0.15 * 0.01)
    # p2 - p1 = 50.000, eşik %1,5 × p1 = 61.500: makas geri kazanımı yok.
    assert breakdown.gap_recovery_kurus == 0
    assert breakdown.positioning_kurus == 0
    assert breakdown.raw_kurus == 4_133_750 - 18_602 - 6_201 == 4_108_947
    # 41.089,47 TL yukarı *99'a: 41.099,00 TL (tavan 44.880,00 TL'nin altında).
    assert band.recommended_price_kurus == 4_109_900
    assert band.position.rank == 2
    assert band.position.cheaper_count == 1
    assert band.position.diff_vs_min_kurus == 9_900
    assert result.recommended_strategy == "balanced"
    assert result.recommended_price_kurus == 4_109_900


def test_breakdown_parts_sum_to_raw_price_for_every_band():
    result = advice(cost_kurus=3_500_000, target_price_kurus=4_150_000)
    for strategy, band in result.bands.items():
        parts = band.breakdown
        total = (
            parts.anchor_kurus
            + parts.scarcity_premium_kurus
            + parts.drop_risk_adjustment_kurus
            + parts.volatility_buffer_kurus
            + parts.gap_recovery_kurus
            + parts.positioning_kurus
        )
        assert parts.raw_kurus == max(100, total), strategy
        assert band.diff_vs_target_kurus == band.recommended_price_kurus - 4_150_000
        assert band.strategy == strategy
        assert band.rationale


def test_bands_are_monotonic_rounded_and_keep_buybox_gap():
    scenarios = [
        BASE_OFFERS,
        offers(4_000_500, 4_001_000, 4_002_000),
        offers(1_999_900, 2_000_000, 2_600_000, 2_700_000),
        offers(9_999_900),
    ]
    for items in scenarios:
        result = advice(items)
        prices = [
            result.bands[name].recommended_price_kurus for name in pricing.STRATEGIES
        ]
        assert prices == sorted(prices)
        p1 = result.summary.p1
        for price in prices:
            assert abs(price - p1) >= pricing.BUYBOX_GAP_KURUS


@pytest.mark.parametrize(
    "clamped, cap, floor, expected",
    [
        # Kalan 10 TL'den büyük: aynı yüzlüğün *99'una çıkar.
        (4_108_947, 4_488_000, None, 4_109_900),
        # Kalan 10 TL veya az: bir önceki *99'a iner.
        (4_100_500, 4_488_000, None, 4_099_900),
        (4_101_000, 4_488_000, None, 4_099_900),
        # Yukarı yuvarlama tavanı aşarsa aşağı iner.
        (4_108_947, 4_105_000, None, 4_099_900),
        # Taban baskındır: tabanın üstündeki ilk *99.
        (4_108_947, 4_488_000, 4_109_950, 4_119_900),
        # O da tavanı aşarsa tabanın bir üst tam TL'si.
        (4_109_950, 4_100_000, 4_109_950, 4_110_000),
    ],
)
def test_psychological_rounding(clamped, cap, floor, expected):
    assert psychological_price(clamped, cap, floor) == expected


def test_rounded_band_prices_end_with_99_when_no_buybox_shift():
    result = advice()
    for band in result.bands.values():
        if abs(band.recommended_price_kurus - result.summary.p1) >= 10_000:
            assert band.recommended_price_kurus % 10_000 == 9_900


def test_fast_band_moves_below_cheapest_when_too_close():
    assert pricing.avoid_buybox_match(4_099_900, "fast", 4_100_000, None) == 4_099_000
    assert pricing.avoid_buybox_match(4_099_900, "balanced", 4_100_000, None) == (
        4_101_000
    )
    # Hızlı bant tabanın altına inemez: rakibin 10 TL üstüne çıkar.
    assert pricing.avoid_buybox_match(4_099_900, "fast", 4_100_000, 4_099_500) == (
        4_101_000
    )
    assert pricing.avoid_buybox_match(4_095_000, "fast", 4_100_000, None) == 4_095_000


# --- Uç durumlar ------------------------------------------------------------


def test_no_clean_competitor_uses_history_and_warns():
    sold_out = (
        Offer("t1", "trendyol", None, "sold_out", None),
        Offer("t2", "trendyol", None, "error", None),
    )
    result = advice(sold_out)
    assert result.summary.clean_count == 0
    assert result.bands is not None
    assert result.bands["fast"].breakdown.anchor_kurus == 4_000_000
    assert "no_active_competitors" in codes(result)
    # Tükenen sayfa kıtlık oranını yükseltir: 1 / 2.
    assert result.summary.scarcity_ratio == 0.5


def test_no_competitor_and_no_history_produce_no_bands():
    result = advice((), low_30d_kurus=None, high_30d_kurus=None)
    assert result.bands is None
    assert result.recommended_price_kurus is None
    assert result.position is None
    assert "no_active_competitors" in codes(result)
    # Hedef fiyat verilirse çapa olur.
    with_target = advice(
        (), low_30d_kurus=None, high_30d_kurus=None, target_price_kurus=3_000_000
    )
    assert with_target.bands["balanced"].breakdown.anchor_kurus == 3_000_000


def test_single_competitor_blends_with_30_day_low():
    result = advice(offers(4_200_000))
    # 0,6 × 4.200.000 + 0,4 × 4.000.000 = 4.120.000 (her strateji için).
    for band in result.bands.values():
        assert band.breakdown.anchor_kurus == 4_120_000
    assert "single_competitor" in codes(result)


def test_cheapest_below_cash_floor_warns_and_floors_every_band():
    result = advice(cost_kurus=3_900_000)
    floor = result.breakeven.floor_cash_kurus
    assert floor > result.summary.p1
    assert "price_war_below_floor" in codes(result)
    for band in result.bands.values():
        assert band.recommended_price_kurus >= floor
        assert band.economics.cash_surplus_kurus >= 0


def test_target_below_floor_is_critical():
    result = advice(cost_kurus=3_500_000, target_price_kurus=3_700_000)
    warning = next(
        item for item in result.warnings if item.code == "target_below_floor"
    )
    assert warning.severity == "critical"
    assert result.target_economics.cash_surplus_kurus < 0
    assert result.position.price_kurus == 3_700_000
    assert result.position.rank == 1


def test_high_scarcity_lifts_cap_above_median():
    critical = tuple(
        Offer(f"t{index}", "trendyol", price, "offer", "Kritik Stok")
        for index, price in enumerate((4_100_000, 4_150_000), start=1)
    ) + (
        Offer("t3", "trendyol", None, "sold_out", None),
        Offer("t4", "trendyol", None, "sold_out", None),
    )
    summary = summarize_market(market(critical), "trendyol")
    # (2 tükendi + 0,5 × 2 kritik) / 4 = 0,75 ≥ 0,70.
    assert summary.scarcity_ratio == 0.75
    assert market_cap(summary, summary.p_med) == round(1.05 * 4_400_000)
    normal = summarize_market(market(BASE_OFFERS), "trendyol")
    assert market_cap(normal, normal.p_med) == min(
        round(1.02 * 4_400_000), round(1.08 * 4_175_000)
    )
    assert "high_scarcity" in codes(advice(critical))


def test_cap_without_30_day_high_uses_median():
    summary = summarize_market(market(BASE_OFFERS, high_30d_kurus=None), "trendyol")
    assert market_cap(summary, summary.p_med) == round(1.08 * 4_175_000)


def test_outlier_offer_is_ignored_in_clean_prices():
    items = offers(3_000_000, 4_100_000, 4_150_000, 4_200_000, 4_300_000)
    summary = summarize_market(market(items), "trendyol")
    assert summary.outlier_count == 1
    assert summary.p1 == 4_100_000
    assert summary.clean_count == 4


@pytest.mark.parametrize(
    "hepsiburada_price, expected",
    [(4_200_000, True), (4_100_000, False)],
)
def test_cross_platform_gap_warning(hepsiburada_price, expected):
    items = offers(4_000_000, 4_050_000) + offers(
        hepsiburada_price, platform="hepsiburada", prefix="h"
    )
    # 4.200.000 / 4.000.000: %5 makas; 4.100.000: %2,5 (eşik %3).
    result = advice(items, platform=None)
    assert ("cross_platform_gap" in codes(result)) is expected


CREDIT_OFFERS = offers(4_050_000, 4_060_000, 4_080_000, 4_100_000)


@pytest.mark.parametrize("refurbished, expected", [(False, True), (True, False)])
def test_credit_threshold_warning_only_for_new_products(refurbished, expected):
    result = advice(CREDIT_OFFERS, is_refurbished=refurbished)
    assert 4_000_000 < result.recommended_price_kurus <= 4_160_000
    assert ("credit_threshold_40k" in codes(result)) is expected
    if expected:
        warning = next(
            item for item in result.warnings if item.code == "credit_threshold_40k"
        )
        assert "39.999 TL" in warning.message


def test_credit_warning_is_skipped_when_floor_is_above_39999():
    result = advice(CREDIT_OFFERS, cost_kurus=3_800_000)
    assert result.breakeven.floor_cash_kurus > pricing.CREDIT_TARGET_KURUS
    assert "credit_threshold_40k" not in codes(result)


def test_ten_day_rule_reference_names_lowest_platform_price():
    lows = (PlatformLow("trendyol", 3_950_000), PlatformLow("hepsiburada", 3_900_000))
    result = advice(platform_lows_10d=lows)
    warning = next(
        item for item in result.warnings if item.code == "ten_day_rule_reference"
    )
    # Platform seçiliyse yalnız o platformun dibi anılır.
    assert "39.500,00 TL" in warning.message
    assert "10 gün kuralı" in warning.message
    overall = advice(platform=None, platform_lows_10d=lows)
    message = next(
        item.message
        for item in overall.warnings
        if item.code == "ten_day_rule_reference"
    )
    assert "39.000,00 TL" in message
    assert "ten_day_rule_reference" not in codes(advice())


@pytest.mark.parametrize("age, expected", [(17.9, False), (18.0, True), (None, False)])
def test_stale_data_warning(age, expected):
    assert ("stale_data" in codes(advice(price_age_hours=age))) is expected


def test_high_drop_risk_warning_and_risk_lowers_fast_band():
    calm = advice(drop_probability=0.0)
    risky = advice(drop_probability=0.6)
    assert "high_drop_risk" in codes(risky)
    assert "high_drop_risk" not in codes(calm)
    assert (
        risky.bands["fast"].breakdown.drop_risk_adjustment_kurus
        < calm.bands["fast"].breakdown.drop_risk_adjustment_kurus
        == 0
    )
    assert risky.natural_frequency_out_of_10 == 6


def test_warnings_follow_fixed_order():
    result = advice(
        offers(4_200_000),
        cost_kurus=4_100_000,
        target_price_kurus=3_000_000,
        drop_probability=0.7,
        price_age_hours=30,
        platform_lows_10d=(PlatformLow("trendyol", 4_100_000),),
    )
    assert codes(result) == (
        "price_war_below_floor",
        "target_below_floor",
        "high_drop_risk",
        "single_competitor",
        "ten_day_rule_reference",
        "stale_data",
    )


# --- Güven ve doğal sıklık --------------------------------------------------


def test_confidence_components_and_levels():
    best = confidence((4_000_000, 4_000_000), 0.0, 2, 30)
    # c_n = ln 3 / ln 9 = 0,5; diğer bileşenler 1.
    assert best.c_n == pytest.approx(0.5)
    assert best.score == round(100 * (0.15 + 0.25 + 0.15 + 0.15 + 0.15)) == 85
    assert best.level == "high"
    worst = confidence((), None, 0, 0)
    assert worst.score == round(100 * 0.15 * 0.2) == 3
    assert worst.level == "low"
    single = confidence((4_000_000,), 24.0, 1, 15)
    assert single.c_fresh == pytest.approx(math.exp(-1))
    assert single.c_plat == 0.65
    assert single.c_disp == 0.2
    assert single.level == "low"
    medium = confidence((4_000_000, 4_010_000, 4_020_000), 12.0, 1, 20)
    assert 45 <= medium.score < 75
    assert medium.level == "medium"


@pytest.mark.parametrize(
    "clean, age, platforms, days",
    [
        ((1, 2, 3, 4, 5, 6, 7, 8, 9, 10), 0.0, 3, 90),
        ((100, 10_000), 1_000.0, 1, -5),
        ((), None, 0, 0),
    ],
)
def test_confidence_score_stays_within_0_and_100(clean, age, platforms, days):
    result = confidence(clean, age, platforms, days)
    assert 0 <= result.score <= 100
    for part in (
        result.c_n,
        result.c_fresh,
        result.c_disp,
        result.c_plat,
        result.c_hist,
    ):
        assert 0 <= part <= 1


@pytest.mark.parametrize(
    "probability, expected",
    [(None, None), (0.0, 0), (0.04, 0), (0.34, 3), (0.36, 4), (0.61, 6), (1.0, 10)],
)
def test_natural_frequency_rounds_to_out_of_10(probability, expected):
    assert natural_frequency(probability) == expected


def test_natural_frequency_text_mentions_shadow_preview():
    assert natural_frequency_text(None) is None
    text = natural_frequency_text(0.36)
    assert text.startswith("Benzer 10 durumun yaklaşık 4'inde piyasa dibi 7 günde")
    assert "%5+" in text
    assert "gölge ön izleme" in text


def test_advice_counts_active_platforms_across_all_offers():
    items = offers(4_100_000, 4_150_000) + offers(
        4_120_000, platform="hepsiburada", prefix="h"
    )
    result = advice(items)
    # Piyasa yalnız Trendyol'dan özetlenir; platform çeşitliliği ikisini sayar.
    assert result.summary.clean_count == 2
    assert result.confidence.c_plat == 1.0


def test_pricing_module_has_no_heavy_imports():
    source = pricing.__file__
    text = open(source, encoding="utf-8").read()
    for name in ("numpy", "sklearn", "lightgbm", "pickle", "app.ml"):
        assert name not in text
