"""Satıcı uçları: özet, fiyat önerisi, doğrulama, ETag ve gölge kaydı düşüşü."""

from dataclasses import replace
from datetime import date, timedelta
import math
import re
import subprocess
import sys

import pytest

from app.api import main
from app.api import shadow_preview as preview
from app.database import read
from tests.support.price_statistics import START, run, snapshot
from tests.support.read_world import KEY, add_run

ETAG = re.compile(r'^W/"[0-9a-f]{32}"$')
NOW = START + timedelta(hours=2)
OVERVIEW = "/api/v1/seller/overview"
ADVICE = f"/api/v1/seller/products/{KEY}/pricing-advice"


def listing(page, platform, outcome="offer", price=None, stock=None):
    return read.ListingResult(
        run_id=2,
        listing_id=page,
        product_id=1,
        platform=platform,
        platform_name=platform.title(),
        platform_active=True,
        url=f"https://www.{platform}.com/urun-{page}",
        color="Siyah",
        listing_active=True,
        checked_at=START + timedelta(minutes=1),
        outcome=outcome,
        current_price=price,
        original_price=price + 1000 if price else None,
        seller_name="Satıcı" if outcome == "offer" else None,
        seller_rating=None,
        seller_rating_scale=None,
        stock_status=(
            (stock or "Stokta Var")
            if outcome == "offer"
            else "Tükendi" if outcome == "sold_out" else None
        ),
        error_code="network" if outcome == "error" else None,
        error_message="private SELECT iç hata" if outcome == "error" else None,
    )


CHECKS = (
    listing("t1", "trendyol", price=4_100_000),
    listing("t2", "trendyol", price=4_150_000, stock="Kritik Stok"),
    listing("t3", "trendyol", price=4_200_000),
    listing("t4", "trendyol", price=4_300_000),
    listing("h1", "hepsiburada", price=4_250_000),
    listing("h2", "hepsiburada", outcome="sold_out"),
    listing("h3", "hepsiburada", outcome="error"),
)
PAGES = tuple(check.listing_id for check in CHECKS)
LOWS = (
    read.PlatformLow10d(
        "hepsiburada", "Hepsiburada", 4_250_000, 2, START - timedelta(days=2), START
    ),
    read.PlatformLow10d(
        "trendyol", "Trendyol", 4_050_000, 8, START - timedelta(days=9), START
    ),
)


def statistics_snapshot(product=None):
    runs = (
        run(1, START - timedelta(days=1), 4_300_000, pages=PAGES),
        run(2, START, 4_100_000, pages=PAGES),
    )
    data = snapshot(*runs)
    best = CHECKS[0]
    data = replace(data, checks=CHECKS, best_offer=best, last_successful_offer=best)
    if product is not None:
        data = replace(data, product=product)
    return read.ProductStatisticsSnapshot(data, LOWS)


def empty_snapshot():
    data = snapshot()
    product = data.product.model_copy(
        update=dict(product_id=2, product_key="samsung_s24_256gb", brand="Samsung")
    )
    return read.ProductStatisticsSnapshot(replace(data, product=product), ())


def shadow(state="preview", probability=0.62, now=NOW):
    if state != "preview":
        reason = (
            "shadow_record_missing" if state == "unavailable" else "history_below_30"
        )
        return dict(state=state, reasons=(reason,), forecast=None, generated_at=now)
    return dict(
        state="preview",
        reasons=(),
        forecast=dict(
            probability=probability,
            baseline_probability=0.12,
            baseline_diff=probability - 0.12,
            model_name="r2_platt",
            anchor_day=date(2024, 10, 31),
            anchor_at=START - timedelta(hours=12),
            reference_price_kurus=4_100_000,
            target_start=date(2024, 11, 1),
            target_end=date(2024, 11, 7),
            recorded_at=START - timedelta(hours=1),
            listing_count=7,
        ),
        generated_at=now,
    )


