"""Telefon ekranını, veri boşluklarını ve kaynak bırakmayı ağsız sınar."""

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import pyarrow.ipc as arrow_ipc
import streamlit as st
from streamlit.elements.vega_charts import VegaLiteChartProto, _marshall_chart_data
from streamlit.testing.v1 import AppTest
from streamlit.proto.Metric_pb2 import Metric

from app.ui import api_client
from app.ui.api_client import ApiClientError
from app.ui.presentation import (
    PREDICTION_REASONS,
    REASONS,
    checks_csv,
    format_day,
    format_money,
    format_number,
    format_price_delta,
    format_probability,
    format_time,
    history_csv,
    history_rows,
    market_csv,
    market_rows,
    platform_summaries,
    price_chart,
    range_position,
    reason_text,
)
from tests.support.ui_samples import (
    APP_TEST_TIMEOUT,
    AT,
    PRODUCTS,
    SCENARIOS,
    messages,
    preview_client,
    sample_history,
    sample_market,
    sample_offer,
    sample_product,
    sample_products_summary,
    sample_prediction,
    sample_runs,
    sample_status,
)

ROOT = Path(__file__).resolve().parents[1]
SCREEN = ROOT / "app/ui/main.py"
PREVIEW = ROOT / "tools/ui_preview.py"


@pytest.fixture
def screen(monkeypatch):
    state = SimpleNamespace(
        products=PRODUCTS,
        snapshot=sample_product(),
        status=sample_status(),
        summary=sample_products_summary(),
        runs=sample_runs(),
        prediction=sample_prediction(),
        predictions={},
        failures={},
        calls=[],
        opened=0,
        closed=0,
    )

    class Client:
        def __enter__(self):
            state.opened += 1
            return self

        def __exit__(self, *args):
            state.closed += 1

        def call(self, method, *args):
            state.calls.append((method, *args))
            if method in state.failures:
                raise state.failures[method]

        def get_health(self):
            self.call("health")
            return SimpleNamespace(ready=True)

        def list_products(self):
            self.call("products")
            return state.products

        def get_products_summary(self):
            self.call("summary")
            return state.summary

        def list_runs(self, limit=20):
            self.call("runs", limit)
            return state.runs

        def get_status(self):
            self.call("status")
            return state.status

        def get_product(self, key, history_days=30, cimri_days=366):
            self.call("product", key, history_days, cimri_days)
            return state.snapshot.model_copy(
                update={
                    "product": next(p for p in state.products if p.product_key == key)
                }
            )

        def get_prediction(self, key):
            self.call("prediction", key)
            return state.predictions.get(key, state.prediction)

    monkeypatch.setattr(api_client, "ApiClient", Client)
    app = AppTest.from_file(SCREEN, default_timeout=APP_TEST_TIMEOUT)
    return app, state


def chart_specs(app):
    return [json.loads(chart.proto.spec) for chart in app.get("vega_lite_chart")]


@pytest.mark.parametrize(
    "value,signed,expected",
    [
        (None, False, "—"),
        (0, False, "0,00 TL"),
        (1, False, "0,01 TL"),
        (1234567, False, "12.345,67 TL"),
        (-10001, True, "−100,01 TL"),
        (10001, True, "+100,01 TL"),
        (0, True, "0,00 TL"),
        (2**60 + 7, False, "11.529.215.046.068.469,83 TL"),
    ],
)
def test_money_format_preserves_integer_cents(value, signed, expected):
    assert format_money(value, signed=signed) == expected


@pytest.mark.parametrize(
    "value,expected", [(None, "—"), (0.0, "0,00"), (9.25, "9,25"), (1234.5, "1.234,50")]
)
def test_number_format(value, expected):
    assert format_number(value) == expected


def test_istanbul_dates_and_missing_time():
    assert format_time(AT.replace(hour=22)) == "10.10.2026 01:00:00"
    assert (
        format_time(AT.astimezone(timezone(timedelta(hours=-5))))
        == "09.10.2026 12:00:00"
    )
    assert format_time(None) == "—"
    assert format_day(date(2026, 10, 9)) == "09.10.2026"


@pytest.mark.parametrize("reason", tuple(REASONS))
def test_statistics_reasons_have_turkish_explanations(reason):
    assert reason_text((reason,)) == REASONS[reason]


def test_multiple_reasons_are_not_lost():
    text = reason_text(("insufficient_transitions", "insufficient_days"))
    assert "14" in text and "7" in text


