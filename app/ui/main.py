"""Yerel API'nin doğrulanmış verilerini gösteren 4 görünümlü Streamlit ekranı."""

from collections import Counter
from collections.abc import Callable
import os

import streamlit as st

from app.api.schemas import (
    ListingResponse,
    PredictionResponse,
    ProductResponse,
    StatusResponse,
)
from app.delivery.state import DeliveryState, load_state
from app.ui.api_client import ApiClient, ApiClientError
from app.ui.presentation import (
    PREDICTION_REASONS,
    STATE_LABELS,
    check_table_rows,
    checks_csv,
    comparison_chart,
    comparison_csv,
    comparison_table_rows,
    format_day,
    format_money,
    format_number,
    format_percent,
    format_price_delta,
    format_probability,
    format_rating,
    format_time,
    history_csv,
    history_rows,
    market_csv,
    market_rows,
    nearest_lows,
    platform_summaries,
    price_chart,
    range_position,
    reason_text,
    runs_chart,
    runs_table_rows,
    summary_csv,
    summary_table_rows,
    top_drops,
)

DAYS = (7, 30, 90, 366)
VIEW_DETAIL = "📱 Telefon Detayı"
VIEW_OVERVIEW = "🏠 Genel Bakış & Fırsatlar"
VIEW_COMPARE = "⚖️ Karşılaştırma"
VIEW_SYSTEM = "🛠️ Sistem Durumu"
VIEWS = (VIEW_DETAIL, VIEW_OVERVIEW, VIEW_COMPARE, VIEW_SYSTEM)


def _load_delivery_state() -> tuple[bool, DeliveryState | None]:
    path = os.getenv("DELIVERY_MANIFEST_PATH")
    if not path:
        return False, None
    try:
        return True, load_state(path)
    except (OSError, ValueError):
        return True, None


def _delivery_notice() -> tuple[bool, DeliveryState | None]:
    configured, state = _load_delivery_state()
    if not configured:
        return False, None
    if state is None:
        st.warning(
            "Teslim kopyası · Veri aktarım tarihi doğrulanamıyor. "
            "Otomatik veri toplama yapılmaz."
        )
        return True, None
    st.info(
        f"Teslim kopyası · Veri aktarımı: {format_time(state.captured_at)} "
        "· İstanbul · "
        "Otomatik veri toplama yapılmaz."
    )
    if state.database.endswith("_test"):
        st.warning("Test verisi — gerçek fiyatlar değildir.")
    return True, state


def _open_product_detail(product_key: str) -> None:
    st.session_state["selected_product"] = product_key
    st.session_state["_product"] = product_key
    st.session_state["_view"] = VIEW_DETAIL


def _stock_badge(stock: str | None) -> None:
    if stock == "Stokta Var":
        st.badge("Stokta Var", color="green")
    elif stock == "Kritik Stok":
        st.badge("Kritik Stok", color="orange")
    elif stock == "Tükendi":
        st.badge("Tükendi", color="red")
    else:
        st.badge("Stok: Bilinmiyor", color="gray")


def _run_status(status: StatusResponse) -> None:
    with st.expander("Sistem turu · seçilen telefonun sonucundan ayrı"):
        if status.running is None:
            st.markdown("Kayıtlı çalışan tur yok.")
        else:
            st.markdown(
                f"Kayıtlı çalışan tur: {status.running.run_id} · "
                f"başlangıç: {format_time(status.running.started_at)}"
            )
        if status.completed is None:
            st.markdown("Tamamlanmış global tur yok.")
        else:
            st.markdown(
                f"Son tamamlanmış global tur: {status.completed.run_id} · "
                f"kapanış: {format_time(status.completed.finished_at)}"
            )


def _offer_details(offer: ListingResponse) -> None:
    _stock_badge(offer.stock_status)
    rating = format_rating(offer.seller_rating, offer.seller_rating_scale)
    st.markdown(
        f"**{offer.platform_name}** · Satıcı: {offer.seller_name or 'Bilinmiyor'}  \n"
        f"Satıcı puanı: {rating} · Renk: {offer.color or '—'}  \n"
        f"Stok: {offer.stock_status or 'Bilinmiyor'}"
    )
    st.caption(f"Fiyat kontrolü: {format_time(offer.checked_at)} · İstanbul")