@pytest.fixture
def api(stub, monkeypatch):
    pool, client = stub
    calls = []
    data = statistics_snapshot()

    def statistics(conn, key, reference_at=None):
        calls.append(("statistics", key, reference_at))
        return data if key == KEY else None

    def overview(conn):
        calls.append(("overview",))
        return (data, empty_snapshot())

    def single(product, config=None, now=None):
        calls.append(("preview", product.product_key, now))
        return shadow(now=now)

    def batch(products, config=None, now=None):
        products = tuple(products)
        calls.append(("batch", tuple(p.product_key for p in products), now))
        result = {products[0].product_id: shadow(now=now)}
        result.update(
            {p.product_id: shadow("unavailable", now=now) for p in products[1:]}
        )
        return result

    monkeypatch.setattr(read, "read_product_statistics", statistics)
    monkeypatch.setattr(read, "read_seller_overview", overview)
    monkeypatch.setattr(preview, "preview_for", single)
    monkeypatch.setattr(preview, "preview_for_products", batch)
    monkeypatch.setattr(main, "utc_now", lambda: NOW)
    return pool, client, calls


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json()["detail"]["code"] == code
    assert "private" not in response.text


# --- Özet ---------------------------------------------------------------------


def test_overview_lists_market_bands_risk_and_totals(api):
    pool, client, calls = api
    response = client.get(OVERVIEW)
    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "TRY"
    assert body["generated_at"] == "2024-11-01T09:00:00Z"
    first, second = body["items"]
    assert first["product"]["product_key"] == KEY
    assert first["state"] == "offer"
    # Bütün platformlar birlikte: temiz teklifler 4,10–4,30 milyon kuruş.
    assert first["market_min_kurus"] == 4_100_000
    assert first["market_median_kurus"] == 4_200_000
    assert first["active_competitor_count"] == 5
    assert first["outlier_count"] == 0
    assert (
        first["recommended_fast_kurus"]
        <= first["recommended_balanced_kurus"]
        <= first["recommended_margin_kurus"]
    )
    # (1 tükendi + 0,5 × 1 kritik) / 7 sayfa.
    assert first["scarcity_ratio"] == pytest.approx(1.5 / 7)
    assert first["drop_probability"] == 0.62
    assert first["shadow_state"] == "preview"
    assert first["shadow_reasons"] == []
    assert first["natural_frequency_out_of_10"] == 6
    assert first["platform_low_10d"] == 4_050_000
    assert "cost_missing" in first["warning_codes"]
    assert "high_drop_risk" in first["warning_codes"]
    assert first["is_stale"] is False
    assert first["checked_at"] == "2024-11-01T07:01:00Z"
    assert 0 <= first["confidence_score"] <= 100
    assert second["state"] == "no_history"
    assert second["recommended_balanced_kurus"] is None
    assert second["drop_probability"] is None
    assert second["shadow_state"] == "unavailable"
    assert second["shadow_reasons"] == ["shadow_record_missing"]
    assert second["is_stale"] is None
    assert second["checked_at"] is None
    assert "no_active_competitors" in second["warning_codes"]
    assert body["totals"] == {
        "total_products": 2,
        "ready_advice_count": 1,
        "high_drop_risk_count": 1,
        "high_scarcity_count": 0,
        "stale_count": 0,
    }
    assert calls == [
        ("overview",),
        ("batch", (KEY, "samsung_s24_256gb"), NOW),
    ]
    assert pool.borrowed == pool.returned == 1
    assert "private" not in response.text


@pytest.mark.parametrize(
    "failure",
    [OSError("disk"), ValueError("bozuk"), KeyError("probabilities"), "invalid"],
)
def test_overview_survives_shadow_record_errors(api, monkeypatch, failure):
    _, client, _ = api

    def broken(products, config=None, now=None):
        if failure == "invalid":
            # Sözleşmeye uymayan kayıt da okunamamış sayılır.
            return {1: dict(state="preview", reasons=(), forecast=None)}
        raise failure

    monkeypatch.setattr(preview, "preview_for_products", broken)
    response = client.get(OVERVIEW)
    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["drop_probability"] for item in items] == [None, None]
    assert [item["shadow_state"] for item in items] == ["unavailable"] * 2
    assert [item["shadow_reasons"] for item in items] == [["shadow_read_error"]] * 2
    assert items[0]["recommended_balanced_kurus"] is not None
    assert response.json()["totals"]["high_drop_risk_count"] == 0