@pytest.mark.parametrize(
    "gap,connected",
    [
        (timedelta(seconds=-1), False),
        (timedelta(0), False),
        (timedelta(seconds=1), True),
        (timedelta(hours=18), True),
        (timedelta(hours=18, microseconds=1), False),
    ],
)
def test_history_connections_use_actual_check_time(gap, connected):
    first = sample_history(1, best_checked_at=AT)
    second = sample_history(2, best_checked_at=AT + gap)
    rows = history_rows((first, second))
    assert (rows[0]["segment"] == rows[1]["segment"]) is connected


@pytest.mark.parametrize(
    "changes",
    [
        {"best_price": None},
        {"best_checked_at": None},
        {"partial": True, "answered_pages": 1},
        {"planned_listing_ids": ("a", "c")},
    ],
)
def test_missing_scope_or_price_breaks_both_sides(changes):
    points = (sample_history(1), sample_history(2, **changes), sample_history(3))
    rows = history_rows(points)
    assert [row["segment"] for row in rows] == [0, 1, 2]
    assert rows[1]["price_kurus"] == points[1].best_price


def test_page_order_does_not_change_scope():
    rows = history_rows(
        (sample_history(1), sample_history(2, planned_listing_ids=("b", "a")))
    )
    assert rows[0]["segment"] == rows[1]["segment"]


def test_history_rows_preserve_null_and_input_and_istanbul_clock():
    points = (sample_history(1), sample_history(2, best_price=None))
    original = tuple(point.model_dump_json() for point in points)
    rows = history_rows(points)
    assert rows[0]["istanbul_time"] == "2026-10-06T12:00:00+00:00"
    assert rows[0]["run_text"] == "06.10.2026 12:00:00"
    assert rows[1]["price_tl"] is None
    assert rows[1]["price_text"] == "—"
    assert tuple(point.model_dump_json() for point in points) == original
    assert history_rows(()) == []


@pytest.mark.parametrize(
    "gap,price,segments",
    [
        (1, 10001, [0, 0, 0]),
        (2, 10001, [0, 1, 1]),
        (1, None, [0, 1, 2]),
    ],
)
def test_market_date_gaps_and_null_are_not_bridged(gap, price, segments):
    first = date(2026, 10, 1)
    points = (
        sample_market(first),
        sample_market(first + timedelta(days=gap), price),
        sample_market(first + timedelta(days=gap + 1)),
    )
    original = tuple(p.model_dump_json() for p in points)
    rows = market_rows(points)
    assert [row["segment"] for row in rows] == segments
    assert [row["day"] for row in rows] == [p.day.isoformat() for p in points]
    assert [row["price_kurus"] for row in rows] == [p.price_kurus for p in points]
    assert tuple(p.model_dump_json() for p in points) == original
    assert market_rows(()) == []


@pytest.mark.parametrize("market", [False, True])
def test_chart_spec_breaks_paths_and_preserves_single_or_null_rows(market):
    rows = (
        market_rows((sample_market(), sample_market(date(2026, 10, 9), None)))
        if market
        else history_rows((sample_history(), sample_history(2, best_price=None)))
    )
    spec = price_chart(rows, market=market).to_dict(validate=True)
    assert spec["data"]["values"] == rows
    assert spec["layer"][0]["mark"]["invalid"] == "break-paths-show-domains"
    assert spec["layer"][0]["encoding"]["detail"]["field"] == "segment"
    assert spec["layer"][1]["mark"]["type"] == "point"
    assert spec["layer"][0]["encoding"]["y"]["scale"]["zero"] is False
    assert spec["layer"][0]["encoding"]["x"]["scale"]["type"] == "utc"
    assert "impute" not in json.dumps(spec)


@pytest.mark.parametrize("market", [False, True])
@pytest.mark.parametrize("case", ["single", "null_edges", "gaps"])
def test_chart_axes_are_ready_before_streamlit_delivers_arrow_rows(market, case):
    snapshot = sample_product()
    points = snapshot.cimri_history if market else snapshot.history
    if case == "single":
        points = points[-1:]
    elif case == "null_edges":
        missing = {"price_kurus": None} if market else {"best_price": None}
        points = (
            points[0].model_copy(update=missing),
            points[1],
            points[-1].model_copy(update=missing),
        )
    rows = market_rows(points) if market else history_rows(points)
    original = json.dumps(rows)
    spec = price_chart(rows, market=market).to_dict(validate=True)
    proto = VegaLiteChartProto()
    _marshall_chart_data(proto, spec)

    # Streamlit satırları ayrı gönderir; ilk çizimde yalnız eksen tanımı vardır.
    assert "data" not in spec
    field = "day" if market else "istanbul_time"
    times = [
        datetime.fromisoformat(row[field]).replace(tzinfo=timezone.utc).timestamp()
        * 1000
        for row in rows
    ]
    prices = [row["price_tl"] for row in rows if row["price_tl"] is not None]
    for layer in spec["layer"]:
        time_domain = layer["encoding"]["x"]["scale"]["domain"]
        assert json.loads(time_domain["expr"]) == [min(times), max(times)]
        assert layer["encoding"]["y"]["scale"]["domain"] == [min(prices), max(prices)]
    assert arrow_ipc.open_stream(proto.data.data).read_all().to_pylist() == rows
    assert json.dumps(rows) == original


