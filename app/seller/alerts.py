"""Portföy uyarılarının kuralları: saf hesap, veritabanı ve ağ yok.

Sayılar simülatörün gösterdiği `PricingAdvice` sonucundan gelir; burada yalnız
hangi durumun uyarı olduğuna karar verilir.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from app.seller.pricing import HIGH_SCARCITY, MarketSummary, PricingAdvice, Severity

TARGET_BELOW_FLOOR = "target_below_floor"
PRICE_WAR = "price_war_below_floor"
UNDERCUT = "competitor_below_target"
SCARCITY = "high_scarcity"

# Rakip hedefin bu kadar altına inince açılır, fark kapanış sınırının altına
# düşünce kapanır; tek eşik olsaydı küçük oynamalar uyarıyı açıp kapatırdı.
UNDERCUT_OPEN_PCT = 3
UNDERCUT_CLOSE_PCT = 2


@dataclass(frozen=True)
class Alert:
    alert_type: str
    severity: Severity
    payload: dict[str, int | float | str]


@dataclass(frozen=True)
class Assessment:
    alerts: tuple[Alert, ...]
    # Karar verilemeyen türler: süren uyarıları olduğu gibi kalır.
    held: frozenset[str] = frozenset()


def assess(
    advice: PricingAdvice, ongoing: Mapping[str, Mapping], *, fresh: bool
) -> Assessment:
    """Kaydın şu an taşıması gereken uyarılar.

    `ongoing` süren uyarıların türü ve içeriğidir. `fresh` False ise fiyatlar
    eskidir; yalnız piyasaya bağlı olmayan hedef/taban karşılaştırması yapılır.
    """
    summary, target = advice.summary, advice.target_price_kurus
    floor = advice.breakeven.floor_cash_kurus
    alerts = []
    if TARGET_BELOW_FLOOR in advice.warning_codes:
        alerts.append(
            Alert(
                TARGET_BELOW_FLOOR,
                "critical",
                {"target_kurus": target, "floor_kurus": floor},
            )
        )
    if not fresh:
        return Assessment(tuple(alerts), frozenset({PRICE_WAR, UNDERCUT, SCARCITY}))

    held = set()
    unread = {
        offer.listing_id
        for offer in summary.offers
        if offer.outcome not in ("offer", "sold_out")
    }
    pct = UNDERCUT_CLOSE_PCT if UNDERCUT in ongoing else UNDERCUT_OPEN_PCT
    undercut = (
        summary.p1 is not None
        and target is not None
        and 100 * (target - summary.p1) >= pct * target
    )
    for alert_type, severity, applies, reference in (
        (
            PRICE_WAR,
            "critical",
            PRICE_WAR in advice.warning_codes,
            {"floor_kurus": floor},
        ),
        (UNDERCUT, "warning", undercut, {"target_kurus": target}),
    ):
        if applies:
            rival = {"competitor_kurus": summary.p1, "page": _cheapest_page(summary)}
            alerts.append(Alert(alert_type, severity, {**rival, **reference}))
        elif ongoing.get(alert_type, {}).get("page") in unread:
            # Uyarıyı doğuran sayfa bu turda okunamadı; fiyatı düzelmiş sayılmaz.
            held.add(alert_type)

    if SCARCITY in advice.warning_codes:
        ratio = round(summary.scarcity_ratio, 4)
        alerts.append(Alert(SCARCITY, "info", {"scarcity_ratio": ratio}))
    elif unread and (
        summary.scarcity_ratio + len(unread) / len(summary.offers) >= HIGH_SCARCITY
    ):
        held.add(SCARCITY)
    return Assessment(tuple(alerts), frozenset(held))


def _cheapest_page(summary: MarketSummary) -> str:
    return min(
        offer.listing_id
        for offer in summary.offers
        if offer.outcome == "offer"
        and offer.current_price == summary.p1
        and not summary.flags[offer.listing_id].is_outlier
    )