def test_overview_passes_insufficient_data_reasons(api, monkeypatch):
    _, client, _ = api
    monkeypatch.setattr(
        preview,
        "preview_for_products",
        lambda products, config=None, now=None: {
            product.product_id: shadow("insufficient_data", now=now)
            for product in products
        },
    )
    item = client.get(OVERVIEW).json()["items"][0]
    assert item["shadow_state"] == "insufficient_data"
    assert item["shadow_reasons"] == ["history_below_30"]
    assert item["drop_probability"] is None
    assert item["natural_frequency_out_of_10"] is None


def test_overview_with_empty_catalog(stub, monkeypatch):
    _, client = stub
    monkeypatch.setattr(main, "utc_now", lambda: NOW)
    body = client.get(OVERVIEW).json()
    assert body["items"] == []
    assert body["totals"]["total_products"] == 0


# --- Fiyat önerisi ------------------------------------------------------------


def test_pricing_advice_defaults_use_default_tariff(api):
    _, client, calls = api
    response = client.get(ADVICE)
    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "TRY"
    assert body["recommended_strategy"] == "balanced"
    tariff = body["applied_tariff"]
    assert tariff["platform"] is None
    assert tariff["tariff_key"] == "default"
    assert (tariff["shipping_inc_vat_kurus"], tariff["service_fee_inc_vat_kurus"]) == (
        9834,
        1200,
    )
    assert tariff["withholding_rate"] == 0.01
    summary = body["market_summary"]
    assert (summary["p1_kurus"], summary["p2_kurus"]) == (4_100_000, 4_150_000)
    assert summary["clean_count"] == 5
    assert summary["high_30d_kurus"] == 4_300_000
    assert [low["platform"] for low in summary["platform_low_10d"]] == [
        "hepsiburada",
        "trendyol",
    ]
    assert [offer["listing_id"] for offer in body["offers"]] == list(PAGES)
    assert body["breakeven"] == {
        "floor_econ_kurus": None,
        "floor_cash_kurus": None,
        "target_economics": None,
    }
    bands = body["bands"]
    prices = [bands[name]["recommended_price_kurus"] for name in bands]
    assert prices == sorted(prices)
    assert list(bands) == ["fast", "balanced", "margin"]
    signal = body["risk_signal"]
    assert signal["state"] == "preview"
    assert signal["probability"] == 0.62
    assert signal["natural_frequency_out_of_10"] == 6
    assert signal["natural_frequency_text"].startswith("Benzer 10 durumun yaklaşık 6")
    assert signal["is_shadow_preview"] is True
    assert (signal["target_start"], signal["target_end"]) == (
        "2024-11-01",
        "2024-11-07",
    )
    codes = [item["code"] for item in body["warnings"]]
    assert codes[0] == "cost_missing"
    assert "ten_day_rule_reference" in codes
    assert calls == [("statistics", KEY, None), ("preview", KEY, NOW)]
    assert "private" not in response.text


