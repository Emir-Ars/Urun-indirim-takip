"""API verisini değiştirmeden ekran metni, tablo, CSV ve grafikleri hazırlar."""

import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import io
from zoneinfo import ZoneInfo

import altair as alt

from app.api.schemas import (
    HistoryResponse,
    ListingResponse,
    MarketResponse,
    PredictionReason,
    ProductResponse,
    ProductSummaryItem,
    RunSummaryItem,
)
from app.contracts import Reason

ISTANBUL = ZoneInfo("Europe/Istanbul")
UTF8_BOM = "\ufeff"
REASONS: dict[Reason, str] = {
    "no_history": "Tamamlanmış ürün turu bulunmuyor.",
    "incomplete_scope": "Son turda bütün planlanan sayfalar cevaplanmadı.",
    "insufficient_period": "Aynı kapsam dönemi henüz 30 güne ulaşmadı.",
    "no_prices": "Bu dönemde fiyat gözlemi bulunmuyor.",
    "insufficient_transitions": "En az 14 geçerli fiyat geçişi gerekiyor.",
    "insufficient_days": "Geçerli geçişlerde en az 7 farklı İstanbul günü gerekiyor.",
}
PREDICTION_REASONS: dict[PredictionReason, str] = {
    "display_closed": (
        "Gösterim için 5 Ocak 2027 kesin değerlendirmesinin koşulları sağlaması "
        "ve ayrıca onaylanması gerekir."
    ),
    "display_not_approved": "Geçerli bir gösterim onayı bulunmuyor.",
    "expected_daily_record_missing": (
        "Dünün başlangıç günü için güncel tahmin kaydı henüz yok. "
        "Günlük 11:00 çalışması henüz tamamlanmamış olabilir."
    ),
    "history_below_30": "Bu telefonun fiyat geçmişi henüz 30 güne ulaşmadı.",
    "recent_missing_over_30_percent": (
        "Son 14 gündeki eksik günlük fiyat oranı %30'dan fazla."
    ),
    "family_not_in_training": (
        "Bu telefon ailesi modelin eğitim verisinde bulunmuyor."
    ),
}
OUTCOME_LABELS: dict[str | None, str] = {
    "offer": "Teklif",
    "sold_out": "Tükendi",
    "error": "Okunamadı",
    None: "Kontrol edilmedi",
}
STATE_LABELS: dict[str, str] = {
    "offer": "Teklif",
    "sold_out": "Tükendi",
    "unverified": "Doğrulanamadı",
    "no_history": "Tur yok",
}
RUN_STATUS_LABELS: dict[str, str] = {
    "completed": "Tamamlandı",
    "running": "Çalışıyor",
    "interrupted": "Yarıda kaldı",
}
TRIGGER_LABELS: dict[str, str] = {
    "scheduled": "Zamanlanmış",
    "manual": "Elle",
}


@dataclass(frozen=True)
class PlatformSummary:
    platform: str
    platform_name: str
    best_offer: ListingResponse | None
    offer_pages: int
    sold_out_pages: int
    error_pages: int
    total_pages: int
    diff_from_overall: int | None


def format_probability(value: float) -> str:
    return f"%{value * 100:.1f}".replace(".", ",")


def format_percent(value: float, *, signed: bool = False) -> str:
    sign = "−" if value < 0 else "+" if signed and value > 0 else ""
    formatted = f"{abs(value):.1f}".replace(".", ",")
    return f"{sign}%{formatted}"


def format_money(value: int | None, *, signed: bool = False) -> str:
    if value is None:
        return "—"
    whole, fraction = divmod(abs(value), 100)
    sign = "−" if value < 0 else "+" if signed and value > 0 else ""
    return f"{sign}{format(whole, ',').replace(',', '.')},{fraction:02d} TL"


def format_price_delta(current: int, previous: int) -> str:
    difference = current - previous
    money = format_money(difference, signed=True)
    if difference == 0 or previous <= 0:
        return money
    percent = (difference / previous) * 100
    return f"{money} ({format_percent(percent, signed=True)})"