def test_initial_screen_reads_fresh_data_and_separates_global_run(screen):
    app, state = screen
    app.run()
    assert not app.exception
    assert state.calls == [
        ("products",),
        ("status",),
        ("product", PRODUCTS[0].product_key, 30, 366),
        ("prediction", PRODUCTS[0].product_key),
    ]
    assert state.opened == state.closed == 1
    assert app.metric[0].value == "29.300,01 TL"
    assert len(chart_specs(app)) == 2
    text = messages(app)
    assert "9,25 / 10,00" in text and "2/2" in text
    assert "global tur: 99" in text and "Ürün turu: 7" in text
    assert "Satıcının belirttiği eski fiyat: 31.500,00 TL" in text
    assert app.dataframe[0].value["Sonuç"].tolist() == ["Teklif", "Teklif"]


@pytest.mark.parametrize(
    "value,expected", [(0.0, "%0,0"), (0.12345, "%12,3"), (1.0, "%100,0")]
)
def test_probability_is_a_turkish_percentage_with_one_decimal(value, expected):
    assert format_probability(value) == expected


def test_prediction_card_uses_its_own_price_period_and_actual_evening_time(screen):
    app, state = screen
    state.prediction = sample_prediction(
        "available", now=datetime(2026, 11, 6, 9, tzinfo=timezone.utc)
    )
    original = state.prediction.model_dump_json()
    app.run()
    assert not app.exception
    assert [item.value for item in app.subheader[:3]] == [
        "🏷️ Güncel sonuç",
        "🔮 İndirim olasılığı",
        "📊 Fiyat istatistikleri",
    ]
    assert sum(item.value == "🔮 İndirim olasılığı" for item in app.subheader) == 1
    values = {item.label: item.value for item in app.metric}
    assert values["Belirtilen dönemde en az %5 düşüş olasılığı"] == "%12,3"
    assert values["Takip edilen en ucuz teklif"] == "29.300,01 TL"
    text = messages(app)
    for expected in (
        "Başlangıç fiyatı: 56.649,00 TL",
        "Başlangıç günü: 05.11.2026",
        "Akşam turu: 05.11.2026 22:34:37 · İstanbul",
        "Tahmin dönemi: 06.11.2026 — 12.11.2026",
        "Başlangıç kapsamı: 10 sayfa",
        "Takip edilen başlangıç sayfaları kapsamında en az %5 düşüş",
        "Model: R2 + Platt",
        "Tahmin kaydı: 06.11.2026 12:00:00 · İstanbul",
        "Grafik aralığı seçimi tahmin dönemini değiştirmez.",
    ):
        assert expected in text
    assert state.prediction.model_dump_json() == original
    assert len(chart_specs(app)) == 2 and len(app.dataframe) == 1


@pytest.mark.parametrize(
    "state_name,reasons,title",
    [
        ("closed", ("display_closed",), "Tahmin gösterimi kapalı."),
        ("closed", ("display_not_approved",), "Tahmin gösterimi kapalı."),
        (
            "unavailable",
            ("expected_daily_record_missing",),
            "Güncel tahmin kaydı bekleniyor.",
        ),
        (
            "insufficient_data",
            ("history_below_30",),
            "Bu telefon için tahmin verisi yeterli değil.",
        ),
        (
            "insufficient_data",
            ("recent_missing_over_30_percent",),
            "Bu telefon için tahmin verisi yeterli değil.",
        ),
        (
            "insufficient_data",
            (
                "family_not_in_training",
                "history_below_30",
                "recent_missing_over_30_percent",
            ),
            "Bu telefon için tahmin verisi yeterli değil.",
        ),
    ],
)
def test_non_available_prediction_has_explanations_and_no_percentage(
    screen, state_name, reasons, title
):
    app, state = screen
    state.prediction = sample_prediction(state_name, reasons=reasons)
    app.run()
    assert not app.exception and title in messages(app)
    assert not any(
        item.label == "Belirtilen dönemde en az %5 düşüş olasılığı"
        for item in app.metric
    )
    assert "Başlangıç fiyatı:" not in messages(app)
    for reason in reasons:
        assert PREDICTION_REASONS[reason] in messages(app)
        assert reason not in messages(app)
    assert any(item.value == "29.300,01 TL" for item in app.metric)
    assert len(chart_specs(app)) == 2
    if state_name == "unavailable":
        assert "11:00" in messages(
            app
        ) and "Önceki günün olasılığı gösterilmez." in messages(app)