def _platform_comparison(snapshot: ProductResponse) -> None:
    overall = snapshot.best_offer.current_price if snapshot.best_offer else None
    summaries = platform_summaries(snapshot.checks, overall)
    st.markdown("**Platform karşılaştırması**")
    if not summaries:
        st.caption("Son turda platform verisi bulunmuyor.")
        return
    for item in summaries:
        with st.container(border=True):
            if item.best_offer is not None:
                diff_text = (
                    "En ucuz"
                    if item.diff_from_overall == 0
                    else (
                        format_money(item.diff_from_overall, signed=True)
                        if item.diff_from_overall is not None
                        else ""
                    )
                )
                badge_color = "green" if item.diff_from_overall == 0 else "blue"
                st.markdown(
                    f"**{item.platform_name}** — "
                    f"**{format_money(item.best_offer.current_price)}**"
                )
                if diff_text:
                    st.badge(diff_text, color=badge_color)
                st.caption(
                    f"Satıcı: {item.best_offer.seller_name or 'Bilinmiyor'} · "
                    f"Teklif: {item.offer_pages}/{item.total_pages} sayfa"
                )
            else:
                st.markdown(f"**{item.platform_name}** — Teklif yok")
                st.caption(
                    f"Tükendi: {item.sold_out_pages} · Hata: {item.error_pages} · "
                    f"Toplam: {item.total_pages} sayfa"
                )


def _current(snapshot: ProductResponse) -> None:
    current = snapshot.current
    with st.container(border=True):
        st.subheader("🏷️ Güncel sonuç")
        left, right = st.columns([3, 2], gap="large")
        with left:
            if snapshot.state == "offer" and snapshot.best_offer is not None:
                offer = snapshot.best_offer
                delta = None
                delta_color = "off"
                delta_arrow = "off"
                if (
                    current is not None
                    and current.comparable_with_previous
                    and current.previous_best_price
                ):
                    difference = offer.current_price - current.previous_best_price
                    delta = format_price_delta(
                        offer.current_price, current.previous_best_price
                    )
                    if difference < 0:
                        delta_color, delta_arrow = "green", "down"
                    elif difference > 0:
                        delta_color, delta_arrow = "red", "up"
                st.metric(
                    "Takip edilen en ucuz teklif",
                    format_money(offer.current_price),
                    delta=delta,
                    delta_color=delta_color,
                    delta_arrow=delta_arrow,
                )
                if delta is not None:
                    st.caption("Değişim: önceki karşılaştırılabilir ürün turuna göre.")
                else:
                    st.caption("Önceki turla fiyat karşılaştırması bulunmuyor.")
                _offer_details(offer)
                if offer.original_price is not None:
                    st.caption(
                        "Satıcının belirttiği eski fiyat: "
                        f"{format_money(offer.original_price)}"
                    )
                if offer.stock_status == "Kritik Stok":
                    st.warning("Kaynak kritik stok bildiriyor.")
                if snapshot.is_stale:
                    st.warning("Bu teklifin kontrolü en az 18 saat önce yapıldı.")
                if offer.offer_url is not None:
                    st.link_button("Satıcı teklifini aç", offer.offer_url)
                else:
                    st.link_button("Ürün sayfasını aç", offer.url)
                    st.caption(
                        "Bu kayıtta satıcıya özel bağlantı bulunmuyor; "
                        "genel ürün sayfası açılır."
                    )
            elif snapshot.state == "sold_out":
                st.info("Takip edilen bütün sayfalarda stok yok.")
            elif snapshot.state == "unverified":
                st.warning("Son tamamlanmış turda fiyat doğrulanamadı.")
            else:
                st.info("Bu telefon için tamamlanmış toplama turu bulunmuyor.")
        with right:
            _platform_comparison(snapshot)
        if current is not None:
            st.caption(
                f"Ürün turu: {current.run_id} · Son kontrol: "
                f"{format_time(current.last_checked_at)} · İstanbul"
            )
            st.markdown(
                f"Cevaplanan (fiyat/stok): **{current.answered_pages}/"
                f"{current.planned_pages}** · Hata: **{current.error_pages}** · "
                f"Kontrol edilmeyen: **{current.unchecked_pages}**"
            )
            if current.partial:
                st.warning("Kısmi kapsam: bütün planlanan sayfalar cevaplanmadı.")
        previous = snapshot.last_successful_offer
        if previous is not None and (
            snapshot.best_offer is None or previous != snapshot.best_offer
        ):
            with st.expander("Son başarılı teklif · güncel fiyatın yerine kullanılmaz"):
                st.metric("Son başarılı fiyat", format_money(previous.current_price))
                _offer_details(previous)