def format_number(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def format_rating(rating: float | None, scale: float | None) -> str:
    if rating is None:
        return "Bilinmiyor"
    text = format_number(rating)
    if scale is not None:
        return f"{text} / {format_number(scale)}"
    return text


def format_time(value: datetime | None) -> str:
    if value is None:
        return "—"
    return value.astimezone(ISTANBUL).strftime("%d.%m.%Y %H:%M:%S")


def format_day(value: date) -> str:
    return value.strftime("%d.%m.%Y")


def reason_text(reasons: tuple[Reason, ...]) -> str:
    return " ".join(REASONS[reason] for reason in reasons)


def range_position(
    current: int | None, low: int | None, high: int | None
) -> tuple[float, float] | None:
    """Güncel fiyatın [dip, zirve] konumunu (0..1) ve dipten % farkını döner."""
    if current is None or low is None or high is None or low <= 0 or high <= low:
        return None
    ratio = min(1.0, max(0.0, (current - low) / (high - low)))
    above_low_pct = ((current - low) / low) * 100
    return ratio, above_low_pct


def platform_summaries(
    checks: tuple[ListingResponse, ...], overall_best: int | None
) -> tuple[PlatformSummary, ...]:
    """Son turdaki sayfa sonuçlarını platform bazında özetler."""
    grouped: dict[str, list[ListingResponse]] = {}
    for check in checks:
        grouped.setdefault(check.platform, []).append(check)
    summaries: list[PlatformSummary] = []
    for platform, items in grouped.items():
        offers = [
            item
            for item in items
            if item.outcome == "offer" and item.current_price is not None
        ]
        offers.sort(key=lambda item: (item.current_price, item.seller_name or ""))
        best = offers[0] if offers else None
        diff = (
            best.current_price - overall_best
            if best is not None
            and best.current_price is not None
            and overall_best is not None
            else None
        )
        summaries.append(
            PlatformSummary(
                platform=platform,
                platform_name=items[0].platform_name,
                best_offer=best,
                offer_pages=len(offers),
                sold_out_pages=sum(item.outcome == "sold_out" for item in items),
                error_pages=sum(item.outcome == "error" for item in items),
                total_pages=len(items),
                diff_from_overall=diff,
            )
        )
    summaries.sort(
        key=lambda item: (
            item.best_offer is None,
            item.best_offer.current_price if item.best_offer else 0,
            item.platform_name,
        )
    )
    return tuple(summaries)


def check_table_rows(
    checks: tuple[ListingResponse, ...], best_listing_id: str | None
) -> list[dict]:
    """Sayfalar tablosunu sayısal fiyat ve gerçek tarihle sıralı hazırlar."""
    order = {"offer": 0, "sold_out": 1, "error": 2, None: 3}
    ordered = sorted(
        checks,
        key=lambda item: (
            order.get(item.outcome, 3),
            item.current_price if item.current_price is not None else 10**18,
            item.platform_name,
            item.listing_id,
        ),
    )
    rows: list[dict] = []
    for check in ordered:
        is_best = (
            best_listing_id is not None
            and check.listing_id == best_listing_id
            and check.outcome == "offer"
        )
        checked_istanbul = (
            check.checked_at.astimezone(ISTANBUL).replace(tzinfo=None)
            if check.checked_at is not None
            else None
        )
        rating = (
            format_rating(check.seller_rating, check.seller_rating_scale)
            if check.seller_rating is not None
            else "—"
        )
        rows.append(
            {
                "En ucuz": "★ En ucuz" if is_best else "—",
                "Platform": check.platform_name,
                "Sayfa": check.listing_id,
                "Renk": check.color,
                "Sonuç": OUTCOME_LABELS.get(check.outcome, "Kontrol edilmedi"),
                "Fiyat (TL)": (
                    check.current_price / 100
                    if check.current_price is not None
                    else None
                ),
                "Eski fiyat (TL)": (
                    check.original_price / 100
                    if check.original_price is not None
                    else None
                ),
                "Satıcı": check.seller_name or "—",
                "Satıcı puanı": rating,
                "Stok": check.stock_status or "—",
                "Kontrol (İstanbul)": checked_istanbul,
                "Hata kodu": check.error_code or "—",
                "Sayfa etkin": "Evet" if check.listing_active else "Hayır",
                "Platform etkin": "Evet" if check.platform_active else "Hayır",
                "Teklif adresi": check.offer_url,
                "Ürün adresi": check.url,
            }
        )
    return rows


def csv_bytes(headers: tuple[str, ...], rows: list[tuple[object, ...]]) -> bytes:
    """Excel uyumlu UTF-8 BOM'lu CSV baytları üretir."""
    buffer = io.StringIO()
    buffer.write(UTF8_BOM)
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def history_csv(points: tuple[HistoryResponse, ...]) -> bytes:
    headers = (
        "tur_id",
        "tur_baslangic_istanbul",
        "en_ucuz_fiyat_tl",
        "en_ucuz_fiyat_kurus",
        "cevaplanan_sayfa",
        "planlanan_sayfa",
        "kapsam",
        "onceki_fiyat_kurus",
        "karsilastirilabilir",
    )
    rows = [
        (
            point.run_id,
            format_time(point.run_started_at),
            f"{point.best_price / 100:.2f}" if point.best_price is not None else "",
            "" if point.best_price is None else point.best_price,
            point.answered_pages,
            point.planned_pages,
            "Kısmi kapsam" if point.partial else "Tam kapsam",
            "" if point.previous_best_price is None else point.previous_best_price,
            "Evet" if point.comparable_with_previous else "Hayır",
        )
        for point in points
    ]
    return csv_bytes(headers, rows)


def market_csv(points: tuple[MarketResponse, ...]) -> bytes:
    headers = ("gun", "fiyat_tl", "fiyat_kurus", "kaynak", "kaynak_urun_id")
    rows = [
        (
            point.day.isoformat(),
            f"{point.price_kurus / 100:.2f}" if point.price_kurus is not None else "",
            "" if point.price_kurus is None else point.price_kurus,
            point.source,
            point.source_product_id,
        )
        for point in points
    ]
    return csv_bytes(headers, rows)


def checks_csv(checks: tuple[ListingResponse, ...]) -> bytes:
    headers = (
        "platform",
        "listing_id",
        "renk",
        "sonuc",
        "fiyat_tl",
        "eski_fiyat_tl",
        "satici",
        "satici_puani",
        "stok",
        "kontrol_istanbul",
        "hata_kodu",
        "teklif_adresi",
        "urun_adresi",
    )
    rows = [
        (
            check.platform_name,
            check.listing_id,
            check.color,
            OUTCOME_LABELS.get(check.outcome, "Kontrol edilmedi"),
            (
                f"{check.current_price / 100:.2f}"
                if check.current_price is not None
                else ""
            ),
            (
                f"{check.original_price / 100:.2f}"
                if check.original_price is not None
                else ""
            ),
            check.seller_name or "",
            (
                ""
                if check.seller_rating is None
                else format_rating(check.seller_rating, check.seller_rating_scale)
            ),
            check.stock_status or "",
            "" if check.checked_at is None else format_time(check.checked_at),
            check.error_code or "",
            check.offer_url or "",
            check.url,
        )
        for check in checks
    ]
    return csv_bytes(headers, rows)


def _chart_time(value: datetime) -> str:
    # UTC ekseni tarayıcıdan etkilenmesin; yalnız çizimde İstanbul duvar saati.
    return value.astimezone(ISTANBUL).replace(tzinfo=timezone.utc).isoformat()


def history_rows(points: tuple[HistoryResponse, ...]) -> list[dict]:
    rows = []
    segment = -1
    previous = None
    for index, point in enumerate(points):
        connected = False
        if (
            previous is not None
            and previous.best_price is not None
            and point.best_price is not None
            and not previous.partial
            and not point.partial
            and set(previous.planned_listing_ids) == set(point.planned_listing_ids)
            and previous.best_checked_at is not None
            and point.best_checked_at is not None
        ):
            gap = point.best_checked_at - previous.best_checked_at
            connected = timedelta(0) < gap <= timedelta(hours=18)
        if not connected:
            segment += 1
        rows.append(
            {
                "istanbul_time": _chart_time(point.run_started_at),
                "price_tl": (
                    point.best_price / 100 if point.best_price is not None else None
                ),
                "price_kurus": point.best_price,
                "price_text": format_money(point.best_price),
                "checked_text": format_time(point.best_checked_at),
                "run_text": format_time(point.run_started_at),
                "coverage": f"{point.answered_pages}/{point.planned_pages}",
                "scope": "Kısmi kapsam" if point.partial else "Tam kapsam",
                "sequence": index,
                "segment": segment,
            }
        )
        previous = point
    return rows


def market_rows(points: tuple[MarketResponse, ...]) -> list[dict]:
    rows = []
    segment = -1
    previous = None
    for index, point in enumerate(points):
        if not (
            previous is not None
            and previous.price_kurus is not None
            and point.price_kurus is not None
            and point.day - previous.day == timedelta(days=1)
        ):
            segment += 1
        rows.append(
            {
                "day": point.day.isoformat(),
                "price_tl": (
                    point.price_kurus / 100 if point.price_kurus is not None else None
                ),
                "price_kurus": point.price_kurus,
                "price_text": format_money(point.price_kurus),
                "day_text": format_day(point.day),
                "sequence": index,
                "segment": segment,
            }
        )
        previous = point
    return rows


def price_chart(
    rows: list[dict],
    *,
    market: bool = False,
    reference_lines: tuple[tuple[str, float, str], ...] = (),
) -> alt.LayerChart:
    field = "day" if market else "istanbul_time"
    color = "#0f766e" if market else "#2563eb"
    times = [
        datetime.fromisoformat(row[field]).replace(tzinfo=timezone.utc).timestamp()
        * 1000
        for row in rows
    ]
    prices = [row["price_tl"] for row in rows if row["price_tl"] is not None]
    ref_prices = [value for _, value, _ in reference_lines]
    all_prices = prices + ref_prices
    # Streamlit satırları ayrı yükler; eksenler boş ilk çizimde de tanımlı olmalı.
    # Sabit ifade, tek tarihli katmanlarda iki sınırın teke düşmesini önler.
    time_domain = (
        alt.ExprRef(expr=f"[{min(times)}, {max(times)}]") if times else alt.Undefined
    )
    price_domain = [min(all_prices), max(all_prices)] if all_prices else alt.Undefined
    long_own_span = (
        not market and len(times) >= 2 and (max(times) - min(times)) > 45 * 86_400_000
    )
    axis_format = "%d.%m.%Y" if (market or long_own_span) else "%d.%m %H:%M"
    tooltip = (
        [alt.Tooltip("day_text:N", title="Gün")]
        if market
        else [
            alt.Tooltip("run_text:N", title="Tur başlangıcı (İstanbul)"),
            alt.Tooltip("checked_text:N", title="Fiyat kontrolü (İstanbul)"),
            alt.Tooltip("coverage:N", title="Cevaplanan / planlanan"),
            alt.Tooltip("scope:N", title="Kapsam"),
        ]
    ) + [alt.Tooltip("price_text:N", title="Fiyat")]
    base = alt.Chart(alt.Data(values=rows)).encode(
        x=alt.X(
            f"{field}:T",
            title="Gün" if market else "Tur başlangıcı (İstanbul)",
            scale=alt.Scale(type="utc", domain=time_domain),
            axis=alt.Axis(format=axis_format),
        ),
        y=alt.Y(
            "price_tl:Q",
            title="Fiyat (TL)",
            scale=alt.Scale(zero=False, nice=True, domain=price_domain),
            axis=alt.Axis(
                labelExpr="replace(format(datum.value, ',.0f'), /,/g, '.') + ' TL'"
            ),
        ),
        tooltip=tooltip,
    )
    line = base.mark_line(
        color=color, strokeWidth=2.2, invalid="break-paths-show-domains"
    ).encode(detail="segment:N", order="sequence:Q")
    point_size = 24 if market and len(rows) > 60 else 55
    point_opacity = 0.75 if market and len(rows) > 60 else 1.0
    dots = base.mark_point(
        filled=True, size=point_size, opacity=point_opacity, color=color
    )
    if not market:
        dots = dots.encode(
            shape=alt.Shape(
                "scope:N",
                title="Kapsam",
                scale=alt.Scale(
                    domain=["Tam kapsam", "Kısmi kapsam"], range=["circle", "diamond"]
                ),
            )
        )
    hover = alt.selection_point(
        name="hover",
        nearest=True,
        on="pointerover",
        fields=[field],
        empty=False,
    )
    highlight = (
        base.mark_point(filled=False, size=130, strokeWidth=2.5, color=color)
        .encode(opacity=alt.condition(hover, alt.value(1), alt.value(0)))
        .add_params(hover)
    )
    layers: list[alt.Chart] = [line, dots, highlight]
    for label, value, ref_color in reference_lines:
        ref_data = alt.Data(
            values=[
                {
                    "ref_price": value,
                    "ref_label": f"{label}: {format_money(round(value * 100))}",
                }
            ]
        )
        ref_rule = (
            alt.Chart(ref_data)
            .mark_rule(color=ref_color, strokeDash=[6, 4], strokeWidth=1.5, opacity=0.8)
            .encode(
                y=alt.Y(
                    "ref_price:Q",
                    scale=alt.Scale(zero=False, nice=True, domain=price_domain),
                ),
                tooltip=[alt.Tooltip("ref_label:N", title="Referans")],
            )
        )
        layers.append(ref_rule)
    return alt.layer(*layers).properties(height=320).interactive()


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    total = int(round(seconds))
    minutes, secs = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours} sa {minutes} dk"
    if minutes:
        return f"{minutes} dk {secs} sn"
    return f"{secs} sn"