@pytest.mark.parametrize("next_state", ["closed", "unavailable", "insufficient_data"])
def test_refresh_removes_previous_probability_when_state_changes(screen, next_state):
    app, state = screen
    state.prediction = sample_prediction("available")
    app.run()
    assert any(item.value == "%12,3" for item in app.metric)
    state.prediction = sample_prediction(next_state)
    app.button(key="refresh").click().run()
    assert not app.exception
    assert all(item.value != "%12,3" for item in app.metric)
    assert "Başlangıç fiyatı: 56.649,00 TL" not in messages(app)
    assert len(chart_specs(app)) == 2 and app.dataframe


@pytest.mark.parametrize(
    "code,message",
    [
        ("prediction_unavailable", "Tahmin kaydı şu anda doğrulanamıyor."),
        ("timeout", "Yerel API yanıtı zaman aşımına uğradı."),
        ("invalid_response", "Yerel API cevabı geçersiz."),
        ("connection_error", "Yerel API'ye erişilemiyor."),
    ],
)
def test_prediction_error_removes_only_prediction_and_recovers(screen, code, message):
    app, state = screen
    state.prediction = sample_prediction("available")
    app.run()
    state.failures["prediction"] = ApiClientError(code, message)
    app.button(key="refresh").click().run()
    assert not app.exception and not app.error
    assert "Tahmin şu anda alınamıyor." in messages(app) and message in messages(app)
    assert all(item.value != "%12,3" for item in app.metric)
    assert "Başlangıç fiyatı: 56.649,00 TL" not in messages(app)
    assert any(item.value == "29.300,01 TL" for item in app.metric)
    assert len(chart_specs(app)) == 2 and app.dataframe
    assert state.opened == state.closed
    state.failures.clear()
    state.prediction = sample_prediction("available", probability=0.237)
    app.button(key="refresh").click().run()
    assert not app.exception and not app.error
    assert any(item.value == "%23,7" for item in app.metric)
    assert "Tahmin şu anda alınamıyor." not in messages(app)


def test_product_change_does_not_keep_previous_products_probability(screen):
    app, state = screen
    state.predictions = {
        PRODUCTS[0].product_key: sample_prediction("available"),
        PRODUCTS[1].product_key: sample_prediction("unavailable"),
    }
    app.run()
    assert any(item.value == "%12,3" for item in app.metric)
    app.selectbox(key="_product").select(PRODUCTS[1].product_key).run()
    assert not app.exception and "Güncel tahmin kaydı bekleniyor." in messages(app)
    assert all(item.value != "%12,3" for item in app.metric)
    assert "Başlangıç fiyatı: 56.649,00 TL" not in messages(app)
    assert state.calls[-1] == ("prediction", PRODUCTS[1].product_key)
    state.predictions[PRODUCTS[1].product_key] = sample_prediction(
        "available", probability=0.237, price=3499900
    )
    app.button(key="refresh").click().run()
    assert any(item.value == "%23,7" for item in app.metric)
    assert "Başlangıç fiyatı: 34.999,00 TL" in messages(app)


def test_graph_ranges_do_not_change_prediction_period_or_probability(screen):
    app, state = screen
    state.prediction = sample_prediction("available")
    original = state.prediction.model_dump_json()
    app.run()
    app.selectbox(key="_history_days").select(7).run()
    app.selectbox(key="_cimri_days").select(90).run()
    assert not app.exception
    assert any(item.value == "%12,3" for item in app.metric)
    assert "Tahmin dönemi: 09.10.2026 — 15.10.2026" in messages(app)
    assert state.calls[-2] == ("product", PRODUCTS[0].product_key, 7, 90)
    assert state.calls[-1] == ("prediction", PRODUCTS[0].product_key)
    assert state.prediction.model_dump_json() == original


def test_price_error_does_not_leave_an_old_prediction_visible(screen):
    app, state = screen
    state.prediction = sample_prediction("available")
    app.run()
    state.failures["product"] = ApiClientError(
        "invalid_response", "Yerel API cevabı geçersiz."
    )
    app.button(key="refresh").click().run()
    assert not app.exception and app.error
    assert not app.metric and not chart_specs(app)
    assert "Başlangıç fiyatı:" not in messages(app)