def _prediction(
    response: PredictionResponse | None, error: ApiClientError | None
) -> None:
    with st.container(border=True):
        st.subheader("🔮 İndirim olasılığı")
        if error is not None:
            st.warning("Tahmin şu anda alınamıyor.")
            st.caption(error.message)
            st.caption(
                "Sonraki yenilemede yeniden denenecek; önceki olasılık gösterilmiyor."
            )
            return
        if response is None:
            return
        if response.state != "available":
            titles = {
                "closed": "Tahmin gösterimi kapalı.",
                "unavailable": "Güncel tahmin kaydı bekleniyor.",
                "insufficient_data": "Bu telefon için tahmin verisi yeterli değil.",
            }
            st.info(titles[response.state])
            for reason in response.reasons:
                st.caption(PREDICTION_REASONS[reason])
            if response.state == "unavailable":
                st.caption("Önceki günün olasılığı gösterilmez.")
        elif response.forecast is not None:
            forecast = response.forecast
            st.metric(
                "Belirtilen dönemde en az %5 düşüş olasılığı",
                format_probability(forecast.probability),
            )
            st.caption("Takip edilen başlangıç sayfaları kapsamında en az %5 düşüş.")
            start, period = st.columns(2)
            with start:
                st.markdown(
                    f"Başlangıç fiyatı: {format_money(forecast.reference_price_kurus)}"
                    f"  \nBaşlangıç günü: {format_day(forecast.anchor_day)}  \n"
                    f"Akşam turu: {format_time(forecast.anchor_at)} · İstanbul"
                )
            with period:
                st.markdown(
                    f"Tahmin dönemi: {format_day(forecast.target_start)} — "
                    f"{format_day(forecast.target_end)}  \n"
                    f"Başlangıç kapsamı: {forecast.listing_count} sayfa"
                )
            model_name = {"r2_platt": "R2 + Platt"}.get(
                forecast.model_name, forecast.model_name
            )
            st.caption(
                f"Model: {model_name} · Tahmin kaydı: "
                f"{format_time(forecast.recorded_at)} · İstanbul"
            )
            st.caption("Grafik aralığı seçimi tahmin dönemini değiştirmez.")
        st.caption(f"Tahmin kontrolü: {format_time(response.generated_at)} · İstanbul")


def _statistics(snapshot: ProductResponse) -> None:
    st.subheader("📊 Fiyat istatistikleri")
    statistics = snapshot.statistics
    indicators = (
        ("30 günlük gözlenen dip", statistics.low_30d, False),
        ("Mevcut kapsam döneminin zirvesi", statistics.high_in_scope, False),
        ("Fiyat değişkenliği", statistics.volatility_30d, True),
    )
    for column, (label, indicator, volatility) in zip(st.columns(3), indicators):
        with column:
            value = (
                format_number(indicator.value)
                if volatility
                else format_money(indicator.value)
            )
            st.metric(label, value, border=True)
            if indicator.reasons:
                st.caption(reason_text(indicator.reasons))
            st.caption(f"Fiyat gözlemi: {indicator.observations}")
            if volatility:
                st.caption(
                    f"Geçerli geçiş: {indicator.transitions} · Gün: {indicator.days}"
                )
    current_price = (
        snapshot.best_offer.current_price if snapshot.best_offer is not None else None
    )
    position = range_position(
        current_price, statistics.low_30d.value, statistics.high_in_scope.value
    )
    if position is not None:
        ratio, above_low_pct = position
        st.progress(
            ratio,
            text=(
                f"Dip–zirve konumu: {format_percent(ratio * 100)} "
                f"(30g dipten {format_percent(above_low_pct, signed=True)})"
            ),
        )
    with st.expander("İstatistik dönemleri ve anlamı"):
        st.markdown(f"Aynı kapsam dönemindeki tur sayısı: **{statistics.scope_runs}**")
        for label, indicator, _ in indicators:
            st.markdown(
                f"**{label}:** {format_time(indicator.period_started_at)} — "
                f"{format_time(indicator.period_ended_at)} (İstanbul)"
            )
        st.caption(
            "Değişkenlik: log fiyat değişimlerinin örnek standart sapması × 100; "
            "yıllıklaştırılmaz. Grafik aralığı bu istatistikleri değiştirmez."
        )