def top_drops(
    items: tuple[ProductSummaryItem, ...], limit: int = 5
) -> tuple[ProductSummaryItem, ...]:
    """Karşılaştırılabilir önceki tura göre fiyatı düşenleri % düşüşe göre sıralar."""
    drops = [
        item
        for item in items
        if item.state == "offer"
        and item.comparable_with_previous
        and item.price_change_kurus is not None
        and item.price_change_kurus < 0
        and item.price_change_pct is not None
    ]
    drops.sort(
        key=lambda item: (
            item.price_change_pct,
            item.price_change_kurus,
            item.product.product_key,
        )
    )
    return tuple(drops[:limit])


def nearest_lows(
    items: tuple[ProductSummaryItem, ...], limit: int = 5
) -> tuple[tuple[ProductSummaryItem, float], ...]:
    """30 günlük tam kapsamlı dibe yüzdesel olarak en yakın teklifleri sıralar."""
    candidates: list[tuple[ProductSummaryItem, float]] = []
    for item in items:
        if (
            item.state == "offer"
            and item.best_price is not None
            and item.low_30d_price is not None
            and item.low_30d_price > 0
        ):
            above_pct = (
                (item.best_price - item.low_30d_price) / item.low_30d_price
            ) * 100
            candidates.append((item, above_pct))
    candidates.sort(
        key=lambda pair: (
            pair[1],
            pair[0].best_price or 0,
            pair[0].product.product_key,
        )
    )
    return tuple(candidates[:limit])