def test_selection_ranges_and_manual_refresh_preserve_preferences(screen):
    app, state = screen
    app.run()
    app.selectbox(key="_product").set_value(PRODUCTS[1].product_key).run()
    app.selectbox(key="_history_days").set_value(90).run()
    app.selectbox(key="_cimri_days").set_value(7).run()
    app.button(key="refresh").click().run()
    assert not app.exception
    assert state.calls[-2] == ("product", PRODUCTS[1].product_key, 90, 7)
    assert state.calls[-1] == ("prediction", PRODUCTS[1].product_key)
    assert state.calls.count(("products",)) == 5
    assert state.opened == state.closed == 5
    assert app.session_state["selected_product"] == PRODUCTS[1].product_key
    assert app.session_state["history_days"] == 90
    assert app.session_state["cimri_days"] == 7


def test_removed_product_selects_first_active_and_preserves_order_by_key(screen):
    app, state = screen
    app.run()
    app.selectbox(key="_product").set_value(PRODUCTS[1].product_key).run()
    state.products = tuple(reversed(PRODUCTS))
    app.run()
    assert state.calls[-1][1] == PRODUCTS[1].product_key
    state.products = PRODUCTS[:1]
    app.run()
    assert not app.exception
    assert state.calls[-1][1] == PRODUCTS[0].product_key
    assert "artık etkin listede değil" in messages(app)


def test_no_active_products_and_recovery(screen):
    app, state = screen
    state.products = ()
    app.run()
    assert not app.exception
    assert "Etkin telefon bulunmuyor" in messages(app)
    assert state.calls == [("products",), ("status",)]
    assert not app.metric and not chart_specs(app)
    state.products = PRODUCTS
    app.button(key="refresh").click().run()
    assert not app.exception and len(chart_specs(app)) == 2


@pytest.mark.parametrize(
    "scenario,text",
    [
        ("Bütün sayfalar stoksuz", "bütün sayfalarda stok yok"),
        ("Fiyat doğrulanamadı", "fiyat doğrulanamadı"),
        ("Yalnız Cimri geçmişi", "tamamlanmış toplama turu bulunmuyor"),
        ("Kısmi kapsam", "Kısmi kapsam"),
        ("Eski teklif", "en az 18 saat"),
        ("Cimri geçmişi yok", "Cimri geçmişi bulunmuyor"),
        ("Fiyatların hepsi eksik", "kayıtlı turlar var; fiyat gözlemi bulunmuyor"),
    ],
)
def test_states_remain_distinct_and_old_offer_is_separate(screen, scenario, text):
    app, state = screen
    state.snapshot = sample_product(scenario)
    app.run()
    assert not app.exception
    assert text in messages(app)
    if state.snapshot.best_offer is None:
        assert all(m.label != "Takip edilen en ucuz teklif" for m in app.metric)
        if state.snapshot.last_successful_offer:
            assert app.metric[0].label == "Son başarılı fiyat"
    if scenario == "Yalnız Cimri geçmişi":
        assert len(chart_specs(app)) == 1
    if scenario == "Fiyatların hepsi eksik":
        assert not chart_specs(app)


def test_api_statistics_are_displayed_without_recalculation(screen):
    app, state = screen
    snapshot = state.snapshot
    stats = snapshot.statistics
    stats = stats.model_copy(
        update={
            "low_30d": stats.low_30d.model_copy(
                update={"value": 10001, "reasons": (), "observations": 99}
            ),
            "volatility_30d": stats.volatility_30d.model_copy(
                update={"value": 0.0, "reasons": (), "transitions": 14, "days": 7}
            ),
        }
    )
    state.snapshot = snapshot.model_copy(update={"statistics": stats})
    original = state.snapshot.model_dump_json()
    app.run()
    values = {metric.label: metric.value for metric in app.metric}
    assert values["30 günlük gözlenen dip"] == "100,01 TL"
    assert values["Fiyat değişkenliği"] == "0,00"
    assert "Fiyat gözlemi: 99" in messages(app)
    assert "Geçerli geçiş: 14 · Gün: 7" in messages(app)
    app.selectbox(key="_history_days").set_value(7).run()
    assert state.snapshot.model_dump_json() == original
    assert {m.label: m.value for m in app.metric}[
        "30 günlük gözlenen dip"
    ] == "100,01 TL"


def test_current_success_is_not_repeated_as_old_offer(screen):
    app, state = screen
    app.run()
    assert not app.exception
    assert all(metric.label != "Son başarılı fiyat" for metric in app.metric)


def test_inactive_catalog_metadata_and_unchecked_page_are_preserved(screen):
    app, state = screen
    unchecked = sample_offer(
        listing_id="b",
        color="Mavi",
        listing_active=False,
        platform_active=False,
        url="https://example.com/guncel-adres",
        outcome=None,
        checked_at=None,
        current_price=None,
        original_price=None,
        seller_name=None,
        seller_rating=None,
        seller_rating_scale=None,
        stock_status=None,
    )
    state.snapshot = state.snapshot.model_copy(
        update={"checks": (state.snapshot.best_offer, unchecked)}
    )
    app.run()
    assert not app.exception
    row = app.dataframe[0].value.iloc[1]
    assert row["Sonuç"] == "Kontrol edilmedi"
    assert str(row["Fiyat (TL)"]) == "nan" and row["Stok"] == "—"
    assert row["Sayfa etkin"] == "Hayır" and row["Platform etkin"] == "Hayır"
    assert row["Renk"] == "Mavi" and row["Ürün adresi"] == unchecked.url
    assert "mevcut katalog bilgisidir" in messages(app)