def _checks(snapshot: ProductResponse) -> None:
    with st.expander("Planlanan bütün sayfaların sonuçları"):
        if not snapshot.checks:
            st.info("Kayıtlı sayfa sonucu bulunmuyor.")
            return
        best_listing_id = (
            snapshot.best_offer.listing_id if snapshot.best_offer is not None else None
        )
        st.dataframe(
            check_table_rows(snapshot.checks, best_listing_id),
            hide_index=True,
            width="stretch",
            column_config={
                "Fiyat (TL)": st.column_config.NumberColumn(
                    "Fiyat (TL)", format="%.2f TL"
                ),
                "Eski fiyat (TL)": st.column_config.NumberColumn(
                    "Eski fiyat (TL)", format="%.2f TL"
                ),
                "Kontrol (İstanbul)": st.column_config.DatetimeColumn(
                    "Kontrol (İstanbul)", format="DD.MM.YYYY HH:mm:ss"
                ),
                "Teklif adresi": st.column_config.LinkColumn(
                    "Teklif adresi", display_text="Teklifi aç"
                ),
                "Ürün adresi": st.column_config.LinkColumn(
                    "Ürün adresi", display_text="Ürünü aç"
                ),
            },
        )
        st.download_button(
            "Sayfa sonuçlarını CSV indir",
            data=checks_csv(snapshot.checks),
            file_name=f"{snapshot.product.product_key}_sayfalar.csv",
            mime="text/csv",
            key="download_checks_csv",
        )
        st.caption(
            "Fiyat, satıcı ve stok tur sonucudur. Adres, renk ve etkinlik "
            "mevcut katalog bilgisidir; geçmiş katalog değeri değildir."
        )


def _histories(snapshot: ProductResponse, history_days: int, cimri_days: int) -> None:
    key = snapshot.product.product_key
    own_head, own_select = st.columns([4, 1], vertical_alignment="bottom")
    with own_head:
        st.subheader("📈 Kendi fiyat geçmişimiz")
    with own_select:
        if "_history_days" not in st.session_state:
            st.session_state["_history_days"] = history_days
        chosen_history = st.selectbox(
            "Kendi grafiğimiz · gün", DAYS, key="_history_days"
        )
        st.session_state["history_days"] = chosen_history
    st.caption(
        f"Son kayıtlı ürün turundan geriye {history_days} gün. "
        "Kısmi kapsam elmasla gösterilir; eksik fiyat ve uzun boşluklar bağlanmaz."
    )
    if not snapshot.history:
        st.info("Kendi fiyat geçmişimiz bulunmuyor.")
    elif all(point.best_price is None for point in snapshot.history):
        st.info("Seçilen aralıkta kayıtlı turlar var; fiyat gözlemi bulunmuyor.")
    else:
        refs: list[tuple[str, float, str]] = []
        if snapshot.statistics.low_30d.value is not None:
            refs.append(("30g dip", snapshot.statistics.low_30d.value / 100, "#16a34a"))
        if snapshot.statistics.high_in_scope.value is not None:
            refs.append(
                (
                    "Kapsam zirvesi",
                    snapshot.statistics.high_in_scope.value / 100,
                    "#dc2626",
                )
            )
        st.altair_chart(
            price_chart(history_rows(snapshot.history), reference_lines=tuple(refs)),
            width="stretch",
            key="own_history_chart",
        )
        st.download_button(
            "Kendi geçmişini CSV indir",
            data=history_csv(snapshot.history),
            file_name=f"{key}_fiyat_gecmisi.csv",
            mime="text/csv",
            key="download_own_csv",
        )

    cimri_head, cimri_select = st.columns([4, 1], vertical_alignment="bottom")
    with cimri_head:
        st.subheader("📅 Cimri geçmişi · ayrı kaynak")
    with cimri_select:
        if "_cimri_days" not in st.session_state:
            st.session_state["_cimri_days"] = cimri_days
        chosen_cimri = st.selectbox("Cimri grafiği · gün", DAYS, key="_cimri_days")
        st.session_state["cimri_days"] = chosen_cimri
    if not snapshot.cimri_history:
        st.info("Cimri geçmişi bulunmuyor")
        return
    points = snapshot.cimri_history
    st.caption(
        f"Son kayıtlı günden geriye {cimri_days} gün · "
        f"{format_day(points[0].day)} — {format_day(points[-1].day)} · "
        f"Eksik fiyat: {sum(point.price_kurus is None for point in points)}"
    )
    if all(point.price_kurus is None for point in points):
        st.info("Seçilen Cimri aralığında fiyatlar eksik.")
    else:
        st.altair_chart(
            price_chart(market_rows(points), market=True),
            width="stretch",
            key="cimri_history_chart",
        )
        st.download_button(
            "Cimri geçmişini CSV indir",
            data=market_csv(points),
            file_name=f"{key}_cimri_gecmisi.csv",
            mime="text/csv",
            key="download_cimri_csv",
        )
    st.caption(
        "Cimri'nin bir defalık kaydedilmiş geçmişidir; kendi toplama serimizle "
        "birleştirilmez. Tekrarlanan fiyatlar ayrı ölçüm yapıldığını kanıtlamaz."
    )