def summary_table_rows(items: tuple[ProductSummaryItem, ...]) -> list[dict]:
    rows: list[dict] = []
    for item in items:
        above_low = (
            round(
                ((item.best_price - item.low_30d_price) / item.low_30d_price) * 100, 1
            )
            if item.best_price is not None
            and item.low_30d_price is not None
            and item.low_30d_price > 0
            else None
        )
        checked = (
            item.checked_at.astimezone(ISTANBUL).replace(tzinfo=None)
            if item.checked_at is not None
            else None
        )
        rows.append(
            {
                "Anahtar": item.product.product_key,
                "Telefon": item.product.name,
                "Marka": item.product.brand,
                "Depolama (GB)": item.product.storage_gb,
                "Durum": STATE_LABELS.get(item.state, item.state),
                "Fiyat (TL)": (
                    item.best_price / 100 if item.best_price is not None else None
                ),
                "Değişim (%)": item.price_change_pct,
                "30g dip (TL)": (
                    item.low_30d_price / 100 if item.low_30d_price is not None else None
                ),
                "Dipten fark (%)": above_low,
                "Platform": item.platform_name or "—",
                "Satıcı": item.seller_name or "—",
                "Stok": item.stock_status or "—",
                "Kapsam": f"{item.answered_pages}/{item.planned_pages}",
                "Bayat": "Evet" if item.is_stale else "Hayır",
                "Son kontrol (İstanbul)": checked,
            }
        )
    return rows


