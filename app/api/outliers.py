"""Teklif fiyatlarında aşağı yönlü aykırı değer işaretlemesi (saf, deterministik).

Hiçbir teklif silinmez; yalnız bayraklanır. Değerlendirmeye yalnız fiyatı olan
`offer` sonuçları girer; tükendi, hata ve henüz bakılmamış sayfalar her zaman
`is_outlier=False` alır.

- 5 veya daha çok teklif: Hampel kuralı. `sigma = max(1.4826 * MAD, 0.02 * medyan)`;
  MAD sıfır olduğunda (fiyatların yarısından çoğu aynı) taban ölçek, küçük
  farkların aykırı sayılmasını önler. `fiyat < medyan - 2.5 * sigma` ise
  `hampel_low`.
- 2–4 teklif: Hampel için az veri; en düşük fiyat ikinciden %15'ten fazla düşükse
  veya 30 günlük dibin %80'inin altındaysa o fiyattaki teklif(ler) `ratio_low`.
- 0–1 teklif: işaretleme yapılmaz.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from statistics import median
from typing import Literal, Protocol

OutlierReason = Literal["hampel_low", "ratio_low"]

HAMPEL_MIN_OFFERS = 5
HAMPEL_THRESHOLD = 2.5
MAD_TO_SIGMA = 1.4826
MIN_SIGMA_RATIO = 0.02
# Oran kuralı yüzde olarak tam sayıyla karşılaştırılır; kayan nokta yuvarlaması
# sınırdaki fiyatı bir çalışmada aykırı, diğerinde normal saymasın.
SECOND_PRICE_PERCENT = 85
LOW_30D_PERCENT = 80


class OfferLike(Protocol):
    outcome: str | None
    current_price: int | None


@dataclass(frozen=True)
class OutlierFlag:
    is_outlier: bool
    outlier_reason: OutlierReason | None


NOT_OUTLIER = OutlierFlag(False, None)


def _is_priced_offer(offer: OfferLike) -> bool:
    return offer.outcome == "offer" and offer.current_price is not None


def _hampel_low(prices: list[int]) -> set[int]:
    center = median(prices)
    mad = median(abs(price - center) for price in prices)
    sigma = max(MAD_TO_SIGMA * mad, MIN_SIGMA_RATIO * center)
    limit = center - HAMPEL_THRESHOLD * sigma
    return {price for price in prices if price < limit}


def _ratio_low(prices: list[int], low_30d_kurus: int | None) -> set[int]:
    lowest, second = sorted(prices)[:2]
    below_second = lowest * 100 < SECOND_PRICE_PERCENT * second
    below_low = (
        low_30d_kurus is not None and lowest * 100 < LOW_30D_PERCENT * low_30d_kurus
    )
    return {lowest} if below_second or below_low else set()


def detect_offer_outliers(
    offers: Iterable[OfferLike], *, low_30d_kurus: int | None = None
) -> tuple[OutlierFlag, ...]:
    """Her teklif için, verilen sırayla, aykırılık bayrağını döndürür."""
    offers = tuple(offers)
    prices = [offer.current_price for offer in offers if _is_priced_offer(offer)]
    if len(prices) >= HAMPEL_MIN_OFFERS:
        flagged, reason = _hampel_low(prices), "hampel_low"
    elif len(prices) >= 2:
        flagged, reason = _ratio_low(prices, low_30d_kurus), "ratio_low"
    else:
        flagged, reason = set(), None
    return tuple(
        (
            OutlierFlag(True, reason)
            if _is_priced_offer(offer) and offer.current_price in flagged
            else NOT_OUTLIER
        )
        for offer in offers
    )