def _detail_view(client_factory: Callable[[], ApiClient]) -> None:
    controls_rendered = False
    try:
        with client_factory() as client:
            products = client.list_products()
            status = client.get_status()
            if not products:
                st.info("Etkin telefon bulunmuyor.")
                _run_status(status)
                st.button("Yenile", key="refresh")
                return
            names = {product.product_key: product.name for product in products}
            previous = st.session_state.get("selected_product")
            if st.session_state.get("_product") not in names:
                st.session_state["_product"] = (
                    previous if previous in names else products[0].product_key
                )
            if previous is not None and previous not in names:
                st.info(
                    "Seçilen telefon artık etkin listede değil; ilk telefon seçildi."
                )
            selector, refresh = st.columns([5, 1], vertical_alignment="bottom")
            with selector:
                selected = st.selectbox(
                    "Telefon",
                    tuple(names),
                    format_func=names.__getitem__,
                    key="_product",
                )
            with refresh:
                st.button("Yenile", key="refresh", width="stretch", type="primary")
            controls_rendered = True
            st.session_state["selected_product"] = selected
            history_days = int(
                st.session_state.get(
                    "_history_days", st.session_state.get("history_days", 30)
                )
            )
            cimri_days = int(
                st.session_state.get(
                    "_cimri_days", st.session_state.get("cimri_days", 366)
                )
            )
            st.session_state["history_days"] = history_days
            st.session_state["cimri_days"] = cimri_days
            snapshot = client.get_product(selected, history_days, cimri_days)
            prediction, prediction_error = None, None
            try:
                prediction = client.get_prediction(selected)
            except ApiClientError as error:
                prediction_error = error
        _run_status(status)
        _current(snapshot)
        _prediction(prediction, prediction_error)
        _statistics(snapshot)
        _histories(snapshot, history_days, cimri_days)
        _checks(snapshot)
        st.caption(f"API cevabı: {format_time(snapshot.generated_at)} · İstanbul")
    except ApiClientError as error:
        st.error(error.message)
        st.caption("Yenilemede yeniden denenecek; önceki fiyatlar gösterilmiyor.")
        if not controls_rendered:
            st.button("Yenile", key="refresh")