def test_pricing_advice_query_overrides_reach_engine(api):
    _, client, _ = api
    response = client.get(
        ADVICE,
        params={
            "platform": "trendyol",
            "target_price_kurus": 4_150_000,
            "cost_inc_vat_kurus": 3_500_000,
            "shipping_inc_vat_kurus": 5_000,
            "service_fee_inc_vat_kurus": 1_000,
            "commission_rate": 0.10,
            "commission_includes_vat": "false",
            "is_same_day_ship": "true",
            "return_risk_rate": 0.1,
            "min_net_margin": 0.05,
            "is_refurbished": "true",
        },
    )
    assert response.status_code == 200
    body = response.json()
    tariff = body["applied_tariff"]
    assert tariff["platform"] == "trendyol"
    assert tariff["tariff_key"] == "trendyol"
    assert tariff["commission_rate"] == 0.10
    assert tariff["commission_includes_vat"] is False
    assert tariff["effective_commission_rate"] == pytest.approx(0.12)
    # Verilen hizmet bedeli aynı gün indirimine göre önceliklidir.
    assert tariff["service_fee_inc_vat_kurus"] == 1_000
    assert tariff["shipping_inc_vat_kurus"] == 5_000
    assert tariff["is_same_day_ship"] is True
    # Yalnız Trendyol teklifleri özetlenir ve listelenir.
    assert {offer["platform"] for offer in body["offers"]} == {"trendyol"}
    assert body["market_summary"]["clean_count"] == 4
    assert [low["platform"] for low in body["market_summary"]["platform_low_10d"]] == [
        "trendyol"
    ]
    fixed = 3_500_000 + round(1.1 * 6_000)
    breakeven = body["breakeven"]
    assert breakeven["floor_econ_kurus"] == math.ceil(fixed / (1 - 0.12 - 0.05))
    assert breakeven["floor_cash_kurus"] == math.ceil(
        fixed / (1 - 0.12 - 0.01 / 1.2 - 0.05)
    )
    assert breakeven["target_economics"]["price_kurus"] == 4_150_000
    for band in body["bands"].values():
        assert band["recommended_price_kurus"] >= breakeven["floor_cash_kurus"]
        assert band["diff_vs_target_kurus"] == band["recommended_price_kurus"] - (
            4_150_000
        )
    codes = [item["code"] for item in body["warnings"]]
    assert "cost_missing" not in codes
    assert "credit_threshold_40k" not in codes


def test_pricing_advice_for_unknown_product_is_404(api):
    pool, client, calls = api
    assert_error(
        client.get(ADVICE.replace(KEY, "unknown_phone")), 404, "product_not_found"
    )
    assert ("preview", "unknown_phone", NOW) not in calls
    assert pool.borrowed == pool.returned == 1


@pytest.mark.parametrize(
    "params",
    [
        {"min_net_margin": "0.6"},
        {"min_net_margin": "-0.1"},
        {"commission_rate": "0.51"},
        {"commission_rate": "abc"},
        {"return_risk_rate": "0.31"},
        {"shipping_inc_vat_kurus": "-1"},
        {"service_fee_inc_vat_kurus": "10000001"},
        {"target_price_kurus": "0"},
        {"cost_inc_vat_kurus": "1.5"},
        {"platform": "Trendyol"},
        # Sınırlar tek tek geçerli ama komisyon + marj fiyatın %95'ini aşıyor.
        {"commission_rate": "0.5", "min_net_margin": "0.45"},
        {
            "commission_rate": "0.5",
            "commission_includes_vat": "false",
            "min_net_margin": "0.4",
        },
    ],
)
def test_pricing_advice_rejects_invalid_parameters(api, params):
    _, client, _ = api
    assert_error(client.get(ADVICE, params=params), 422, "invalid_request")


@pytest.mark.parametrize(
    "failure", [OSError("disk"), ValueError("bozuk"), StopIteration(), "invalid"]
)
def test_pricing_advice_survives_shadow_record_errors(api, monkeypatch, failure):
    _, client, _ = api

    def broken(product, config=None, now=None):
        if failure == "invalid":
            return dict(state="preview", reasons=(), forecast=None, generated_at=now)
        raise failure

    monkeypatch.setattr(preview, "preview_for", broken)
    response = client.get(ADVICE)
    assert response.status_code == 200
    body = response.json()
    signal = body["risk_signal"]
    assert signal["state"] == "unavailable"
    assert signal["reasons"] == ["shadow_read_error"]
    assert signal["probability"] is None
    assert signal["is_shadow_preview"] is True
    assert body["bands"] is not None
    assert "high_drop_risk" not in [item["code"] for item in body["warnings"]]


@pytest.mark.parametrize("path", [OVERVIEW, ADVICE])
def test_seller_endpoints_support_etag_and_304(api, path):
    _, client, _ = api
    first = client.get(path)
    etag = first.headers["ETag"]
    assert ETAG.fullmatch(etag)
    assert first.headers["Cache-Control"] == "no-cache"
    again = client.get(path, headers={"If-None-Match": etag})
    assert again.status_code == 304
    assert again.content == b""


