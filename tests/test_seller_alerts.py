"""Portföy uyarısı kuralları: eşikler, eski veri ve okunamayan sayfa."""

from dataclasses import dataclass, replace

import pytest

from app.seller.alerts import PRICE_WAR, SCARCITY, TARGET_BELOW_FLOOR, UNDERCUT, assess
from app.seller.pricing import MarketInputs, build_pricing_advice, resolve_tariff


@dataclass(frozen=True)
class Offer:
    listing_id: str
    platform: str = "trendyol"
    current_price: int | None = None
    outcome: str | None = "offer"
    stock_status: str | None = "Stokta Var"


def check(offers, *, target=5_000_000, cost=None, ongoing=None, fresh=True, **tariff):
    advice = build_pricing_advice(
        MarketInputs(offers=tuple(offers)),
        resolve_tariff(tariff.pop("platform", None), **tariff),
        cost_kurus=cost,
        target_price_kurus=target,
    )
    return assess(advice, ongoing or {}, fresh=fresh)


CHEAP = 4_400_000  # Aykırı sayılmayacak kadar yakın, hedefin %12 altında.


def market(cheapest):
    return [
        Offer("a", current_price=cheapest),
        Offer("b", current_price=5_050_000),
        Offer("c", platform="hepsiburada", current_price=5_100_000),
    ]


def types(result):
    return {alert.alert_type for alert in result.alerts}


def test_undercut_opens_at_three_and_closes_below_two_percent():
    ongoing = {UNDERCUT: {"page": "a"}}
    assert types(check(market(4_850_001))) == set()
    [alert] = check(market(4_850_000)).alerts
    assert (alert.alert_type, alert.severity) == (UNDERCUT, "warning")
    assert alert.payload == {
        "competitor_kurus": 4_850_000,
        "page": "a",
        "target_kurus": 5_000_000,
    }
    # Açık uyarı iki sınır arasında kalan oynamada kapanmaz.
    assert types(check(market(4_900_000), ongoing=ongoing)) == {UNDERCUT}
    assert types(check(market(4_900_001), ongoing=ongoing)) == set()


def test_floor_alerts_need_a_cost():
    offers = market(CHEAP)
    assert types(check(offers)) == {UNDERCUT}
    result = check(offers, cost=5_000_000)
    assert types(result) == {UNDERCUT, PRICE_WAR, TARGET_BELOW_FLOOR}
    by_type = {alert.alert_type: alert for alert in result.alerts}
    war, target = by_type[PRICE_WAR], by_type[TARGET_BELOW_FLOOR]
    assert (war.severity, target.severity) == ("critical", "critical")
    assert war.payload["floor_kurus"] == target.payload["floor_kurus"] > 5_000_000


def test_only_the_chosen_platform_counts():
    offers = market(CHEAP)
    assert types(check(offers, platform="trendyol")) == {UNDERCUT}
    assert types(check(offers, platform="hepsiburada")) == set()


def test_outlier_price_is_not_a_rival():
    assert types(check(market(4_000_000), cost=4_000_000)) == set()


def test_scarcity_counts_sold_out_pages():
    sold = [Offer(name, outcome="sold_out") for name in ("x", "y", "z")]
    [alert] = check([Offer("a", current_price=5_000_000), *sold]).alerts
    assert (alert.alert_type, alert.severity) == (SCARCITY, "info")
    assert alert.payload == {"scarcity_ratio": 0.75}


@pytest.mark.parametrize("outcome", ["error", None])
def test_unread_page_does_not_close_its_alert(outcome):
    ongoing = {UNDERCUT: {"page": "a"}, PRICE_WAR: {"page": "b"}}
    offers = market(CHEAP)
    offers[0] = replace(offers[0], outcome=outcome, current_price=None)
    result = check(offers, ongoing=ongoing)
    # "a" okunamadı; "b" okundu ve artık ucuz değil.
    assert (types(result), result.held) == (set(), {UNDERCUT})


def test_unread_pages_hold_scarcity_only_when_they_could_matter():
    sold = [Offer(name, outcome="sold_out") for name in ("x", "y")]
    seen = Offer("a", current_price=5_000_000)
    broken = Offer("b", outcome="error")
    assert check([seen, broken, *sold]).held == {SCARCITY}
    assert check([seen, replace(seen, listing_id="c"), broken, sold[0]]).held == set()


def test_old_prices_leave_market_alerts_but_still_check_the_target():
    fresh = check(market(CHEAP), cost=5_000_000)
    assert types(fresh) == {TARGET_BELOW_FLOOR, PRICE_WAR, UNDERCUT}
    result = check(market(CHEAP), cost=5_000_000, fresh=False)
    assert types(result) == {TARGET_BELOW_FLOOR}
    assert result.held == {UNDERCUT, PRICE_WAR, SCARCITY}


def test_market_without_prices_raises_nothing():
    assert check([]).alerts == ()
    assert types(check([Offer("a", outcome="error")], cost=4_000_000)) == set()