def test_unknown_seller_rating_and_stock_are_not_invented(screen):
    app, state = screen
    best = sample_offer(
        seller_name=None,
        seller_rating=None,
        seller_rating_scale=None,
        stock_status=None,
        original_price=None,
    )
    state.snapshot = state.snapshot.model_copy(update={"best_offer": best})
    app.run()
    assert not app.exception
    text = messages(app)
    assert "Satıcı: Bilinmiyor" in text and "Satıcı puanı: Bilinmiyor" in text
    assert "Stok: Bilinmiyor" in text
    assert "Satıcının belirttiği eski fiyat" not in text


@pytest.mark.parametrize(
    "comparable,previous,expected,color,direction",
    [
        (True, 3000001, "−700,00 TL (−%2,3)", Metric.GREEN, Metric.DOWN),
        (True, 2900001, "+300,00 TL (+%1,0)", Metric.RED, Metric.UP),
        (True, 2930001, "0,00 TL", Metric.GRAY, Metric.NONE),
        (True, None, None, Metric.GRAY, Metric.NONE),
        (False, 3000001, None, Metric.GRAY, Metric.NONE),
    ],
)
def test_price_change_requires_api_comparability(
    screen, comparable, previous, expected, color, direction
):
    app, state = screen
    state.snapshot = state.snapshot.model_copy(
        update={
            "current": state.snapshot.current.model_copy(
                update={
                    "comparable_with_previous": comparable,
                    "previous_best_price": previous,
                }
            )
        }
    )
    app.run()
    assert not app.exception
    assert app.metric[0].delta == (expected or "")
    assert app.metric[0].proto.color == color
    assert app.metric[0].proto.direction == direction


@pytest.mark.parametrize("has_offer_url", [True, False])
def test_offer_button_uses_recorded_seller_link_or_explains_fallback(
    screen, has_offer_url
):
    app, state = screen
    url = "https://www.trendyol.com/apple/phone-p-1?merchantId=9"
    offer = sample_offer(offer_url=url if has_offer_url else None)
    state.snapshot = state.snapshot.model_copy(update={"best_offer": offer})
    app.run()
    assert not app.exception
    button = app.get("link_button")[0].proto
    assert button.url == (url if has_offer_url else offer.url)
    assert button.label == (
        "Satıcı teklifini aç" if has_offer_url else "Ürün sayfasını aç"
    )
    assert ("satıcıya özel bağlantı bulunmuyor" in messages(app)) is (not has_offer_url)


@pytest.mark.parametrize(
    "stock,warn", [("Kritik Stok", True), ("Stokta Var", False), (None, False)]
)
def test_stock_warning_only_uses_recorded_stock(screen, stock, warn):
    app, state = screen
    state.snapshot = state.snapshot.model_copy(
        update={"best_offer": sample_offer(stock_status=stock)}
    )
    app.run()
    assert ("Kaynak kritik stok" in messages(app)) is warn


@pytest.mark.parametrize("method", ["products", "status", "product"])
def test_api_failure_removes_old_cards_and_recovers_with_same_preferences(
    screen, method
):
    app, state = screen
    app.run()
    app.selectbox(key="_product").set_value(PRODUCTS[1].product_key).run()
    app.selectbox(key="_history_days").set_value(90).run()
    state.failures[method] = ApiClientError(
        "connection_error", "Yerel API'ye erişilemiyor."
    )
    app.button(key="refresh").click().run()
    assert not app.exception
    assert app.error[0].value == "Yerel API'ye erişilemiyor."
    assert not app.metric and not chart_specs(app) and not app.dataframe
    assert state.opened == state.closed
    state.failures.clear()
    app.button(key="refresh").click().run()
    assert not app.exception
    assert state.calls[-2] == ("product", PRODUCTS[1].product_key, 90, 366)
    assert state.opened == state.closed


@pytest.mark.parametrize("method", ["product", "prediction"])
def test_unexpected_programming_error_is_not_hidden_as_api_failure(screen, method):
    app, state = screen
    state.failures[method] = RuntimeError("Sahte kod hatası")
    app.run()
    assert len(app.exception) == 1
    assert not app.error
    assert state.opened == state.closed == 1