def summary_csv(items: tuple[ProductSummaryItem, ...]) -> bytes:
    headers = (
        "product_key",
        "telefon",
        "marka",
        "depolama_gb",
        "durum",
        "fiyat_tl",
        "fiyat_kurus",
        "degisim_kurus",
        "degisim_yuzde",
        "dip_30g_tl",
        "platform",
        "satici",
        "stok",
        "cevaplanan",
        "planlanan",
        "bayat",
        "son_kontrol_istanbul",
    )
    rows = [
        (
            item.product.product_key,
            item.product.name,
            item.product.brand,
            item.product.storage_gb,
            STATE_LABELS.get(item.state, item.state),
            f"{item.best_price / 100:.2f}" if item.best_price is not None else "",
            "" if item.best_price is None else item.best_price,
            "" if item.price_change_kurus is None else item.price_change_kurus,
            "" if item.price_change_pct is None else f"{item.price_change_pct:.2f}",
            f"{item.low_30d_price / 100:.2f}" if item.low_30d_price is not None else "",
            item.platform_name or "",
            item.seller_name or "",
            item.stock_status or "",
            item.answered_pages,
            item.planned_pages,
            "Evet" if item.is_stale else "Hayır",
            "" if item.checked_at is None else format_time(item.checked_at),
        )
        for item in items
    ]
    return csv_bytes(headers, rows)