def _overview_view(client_factory: Callable[[], ApiClient]) -> None:
    try:
        with client_factory() as client:
            summary = client.get_products_summary()
            status = client.get_status()
    except ApiClientError as error:
        st.error(error.message)
        st.caption("Yenilemede yeniden denenecek; önceki veriler gösterilmiyor.")
        st.button("Yenile", key="refresh_overview")
        return

    items = summary.items
    _run_status(status)
    if not items:
        st.info("Etkin telefon bulunmuyor.")
        return

    offers = [item for item in items if item.state == "offer"]
    sold_out = sum(item.state == "sold_out" for item in items)
    unverified = sum(item.state in ("unverified", "no_history") for item in items)
    stale = sum(bool(item.is_stale) for item in items)
    platform_counts = Counter(
        item.platform_name for item in offers if item.platform_name
    )
    platform_text = (
        " · ".join(f"{name}: {cnt}" for name, cnt in platform_counts.most_common())
        or "—"
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Etkin telefon", len(items), border=True)
    k2.metric("Güncel teklifli", len(offers), border=True)
    k3.metric("Tükendi / Doğrulanamadı", f"{sold_out} / {unverified}", border=True)
    k4.metric("Bayat (≥18 sa)", stale, border=True)
    st.caption(f"En ucuz teklif platform dağılımı: {platform_text}")

    drops_col, lows_col = st.columns(2, gap="large")
    with drops_col:
        st.subheader("📉 En çok düşenler")
        drops = top_drops(items)
        if not drops:
            st.info("Önceki karşılaştırılabilir tura göre fiyatı düşen telefon yok.")
        else:
            for item in drops:
                with st.container(border=True):
                    info_col, btn_col = st.columns([4, 1], vertical_alignment="center")
                    with info_col:
                        st.markdown(
                            f"**{item.product.name}**  \n"
                            f"{format_money(item.best_price)} · "
                            f"{format_money(item.price_change_kurus, signed=True)} "
                            f"({format_percent(item.price_change_pct, signed=True)}) · "
                            f"{item.platform_name or '—'}"
                        )
                    with btn_col:
                        st.button(
                            "Detay",
                            key=f"drop_{item.product.product_key}",
                            on_click=_open_product_detail,
                            args=(item.product.product_key,),
                            width="stretch",
                        )

    with lows_col:
        st.subheader("🎯 30 günlük dibe en yakınlar")
        lows = nearest_lows(items)
        if not lows:
            st.info("30 günlük tam kapsamlı dip verisi bulunan teklif yok.")
        else:
            for item, above_pct in lows:
                with st.container(border=True):
                    info_col, btn_col = st.columns([4, 1], vertical_alignment="center")
                    with info_col:
                        badge = (
                            "30g dipte"
                            if above_pct <= 0.05
                            else f"Dipten {format_percent(above_pct, signed=True)}"
                        )
                        st.markdown(
                            f"**{item.product.name}**  \n"
                            f"{format_money(item.best_price)} · {badge} · "
                            f"{item.platform_name or '—'}"
                        )
                    with btn_col:
                        st.button(
                            "Detay",
                            key=f"low_{item.product.product_key}",
                            on_click=_open_product_detail,
                            args=(item.product.product_key,),
                            width="stretch",
                        )

    st.subheader("📋 Katalog tarayıcı")
    brands = sorted({item.product.brand for item in items})
    storages = sorted({item.product.storage_gb for item in items})
    f1, f2, f3, f4, f5 = st.columns([2, 2, 1.5, 1.5, 1.5])
    query = f1.text_input("Model ara", key="_ov_query", placeholder="ör. iPhone 16")
    chosen_brands = f2.multiselect("Marka", brands, key="_ov_brands")
    chosen_storages = f3.multiselect("Depolama (GB)", storages, key="_ov_storages")
    state_options = ("Tümü", "Teklif", "Tükendi", "Doğrulanamadı", "Tur yok", "Bayat")
    chosen_state = f4.selectbox("Durum", state_options, key="_ov_state")
    max_budget = f5.number_input(
        "Üst bütçe (TL, 0=yok)", min_value=0, step=5000, value=0, key="_ov_budget"
    )

    filtered = []
    q_norm = query.strip().casefold()
    for item in items:
        if q_norm and q_norm not in item.product.name.casefold():
            continue
        if chosen_brands and item.product.brand not in chosen_brands:
            continue
        if chosen_storages and item.product.storage_gb not in chosen_storages:
            continue
        if chosen_state == "Bayat":
            if not item.is_stale:
                continue
        elif chosen_state != "Tümü":
            if STATE_LABELS.get(item.state) != chosen_state:
                continue
        if max_budget > 0:
            if item.best_price is None or item.best_price > max_budget * 100:
                continue
        filtered.append(item)

    filtered_tuple = tuple(filtered)
    st.caption(f"Gösterilen: {len(filtered_tuple)} / {len(items)} etkin telefon.")
    if not filtered_tuple:
        st.info("Seçilen filtrelere uyan telefon bulunmuyor.")
    else:
        rows = summary_table_rows(filtered_tuple)
        selection = st.dataframe(
            rows,
            hide_index=True,
            width="stretch",
            on_select="rerun",
            selection_mode="single-row",
            key="overview_table",
            column_order=(
                "Telefon",
                "Durum",
                "Fiyat (TL)",
                "Değişim (%)",
                "30g dip (TL)",
                "Dipten fark (%)",
                "Platform",
                "Satıcı",
                "Stok",
                "Kapsam",
                "Son kontrol (İstanbul)",
            ),
            column_config={
                "Fiyat (TL)": st.column_config.NumberColumn(
                    "Fiyat (TL)", format="%.2f TL"
                ),
                "Değişim (%)": st.column_config.NumberColumn(
                    "Değişim (%)", format="%.2f%%"
                ),
                "30g dip (TL)": st.column_config.NumberColumn(
                    "30g dip (TL)", format="%.2f TL"
                ),
                "Dipten fark (%)": st.column_config.NumberColumn(
                    "Dipten fark (%)", format="%.1f%%"
                ),
                "Son kontrol (İstanbul)": st.column_config.DatetimeColumn(
                    "Son kontrol (İstanbul)", format="DD.MM.YYYY HH:mm"
                ),
            },
        )
        selected_rows = (
            selection.selection.rows
            if selection is not None and hasattr(selection, "selection")
            else []
        )
        action_left, action_right = st.columns([2, 2])
        with action_left:
            if selected_rows:
                chosen_row = rows[selected_rows[0]]
                st.button(
                    f"Seçili telefonu detayda aç: {chosen_row['Telefon']}",
                    key="open_selected_overview",
                    type="primary",
                    on_click=_open_product_detail,
                    args=(chosen_row["Anahtar"],),
                )
        with action_right:
            st.download_button(
                "Katalog özetini CSV indir",
                data=summary_csv(filtered_tuple),
                file_name="katalog_ozeti.csv",
                mime="text/csv",
                key="download_summary_csv",
            )
    st.caption(f"API cevabı: {format_time(summary.generated_at)} · İstanbul")


def _comparison_view(client_factory: Callable[[], ApiClient]) -> None:
    try:
        with client_factory() as client:
            products = client.list_products()
            if not products:
                st.info("Etkin telefon bulunmuyor.")
                return
            names = {product.product_key: product.name for product in products}
            default_keys = [product.product_key for product in products[:2]]
            c1, c2, c3 = st.columns([4, 1.2, 1.8], vertical_alignment="bottom")
            with c1:
                chosen = st.multiselect(
                    "Karşılaştırılacak telefonlar (en çok 4)",
                    options=list(names),
                    default=default_keys,
                    max_selections=4,
                    format_func=names.__getitem__,
                    key="_compare_products",
                )
            with c2:
                compare_days = st.selectbox(
                    "Grafik aralığı · gün", DAYS, index=1, key="_compare_days"
                )
            with c3:
                mode = st.radio(
                    "Ölçek",
                    ("TL Fiyat", "Normalize (Baz = 100)"),
                    horizontal=True,
                    key="_compare_mode",
                )
            if not chosen:
                st.info("Karşılaştırma için en az bir telefon seçin.")
                return
            snapshots = tuple(
                client.get_product(key, int(compare_days), 366) for key in chosen
            )
    except ApiClientError as error:
        st.error(error.message)
        st.caption("Yenilemede yeniden denenecek; önceki veriler gösterilmiyor.")
        st.button("Yenile", key="refresh_compare")
        return

    st.subheader("⚖️ Yan yana karşılaştırma")
    st.dataframe(
        comparison_table_rows(snapshots),
        hide_index=True,
        width="stretch",
        column_config={
            "En ucuz (TL)": st.column_config.NumberColumn(
                "En ucuz (TL)", format="%.2f TL"
            ),
            "30g dip (TL)": st.column_config.NumberColumn(
                "30g dip (TL)", format="%.2f TL"
            ),
            "Kapsam zirvesi (TL)": st.column_config.NumberColumn(
                "Kapsam zirvesi (TL)", format="%.2f TL"
            ),
            "Değişkenlik": st.column_config.NumberColumn("Değişkenlik", format="%.2f"),
        },
    )
    chart = comparison_chart(snapshots, normalized=(mode != "TL Fiyat"))
    if chart is None:
        st.info("Seçilen aralıkta karşılaştırılabilecek fiyat geçmişi bulunmuyor.")
    else:
        st.altair_chart(chart, width="stretch", key="comparison_history_chart")
    st.download_button(
        "Karşılaştırma özetini CSV indir",
        data=comparison_csv(snapshots),
        file_name="telefon_karsilastirma.csv",
        mime="text/csv",
        key="download_comparison_csv",
    )


def _system_view(
    client_factory: Callable[[], ApiClient],
    delivery_configured: bool,
    delivery_state: DeliveryState | None,
) -> None:
    try:
        with client_factory() as client:
            health = client.get_health()
            status = client.get_status()
            runs_resp = client.list_runs(limit=20)
            summary = client.get_products_summary()
    except ApiClientError as error:
        st.error(error.message)
        st.caption("Yenilemede yeniden denenecek; önceki veriler gösterilmiyor.")
        st.button("Yenile", key="refresh_system")
        return

    st.subheader("🛠️ Sistem ve işletim durumu")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Yerel API", "Sağlıklı" if health.ready else "Sorunlu", border=True)
    completed_runs = sum(run.status == "completed" for run in runs_resp.runs)
    c2.metric(
        "Son turlar (tamamlanan)",
        f"{completed_runs}/{len(runs_resp.runs)}",
        border=True,
    )
    total_errors = sum(run.error_count for run in runs_resp.runs)
    c3.metric("Son 20 tur toplam hata", total_errors, border=True)
    c4.metric("Etkin telefon", len(summary.items), border=True)

    _run_status(status)

    if delivery_configured and delivery_state is not None:
        display_text = "Açık" if delivery_state.display_enabled else "Kapalı"
        with st.container(border=True):
            st.markdown("**Docker teslim paketi bilgileri**")
            st.markdown(
                f"Veri aktarımı: **{format_time(delivery_state.captured_at)}** · "
                f"Hazırlama: **{format_time(delivery_state.prepared_at)}** "
                "(İstanbul)  \n"
                f"Veritabanı: `{delivery_state.database}` · "
                f"Kod commit: `{delivery_state.code_commit[:8]}` · "
                f"Paket SHA-256: `{delivery_state.bundle_sha256[:12]}…` · "
                f"Tahmin gösterimi: **{display_text}**"
            )

    st.subheader("📈 Son toplama turları")
    chart = runs_chart(runs_resp.runs)
    if chart is None:
        st.info("Kayıtlı toplama turu bulunmuyor.")
    else:
        st.altair_chart(chart, width="stretch", key="runs_health_chart")
        st.dataframe(
            runs_table_rows(runs_resp.runs),
            hide_index=True,
            width="stretch",
            column_config={
                "Başlangıç (İstanbul)": st.column_config.DatetimeColumn(
                    "Başlangıç (İstanbul)", format="DD.MM.YYYY HH:mm"
                )
            },
        )

    brand_counts = Counter(item.product.brand for item in summary.items)
    if brand_counts:
        st.caption(
            "Marka dağılımı: "
            + " · ".join(f"{brand}: {cnt}" for brand, cnt in brand_counts.most_common())
        )
    st.caption(f"API cevabı: {format_time(runs_resp.generated_at)} · İstanbul")


def render_app(client_factory: Callable[[], ApiClient] = ApiClient) -> None:
    st.set_page_config(page_title="Telefon Fiyat Takibi", page_icon="📱", layout="wide")
    st.title("📱 Telefon Fiyat Takibi")
    delivery_configured, delivery_state = _delivery_notice()
    st.caption("Kayıtlı sonuçlar · Oturum açıkken 30 saniyede bir yenilenir")

    @st.fragment(run_every=30)
    def live_panel() -> None:
        if st.session_state.get("_view") not in VIEWS:
            st.session_state["_view"] = VIEW_DETAIL
        view = st.radio(
            "Görünüm",
            VIEWS,
            horizontal=True,
            label_visibility="collapsed",
            key="_view",
        )
        if view == VIEW_DETAIL:
            _detail_view(client_factory)
        elif view == VIEW_OVERVIEW:
            _overview_view(client_factory)
        elif view == VIEW_COMPARE:
            _comparison_view(client_factory)
        else:
            _system_view(client_factory, delivery_configured, delivery_state)

    live_panel()


if __name__ == "__main__":
    render_app()