def test_seller_etag_is_stable_within_the_hour(api, monkeypatch):
    _, client, _ = api
    # Son kontrol 07:01; 09:05 ve 09:50 ikisi de "2 saatlik" veri sayılır.
    monkeypatch.setattr(main, "utc_now", lambda: NOW + timedelta(minutes=5))
    etag = client.get(ADVICE).headers["ETag"]
    # Veri yaşı tam saate indirildiği için dakikalar ETag'i değiştirmez.
    monkeypatch.setattr(main, "utc_now", lambda: NOW + timedelta(minutes=50))
    assert client.get(ADVICE, headers={"If-None-Match": etag}).status_code == 304


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
@pytest.mark.parametrize("path", [OVERVIEW, ADVICE])
def test_seller_endpoints_accept_only_get(api, method, path):
    _, client, _ = api
    assert_error(client.request(method, path), 405, "method_not_allowed")


def test_openapi_documents_seller_endpoints(stub):
    _, client = stub
    spec = client.get("/openapi.json").json()
    advice = spec["paths"]["/api/v1/seller/products/{product_key}/pricing-advice"]
    parameters = {item["name"]: item for item in advice["get"]["parameters"]}
    assert set(parameters) == {
        "product_key",
        "platform",
        "target_price_kurus",
        "cost_inc_vat_kurus",
        "shipping_inc_vat_kurus",
        "service_fee_inc_vat_kurus",
        "commission_rate",
        "commission_includes_vat",
        "is_same_day_ship",
        "return_risk_rate",
        "min_net_margin",
        "is_refurbished",
    }
    assert all(
        not item["required"]
        for name, item in parameters.items()
        if name != "product_key"
    )
    assert parameters["min_net_margin"]["schema"]["maximum"] == 0.5
    assert parameters["return_risk_rate"]["schema"]["maximum"] == 0.3
    assert parameters["commission_rate"]["schema"]["anyOf"][0]["maximum"] == 0.5
    assert advice["get"]["tags"] == ["Satıcı"]
    assert spec["paths"]["/api/v1/seller/overview"]["get"]["tags"] == ["Satıcı"]
    schemas = spec["components"]["schemas"]
    assert schemas["SellerPricingAdviceResponse"]["properties"]["currency"][
        "const"
    ] == ("TRY")


# --- Gerçek gölge kaydıyla ----------------------------------------------------


def test_pricing_advice_reads_real_shadow_record(stub, monkeypatch, tmp_path):
    from tests.support.shadow_display import NOW as SHADOW_NOW, display_case

    _, client = stub
    case = display_case(tmp_path)
    data = statistics_snapshot(product=case.product)
    monkeypatch.setattr(
        read, "read_product_statistics", lambda conn, key, reference_at=None: data
    )
    monkeypatch.setattr(read, "read_seller_overview", lambda conn: (data,))
    monkeypatch.setattr(preview, "load_config", lambda: case.config)
    monkeypatch.setattr(main, "utc_now", lambda: SHADOW_NOW)
    path = f"/api/v1/seller/products/{case.product.product_key}/pricing-advice"
    signal = client.get(path).json()["risk_signal"]
    assert signal["state"] == "preview"
    assert signal["probability"] == 0.37
    assert signal["baseline_probability"] == 0.5
    assert signal["natural_frequency_out_of_10"] == 4
    item = client.get(OVERVIEW).json()["items"][0]
    assert item["drop_probability"] == 0.37
    # Bozuk kayıt: 503 yerine güvenli düşüş.
    (case.folder / "manifest.json").write_bytes(b"{private")
    response = client.get(path)
    assert response.status_code == 200
    assert response.json()["risk_signal"]["reasons"] == ["shadow_read_error"]
    overview = client.get(OVERVIEW)
    assert overview.status_code == 200
    assert overview.json()["items"][0]["shadow_reasons"] == ["shadow_read_error"]
    assert "private" not in overview.text + response.text