def comparison_table_rows(snapshots: tuple[ProductResponse, ...]) -> list[dict]:
    rows: list[dict] = []
    for snap in snapshots:
        offer = snap.best_offer
        stats = snap.statistics
        rows.append(
            {
                "Telefon": snap.product.name,
                "Durum": STATE_LABELS.get(snap.state, snap.state),
                "En ucuz (TL)": (
                    offer.current_price / 100 if offer is not None else None
                ),
                "Platform": offer.platform_name if offer is not None else "—",
                "30g dip (TL)": (
                    stats.low_30d.value / 100
                    if stats.low_30d.value is not None
                    else None
                ),
                "Kapsam zirvesi (TL)": (
                    stats.high_in_scope.value / 100
                    if stats.high_in_scope.value is not None
                    else None
                ),
                "Değişkenlik": stats.volatility_30d.value,
                "Kapsam": (
                    f"{snap.current.answered_pages}/{snap.current.planned_pages}"
                    if snap.current is not None
                    else "0/0"
                ),
            }
        )
    return rows


def comparison_csv(snapshots: tuple[ProductResponse, ...]) -> bytes:
    headers = (
        "product_key",
        "telefon",
        "durum",
        "en_ucuz_tl",
        "platform",
        "dip_30g_tl",
        "zirve_tl",
        "degiskenlik",
    )
    rows = [
        (
            snap.product.product_key,
            snap.product.name,
            STATE_LABELS.get(snap.state, snap.state),
            (
                f"{snap.best_offer.current_price / 100:.2f}"
                if snap.best_offer is not None
                else ""
            ),
            snap.best_offer.platform_name if snap.best_offer is not None else "",
            (
                f"{snap.statistics.low_30d.value / 100:.2f}"
                if snap.statistics.low_30d.value is not None
                else ""
            ),
            (
                f"{snap.statistics.high_in_scope.value / 100:.2f}"
                if snap.statistics.high_in_scope.value is not None
                else ""
            ),
            (
                ""
                if snap.statistics.volatility_30d.value is None
                else f"{snap.statistics.volatility_30d.value:.2f}"
            ),
        )
        for snap in snapshots
    ]
    return csv_bytes(headers, rows)