def test_refresh_interval_is_registered_as_30_seconds(screen, monkeypatch):
    app, state = screen
    original = st.fragment
    intervals = []

    def fragment(*args, **kwargs):
        intervals.append(kwargs["run_every"])
        return original(*args, **kwargs)

    monkeypatch.setattr(st, "fragment", fragment)
    app.run()
    assert not app.exception and intervals == [30]


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_manual_preview_uses_same_screen_and_displays_test_banner(scenario):
    app = AppTest.from_file(PREVIEW, default_timeout=APP_TEST_TIMEOUT).run()
    app.selectbox(key="preview_scenario").set_value(scenario).run()
    assert not app.exception
    assert app.warning[0].value == "Test verisi — gerçek fiyatlar değildir"
    if scenario in ("API bağlantı hatası", "Bozuk API cevabı"):
        assert app.error and not app.metric and not chart_specs(app)
    else:
        assert not app.error


def test_preview_second_product_and_range_use_validated_client():
    with preview_client("Teklif ve grafik boşlukları") as client:
        products = client.list_products()
        snapshot = client.get_product(products[1].product_key, cimri_days=7)
        assert snapshot.product == products[1]
        assert all(p.product_id == products[1].product_id for p in snapshot.history)
        assert len(snapshot.cimri_history) == 7


@pytest.fixture
def delivery_notice(screen, tmp_path, monkeypatch):
    app, client = screen
    data = dict(
        format_version=1,
        status="complete",
        bundle_sha256="a" * 64,
        code_sha256="b" * 64,
        code_commit="c" * 40,
        database="fiyat_takip",
        captured_at="2026-11-09T13:55:00Z",
        prepared_at="2026-11-09T14:00:00Z",
        display_enabled=False,
    )
    path = tmp_path / "ready.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setenv("DELIVERY_MANIFEST_PATH", str(path))
    return app, client, path, data


def test_native_screen_without_delivery_setting_never_reads_metadata(
    screen, monkeypatch
):
    from app.delivery import state

    monkeypatch.delenv("DELIVERY_MANIFEST_PATH", raising=False)

    def forbidden(*args):
        pytest.fail("Normal Windows ekranı teslim dosyası okumamalı")

    monkeypatch.setattr(state, "load_state", forbidden)
    app, _ = screen
    app.run()
    assert not app.exception and not any("Teslim kopyası" in x.value for x in app.info)


def test_delivery_banner_uses_package_time_in_istanbul_and_keeps_prices(
    delivery_notice,
):
    app, client, _, _ = delivery_notice
    app.run()
    assert not app.exception and not app.error and app.metric and chart_specs(app)
    assert any(
        "Teslim kopyası · Veri aktarımı: 09.11.2026 16:55:00" in x.value
        and "Otomatik veri toplama yapılmaz" in x.value
        for x in app.info
    )
    assert not any("Test verisi" in x.value for x in app.warning)
    assert any(call[0] == "product" for call in client.calls)


@pytest.mark.parametrize("failure", ["missing", "broken", "wrong_time"])
def test_bad_delivery_metadata_keeps_api_prices_and_charts(delivery_notice, failure):
    app, _, path, data = delivery_notice
    if failure == "missing":
        path.unlink()
    elif failure == "broken":
        path.write_bytes(b"{broken")
    else:
        data["captured_at"] = "2026-11-09T16:55:00+03:00"
        path.write_text(json.dumps(data), encoding="utf-8")
    app.run()
    assert not app.exception and not app.error and app.metric and chart_specs(app)
    assert any("Veri aktarım tarihi doğrulanamıyor" in x.value for x in app.warning)


def test_synthetic_delivery_is_clearly_marked_as_test_data(delivery_notice):
    app, _, path, data = delivery_notice
    data["database"] = "delivery_test"
    path.write_text(json.dumps(data), encoding="utf-8")
    app.run()
    assert not app.exception
    assert any("Test verisi — gerçek fiyatlar değildir" in x.value for x in app.warning)