def test_missing_shadow_records_are_unavailable_not_errors(stub, monkeypatch, tmp_path):
    from tests.support.shadow_display import display_case

    _, client = stub
    case = display_case(tmp_path)
    config = case.config.model_copy(update=dict(records_dir=str(tmp_path / "yok")))
    data = statistics_snapshot(product=case.product)
    monkeypatch.setattr(
        read, "read_product_statistics", lambda conn, key, reference_at=None: data
    )
    monkeypatch.setattr(read, "read_seller_overview", lambda conn: (data,))
    monkeypatch.setattr(preview, "load_config", lambda: config)
    monkeypatch.setattr(main, "utc_now", lambda: NOW)
    path = f"/api/v1/seller/products/{case.product.product_key}/pricing-advice"
    assert client.get(path).json()["risk_signal"]["reasons"] == [
        "shadow_record_missing"
    ]
    assert client.get(OVERVIEW).json()["items"][0]["shadow_reasons"] == [
        "shadow_record_missing"
    ]


# --- Ağır kütüphane yüklenmez -------------------------------------------------


def test_pricing_engine_and_app_do_not_load_model_libraries():
    code = """
import pickle, socket, sys
def forbidden(*args, **kwargs):
    raise AssertionError("Model, pickle veya ağ kullanıldı")
pickle.load = pickle.loads = socket.create_connection = forbidden
from app.seller import pricing
from app.api.main import create_app
create_app()
tariff = pricing.resolve_tariff("trendyol")
market = pricing.MarketInputs(offers=(), low_30d_kurus=4000000)
advice = pricing.build_pricing_advice(market, tariff, cost_kurus=3500000)
assert advice.bands is not None
heavy = {'numpy', 'sklearn', 'lightgbm'}
assert not any(name.split('.')[0] in heavy for name in sys.modules), sorted(
    name for name in sys.modules if name.split('.')[0] in heavy
)
"""
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stderr


# --- Gerçek test veritabanıyla uçtan uca --------------------------------------


def test_seller_endpoints_read_the_test_database(client, world, monkeypatch):
    add_run(world, START, {"a": ("offer", 4_100_000), "b": ("offer", 4_200_000)})
    add_run(
        world,
        START + timedelta(days=1),
        {"a": ("offer", 4_150_000), "b": "sold_out", "c": ("offer", 4_400_000)},
    )
    missing = {"state": "unavailable", "reasons": ("shadow_record_missing",)}
    monkeypatch.setattr(
        preview,
        "preview_for_products",
        lambda products, config=None, now=None: {
            product.product_id: {**missing, "forecast": None, "generated_at": now}
            for product in products
        },
    )
    monkeypatch.setattr(
        preview,
        "preview_for",
        lambda product, config=None, now=None: {
            **missing,
            "forecast": None,
            "generated_at": now,
        },
    )
    # İstek anı 40 gün sonra; 10 günlük dip yine son tura sabitlenir.
    monkeypatch.setattr(main, "utc_now", lambda: START + timedelta(days=40))
    overview = client.get(OVERVIEW)
    assert overview.status_code == 200
    items = overview.json()["items"]
    assert [item["product"]["product_key"] for item in items] == [
        KEY,
        "samsung_s24_256gb",
    ]
    assert items[0]["market_min_kurus"] == 4_150_000
    assert items[0]["platform_low_10d"] == 4_100_000
    assert items[0]["is_stale"] is True
    assert "stale_data" in items[0]["warning_codes"]
    advice = client.get(
        ADVICE, params={"platform": "trendyol", "cost_inc_vat_kurus": 3_500_000}
    )
    assert advice.status_code == 200
    body = advice.json()
    assert [offer["listing_id"] for offer in body["offers"]] == ["a", "b"]
    assert body["market_summary"]["p1_kurus"] == 4_150_000
    assert [
        (low["platform"], low["low_10d_kurus"])
        for low in body["market_summary"]["platform_low_10d"]
    ] == [("trendyol", 4_100_000)]
    assert body["breakeven"]["floor_cash_kurus"] == 3_809_570
    # Pasif ürün, ürün detayındaki gibi okunur; bilinmeyen ürün 404 alır.
    passive = client.get(ADVICE.replace(KEY, "poco_x6_pro_512gb")).json()
    assert passive["product"]["active"] is False
    assert passive["state"] == "no_history"
    assert passive["bands"] is None
    assert client.get(ADVICE.replace(KEY, "unknown_phone")).status_code == 404