def comparison_chart(
    snapshots: tuple[ProductResponse, ...], *, normalized: bool = False
) -> alt.LayerChart | None:
    rows: list[dict] = []
    for snap in snapshots:
        series = history_rows(snap.history)
        first_price = next(
            (row["price_tl"] for row in series if row["price_tl"] is not None), None
        )
        if first_price is None or first_price <= 0:
            continue
        for row in series:
            price = row["price_tl"]
            value = (
                None
                if price is None
                else round((price / first_price) * 100, 2) if normalized else price
            )
            rows.append(
                {
                    "phone": snap.product.name,
                    "series_segment": f"{snap.product.product_key}:{row['segment']}",
                    "istanbul_time": row["istanbul_time"],
                    "value": value,
                    "price_text": row["price_text"],
                    "index_text": "—" if value is None else format_number(value),
                    "run_text": row["run_text"],
                    "sequence": row["sequence"],
                }
            )
    valid = [row["value"] for row in rows if row["value"] is not None]
    if not rows or not valid:
        return None
    y_title = "Endeks (İlk fiyat = 100)" if normalized else "Fiyat (TL)"
    y_axis = (
        alt.Axis()
        if normalized
        else alt.Axis(
            labelExpr="replace(format(datum.value, ',.0f'), /,/g, '.') + ' TL'"
        )
    )
    tooltip = [
        alt.Tooltip("phone:N", title="Telefon"),
        alt.Tooltip("run_text:N", title="Tur başlangıcı (İstanbul)"),
        alt.Tooltip("price_text:N", title="Fiyat"),
    ]
    if normalized:
        tooltip.append(alt.Tooltip("index_text:N", title="Endeks"))
    base = alt.Chart(alt.Data(values=rows)).encode(
        x=alt.X(
            "istanbul_time:T",
            title="Tur başlangıcı (İstanbul)",
            scale=alt.Scale(type="utc"),
            axis=alt.Axis(format="%d.%m %H:%M"),
        ),
        y=alt.Y(
            "value:Q",
            title=y_title,
            scale=alt.Scale(zero=False, nice=True),
            axis=y_axis,
        ),
        color=alt.Color("phone:N", title="Telefon"),
        tooltip=tooltip,
    )
    lines = base.mark_line(strokeWidth=2.2, invalid="break-paths-show-domains").encode(
        detail="series_segment:N", order="sequence:Q"
    )
    points = base.mark_point(filled=True, size=45)
    return (lines + points).properties(height=340).interactive()


def runs_table_rows(runs: tuple[RunSummaryItem, ...]) -> list[dict]:
    rows: list[dict] = []
    for run in runs:
        codes = ", ".join(f"{item.code}: {item.count}" for item in run.error_codes)
        rows.append(
            {
                "Tur": run.run_id,
                "Tetik": TRIGGER_LABELS.get(run.trigger, run.trigger),
                "Durum": RUN_STATUS_LABELS.get(run.status, run.status),
                "Başlangıç (İstanbul)": run.started_at.astimezone(ISTANBUL).replace(
                    tzinfo=None
                ),
                "Süre": format_duration(run.duration_seconds),
                "Planlanan": run.planned_count,
                "Teklif": run.offer_count,
                "Tükendi": run.sold_out_count,
                "Hata": run.error_count,
                "Kontrolsüz": run.unchecked_count,
                "Hata kodları": codes or "—",
            }
        )
    return rows


def runs_chart(runs: tuple[RunSummaryItem, ...]) -> alt.Chart | None:
    if not runs:
        return None
    rows: list[dict] = []
    for run in reversed(runs):
        label = f"#{run.run_id}"
        for category, count in (
            ("Teklif", run.offer_count),
            ("Tükendi", run.sold_out_count),
            ("Hata", run.error_count),
        ):
            rows.append(
                {
                    "run_label": label,
                    "run_id": run.run_id,
                    "category": category,
                    "count": count,
                }
            )
    return (
        alt.Chart(alt.Data(values=rows))
        .mark_bar()
        .encode(
            x=alt.X("run_label:N", sort=alt.SortField("run_id"), title="Tur"),
            y=alt.Y("count:Q", title="Sayfa sayısı"),
            color=alt.Color(
                "category:N",
                title="Sonuç",
                scale=alt.Scale(
                    domain=["Teklif", "Tükendi", "Hata"],
                    range=["#16a34a", "#94a3b8", "#dc2626"],
                ),
            ),
            tooltip=[
                alt.Tooltip("run_label:N", title="Tur"),
                alt.Tooltip("category:N", title="Sonuç"),
                alt.Tooltip("count:Q", title="Sayfa"),
            ],
        )
        .properties(height=280)
    )