def test_platform_comparison_and_sorted_numeric_checks_table(screen):
    app, state = screen
    expensive = sample_offer(
        listing_id="hb_high",
        platform="hepsiburada",
        platform_name="Hepsiburada",
        current_price=3050000,
        original_price=3200000,
        seller_name="Pahalı Satıcı",
        seller_rating=9.8,
        offer_url="https://www.hepsiburada.com/phone-p-1?magaza=Pahali",
    )
    cheap = sample_offer(
        listing_id="ty_low",
        platform="trendyol",
        platform_name="Trendyol",
        current_price=2930001,
        offer_url="https://www.trendyol.com/apple/phone-p-1?merchantId=7",
    )
    state.snapshot = state.snapshot.model_copy(
        update={"best_offer": cheap, "checks": (expensive, cheap)}
    )
    app.run()
    assert not app.exception
    table = app.dataframe[0].value
    assert table["Sayfa"].tolist() == ["ty_low", "hb_high"]
    assert table["En ucuz"].tolist() == ["★ En ucuz", "—"]
    assert table["Fiyat (TL)"].tolist() == [29300.01, 30500.0]
    assert table["Eski fiyat (TL)"].tolist() == [31500.0, 32000.0]
    assert table["Teklif adresi"].tolist() == [cheap.offer_url, expensive.offer_url]
    summaries = platform_summaries((expensive, cheap), cheap.current_price)
    assert [(s.platform, s.diff_from_overall) for s in summaries] == [
        ("trendyol", 0),
        ("hepsiburada", 119999),
    ]
    assert "Platform karşılaştırması" in messages(app)


def test_range_position_and_reference_lines_in_chart(screen):
    assert range_position(2500000, 2000000, 3000000) == (0.5, 25.0)
    assert range_position(2000000, 2000000, 2000000) is None
    assert range_position(None, 2000000, 3000000) is None
    assert format_price_delta(2930001, 3000001) == "−700,00 TL (−%2,3)"

    app, state = screen
    stats = state.snapshot.statistics
    stats = stats.model_copy(
        update={
            "low_30d": stats.low_30d.model_copy(
                update={"value": 2800000, "reasons": ()}
            ),
            "high_in_scope": stats.high_in_scope.model_copy(
                update={"value": 3100000, "reasons": ()}
            ),
        }
    )
    state.snapshot = state.snapshot.model_copy(update={"statistics": stats})
    app.run()
    assert not app.exception
    own_spec = chart_specs(app)[0]
    assert len(own_spec["layer"]) == 5
    assert "labelExpr" in own_spec["layer"][0]["encoding"]["y"]["axis"]


def test_csv_exports_have_utf8_bom_and_expected_columns():
    snapshot = sample_product()
    for raw, expected_col in (
        (history_csv(snapshot.history), "en_ucuz_fiyat_tl"),
        (market_csv(snapshot.cimri_history), "fiyat_kurus"),
        (checks_csv(snapshot.checks), "teklif_adresi"),
    ):
        assert raw.startswith(b"\xef\xbb\xbf")
        first_line = raw.decode("utf-8-sig").splitlines()[0]
        assert expected_col in first_line


def test_streamlit_theme_included_in_docker_context():
    assert (ROOT / ".streamlit/config.toml").is_file()
    assert "!.streamlit/config.toml" in (ROOT / ".dockerignore").read_text(
        encoding="utf-8"
    )
    assert "COPY --chown=10001:10001 .streamlit/ .streamlit/" in (
        ROOT / "Dockerfile"
    ).read_text(encoding="utf-8")


def test_overview_view_shows_kpis_drops_lows_filters_and_opens_detail(screen):
    app, state = screen
    app.run()
    app.radio(key="_view").set_value("🏠 Genel Bakış & Fırsatlar").run()
    assert not app.exception and not app.error
    text = messages(app)
    assert "En ucuz teklif platform dağılımı" in text
    assert "Gösterilen: 4 / 4 etkin telefon" in text
    assert any(m.label == "Etkin telefon" and m.value == "4" for m in app.metric)
    # En çok düşenler içinden Apple iPhone 15 128 GB detayına tek tıkla geçiş:
    app.button(key=f"drop_{PRODUCTS[0].product_key}").click().run()
    assert not app.exception
    assert app.session_state["_view"] == "📱 Telefon Detayı"
    assert app.session_state["selected_product"] == PRODUCTS[0].product_key


def test_comparison_view_renders_table_and_normalized_chart(screen):
    app, state = screen
    app.run()
    app.radio(key="_view").set_value("⚖️ Karşılaştırma").run()
    assert not app.exception and not app.error
    assert len(app.dataframe) == 1
    assert len(chart_specs(app)) == 1
    app.radio(key="_compare_mode").set_value("Normalize (Baz = 100)").run()
    assert not app.exception and len(chart_specs(app)) == 1
    assert "Endeks" in json.dumps(chart_specs(app)[0])


def test_system_view_displays_health_runs_and_delivery_metadata(delivery_notice):
    app, _, _, _ = delivery_notice
    app.run()
    app.radio(key="_view").set_value("🛠️ Sistem Durumu").run()
    assert not app.exception and not app.error
    assert any(m.label == "Yerel API" and m.value == "Sağlıklı" for m in app.metric)
    assert len(chart_specs(app)) == 1
    assert len(app.dataframe) == 1
    text = messages(app)
    assert "Docker teslim paketi bilgileri" in text
    assert "Marka dağılımı" in text
