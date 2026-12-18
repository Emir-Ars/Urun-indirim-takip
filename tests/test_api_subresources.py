"""Yeni salt okunur alt kaynak uçları ve aykırı teklif işaretlemesi."""

from dataclasses import dataclass, replace
from datetime import timedelta
import re

import pytest

from app.api import main, models
from app.api.outliers import OutlierFlag, detect_offer_outliers
from app.database import read
from tests.support.price_statistics import CIMRI, START, run, snapshot
from tests.support.read_world import KEY, add_run
from tests.support.summary_rows import summary_rows

ETAG = re.compile(r'^W/"[0-9a-f]{32}"$')
NOW = START + timedelta(hours=2)
BASE = f"/api/v1/products/{KEY}"
PRODUCT_PATHS = (
    f"{BASE}/offers",
    f"{BASE}/history",
    f"{BASE}/cimri-history",
    f"{BASE}/statistics",
)
CATALOG_PATHS = ("/api/v1/brands", "/api/v1/platforms")


# --- Aykırı değer kuralları -------------------------------------------------


@dataclass(frozen=True)
class Offer:
    current_price: int | None
    outcome: str | None = "offer"


def offers(*prices):
    return tuple(Offer(price) for price in prices)


def flags(items, **kwargs):
    return [
        flag.outlier_reason if flag.is_outlier else None
        for flag in detect_offer_outliers(items, **kwargs)
    ]


def test_no_offer_and_single_offer_are_never_flagged():
    assert detect_offer_outliers(()) == ()
    assert flags(offers(1000)) == [None]
    assert flags(offers(1000), low_30d_kurus=100000) == [None]


@pytest.mark.parametrize(
    "prices, low, expected",
    [
        ((8000, 10000), None, ["ratio_low", None]),
        ((10000, 8000), None, [None, "ratio_low"]),
        # Sınır: tam %85 aykırı değildir (kesin küçüktür kuralı).
        ((8500, 10000), None, [None, None]),
        ((8499, 10000, 10100, 10200), None, ["ratio_low", None, None, None]),
        ((9000, 10000), None, [None, None]),
        ((9000, 10000), 12000, ["ratio_low", None]),
        ((9600, 10000), 12000, [None, None]),
        # Aynı en düşük fiyattaki teklifler birlikte işaretlenir.
        ((8000, 8000, 10000), None, [None, None, None]),
        ((8000, 8000, 10000), 11000, ["ratio_low", "ratio_low", None]),
    ],
)
def test_two_to_four_offers_use_ratio_rule(prices, low, expected):
    assert flags(offers(*prices), low_30d_kurus=low) == expected


def test_five_or_more_offers_use_hampel_rule():
    # medyan 10100, MAD 100, sigma = max(148.26, 202) = 202, sınır 9595.
    assert flags(offers(10000, 10100, 10200, 10300, 6000)) == [
        None,
        None,
        None,
        None,
        "hampel_low",
    ]
    assert flags(offers(10000, 10100, 10200, 10300, 9600)) == [None] * 5
    # Hampel yalnız aşağı yöne bakar; çok pahalı teklif işaretlenmez.
    assert flags(offers(10000, 10100, 10200, 10300, 50000)) == [None] * 5
    # 5+ teklifte oran kuralı ve 30 günlük dip kullanılmaz.
    assert (
        flags(offers(10000, 10100, 10200, 10300, 9600), low_30d_kurus=99999)
        == [None] * 5
    )


def test_zero_mad_uses_floor_scale():
    # MAD = 0; taban ölçek sigma = 0,02 × 10000 = 200, sınır 9500.
    assert flags(offers(10000, 10000, 10000, 10000, 9700)) == [None] * 5
    assert flags(offers(10000, 10000, 10000, 10000, 9499)) == [None] * 4 + [
        "hampel_low"
    ]


def test_sold_out_error_and_unchecked_rows_are_excluded_and_never_flagged():
    items = offers(8000, 10000, 10100, 10200) + (
        Offer(None, "sold_out"),
        Offer(None, "sold_out"),
        Offer(None, "error"),
        Offer(None, None),
        Offer(None, "offer"),
    )
    # Yalnız 4 fiyatlı teklif sayılır: Hampel değil oran kuralı çalışır.
    assert flags(items) == ["ratio_low"] + [None] * 8


def test_detection_is_deterministic_and_keeps_input_order():
    items = offers(10300, 6000, 10000, 10200, 10100)
    first = detect_offer_outliers(items)
    assert first == detect_offer_outliers(list(items))
    assert first[1] == OutlierFlag(True, "hampel_low")
    assert sum(flag.is_outlier for flag in first) == 1


# --- Sahte okuma katmanıyla uçlar -------------------------------------------


def listing(page, platform, outcome="offer", price=None, stock=None, run_id=1):
    return read.ListingResult(
        run_id=run_id,
        listing_id=page,
        product_id=1,
        platform=platform,
        platform_name=platform.title(),
        platform_active=True,
        url=f"https://www.{platform}.com/urun-{page}",
        color="Siyah",
        listing_active=True,
        checked_at=START + timedelta(minutes=1) if outcome else None,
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
    listing("t1", "trendyol", price=10000),
    listing("t2", "trendyol", price=10100),
    listing("t3", "trendyol", price=10200, stock="Kritik Stok"),
    listing("t4", "trendyol", price=10300),
    listing("t5", "trendyol", price=6000),
    listing("h1", "hepsiburada", price=8000),
    listing("h2", "hepsiburada", price=10000),
    listing("h3", "hepsiburada", outcome="sold_out"),
    listing("h4", "hepsiburada", outcome="error"),
)
PAGES = tuple(check.listing_id for check in CHECKS)


def product_snapshot(checks=CHECKS):
    runs = (
        run(1, START - timedelta(days=1), 7000, pages=PAGES),
        run(2, START, 6000, pages=PAGES),
    )
    data = snapshot(*runs, cimri=CIMRI)
    best = next(check for check in checks if check.listing_id == "t5")
    return replace(data, checks=checks, best_offer=best, last_successful_offer=best)


@pytest.fixture
def api(stub, monkeypatch):
    pool, client = stub
    calls = []
    data = product_snapshot()

    def lookup(conn, key, history_days=30, cimri_days=366):
        calls.append((key, history_days, cimri_days))
        return data if key == KEY else None

    def statistics(conn, key, reference_at=None):
        calls.append((key, reference_at))
        lows = (
            read.PlatformLow10d(
                "hepsiburada",
                "Hepsiburada",
                8000,
                3,
                START - timedelta(days=2),
                START,
            ),
            read.PlatformLow10d(
                "trendyol", "Trendyol", 5500, 12, START - timedelta(days=9), START
            ),
        )
        return read.ProductStatisticsSnapshot(data, lows) if key == KEY else None

    breakdown = read.PlatformBreakdownSnapshot(
        summary_rows(),
        (
            read.PlatformOfferRow("hepsiburada", "Hepsiburada", 2),
            read.PlatformOfferRow("n11", "N11", 0),
            read.PlatformOfferRow("trendyol", "Trendyol", 3),
        ),
    )
    monkeypatch.setattr(read, "read_product", lookup)
    monkeypatch.setattr(read, "read_product_statistics", statistics)
    monkeypatch.setattr(read, "read_products_summary", lambda conn: summary_rows())
    monkeypatch.setattr(read, "read_platform_breakdown", lambda conn: breakdown)
    monkeypatch.setattr(main, "utc_now", lambda: NOW)
    return pool, client, calls


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json()["detail"]["code"] == code
    assert "private" not in response.text


@pytest.mark.parametrize("path", PRODUCT_PATHS + CATALOG_PATHS)
def test_new_endpoints_return_200_with_utc_and_currency(api, path):
    _, client, _ = api
    response = client.get(path)
    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "TRY"
    assert body["generated_at"] == "2024-11-01T09:00:00Z"
    assert "private" not in response.text
    assert "error_message" not in response.text


@pytest.mark.parametrize("path", PRODUCT_PATHS)
def test_unknown_product_returns_404(stub, path):
    pool, client = stub
    unknown = path.replace(KEY, "unknown_phone")
    assert_error(client.get(unknown), 404, "product_not_found")
    assert pool.borrowed == pool.returned == 1


@pytest.mark.parametrize(
    "path, params",
    [
        (f"{BASE}/history", {"days": "0"}),
        (f"{BASE}/history", {"days": "367"}),
        (f"{BASE}/history", {"days": "1.5"}),
        (f"{BASE}/cimri-history", {"days": "-1"}),
        (f"{BASE}/cimri-history", {"days": "private"}),
        (f"{BASE}/offers", {"platform": "Trendyol"}),
        (f"{BASE}/offers", {"platform": "a" * 33}),
        (f"{BASE}/offers", {"include_outliers": "belki"}),
        ("/api/v1/products/INVALID/statistics", {}),
        ("/api/v1/products/a-b/offers", {}),
    ],
)
def test_invalid_parameters_are_rejected_without_borrowing(stub, path, params):
    pool, client = stub
    assert_error(client.get(path, params=params), 422, "invalid_request")
    assert pool.borrowed == 0


def test_history_endpoints_pass_days_and_defaults_to_reader(api):
    _, client, calls = api
    client.get(f"{BASE}/history")
    client.get(f"{BASE}/history", params={"days": 7})
    client.get(f"{BASE}/cimri-history")
    client.get(f"{BASE}/cimri-history", params={"days": 90})
    assert calls == [(KEY, 30, 1), (KEY, 7, 1), (KEY, 1, 366), (KEY, 1, 90)]


def test_history_and_cimri_history_return_only_their_points(api):
    _, client, _ = api
    history = client.get(f"{BASE}/history", params={"days": 7}).json()
    assert history["days"] == 7
    assert history["product"]["product_key"] == KEY
    assert [point["run_id"] for point in history["points"]] == [1, 2]
    assert history["points"][-1]["best_price"] == 6000
    cimri = client.get(f"{BASE}/cimri-history").json()
    assert cimri["days"] == 366
    assert [point["price_kurus"] for point in cimri["points"]] == [1]
    assert cimri["points"][0]["source"] == "cimri"


def reasons(body):
    return {offer["listing_id"]: offer["outlier_reason"] for offer in body["offers"]}


def test_offers_are_flagged_separately_per_platform(api):
    _, client, _ = api
    body = client.get(f"{BASE}/offers").json()
    assert body["run_id"] == 2
    assert body["state"] == "offer"
    assert body["best_offer"]["listing_id"] == "t5"
    assert body["total_count"] == len(CHECKS) == len(body["offers"])
    assert body["outlier_count"] == 2
    # Trendyol (5 teklif) Hampel, Hepsiburada (2 fiyatlı teklif) oran kuralı.
    assert reasons(body) == {
        "t1": None,
        "t2": None,
        "t3": None,
        "t4": None,
        "t5": "hampel_low",
        "h1": "ratio_low",
        "h2": None,
        "h3": None,
        "h4": None,
    }
    assert all(
        offer["is_outlier"] == (offer["outlier_reason"] is not None)
        for offer in body["offers"]
    )


def test_offers_platform_filter_runs_detection_on_that_platform_only(api):
    _, client, _ = api
    body = client.get(f"{BASE}/offers", params={"platform": "hepsiburada"}).json()
    assert {offer["platform"] for offer in body["offers"]} == {"hepsiburada"}
    assert (body["total_count"], body["outlier_count"]) == (4, 1)
    assert reasons(body) == {"h1": "ratio_low", "h2": None, "h3": None, "h4": None}
    # Platform süzgeci ürünün kayıtlı en ucuz teklifini değiştirmez.
    assert body["best_offer"]["listing_id"] == "t5"
    empty = client.get(f"{BASE}/offers", params={"platform": "n11"}).json()
    assert (empty["offers"], empty["total_count"], empty["outlier_count"]) == (
        [],
        0,
        0,
    )


def test_offers_without_outliers_keep_detected_count(api):
    _, client, _ = api
    body = client.get(f"{BASE}/offers", params={"include_outliers": "false"}).json()
    assert body["total_count"] == len(CHECKS)
    assert body["outlier_count"] == 2
    assert len(body["offers"]) == len(CHECKS) - 2
    assert not any(offer["is_outlier"] for offer in body["offers"])
    assert {"t5", "h1"}.isdisjoint(reasons(body))


def test_offers_pass_30_day_low_to_each_platform_group(monkeypatch):
    seen = []

    def spy(group, *, low_30d_kurus=None):
        seen.append(({item.platform for item in group}, low_30d_kurus))
        return detect_offer_outliers(group, low_30d_kurus=low_30d_kurus)

    monkeypatch.setattr(models, "detect_offer_outliers", spy)
    runs = (
        run(1, START - timedelta(days=31), 12000, pages=PAGES),
        run(2, START - timedelta(days=10), 11000, pages=PAGES),
        run(3, START, 6000, pages=PAGES),
    )
    data = replace(snapshot(*runs), checks=CHECKS)
    models.product_offers_response(data, NOW)
    assert seen == [({"hepsiburada"}, 6000), ({"trendyol"}, 6000)]


def test_statistics_returns_platform_lows_and_scarcity(api):
    _, client, calls = api
    body = client.get(f"{BASE}/statistics").json()
    # Pencere istek anına değil, ürünün son tamamlanmış turuna sabitlenir.
    assert calls == [(KEY, None)]
    assert [item["platform"] for item in body["platform_low_10d"]] == [
        "hepsiburada",
        "trendyol",
    ]
    trendyol = body["platform_low_10d"][1]
    assert (trendyol["low_10d_kurus"], trendyol["observations"]) == (5500, 12)
    assert trendyol["period_started_at"] == "2024-10-23T07:00:00Z"
    assert body["offer_summary"] == {
        "total_listings": 9,
        "in_stock_count": 6,
        "critical_stock_count": 1,
        "sold_out_count": 1,
        "error_count": 1,
        "scarcity_ratio": pytest.approx((1 + 0.5 * 1) / 9),
    }
    assert body["statistics"]["source_run_id"] == 2
    assert body["product"]["product_key"] == KEY


@pytest.mark.parametrize(
    "checks, expected",
    [
        ((), 0.0),
        ((listing("a", "trendyol", outcome="sold_out"),), 1.0),
        (
            (
                listing("a", "trendyol", price=100, stock="Kritik Stok"),
                listing("b", "trendyol", price=100, stock="Kritik Stok"),
            ),
            0.5,
        ),
        ((listing("a", "trendyol", outcome=None),), 0.0),
    ],
)
def test_scarcity_ratio_bounds(checks, expected):
    data = replace(product_snapshot(), checks=checks)
    response = models.product_statistics_response(
        read.ProductStatisticsSnapshot(data, ()), NOW
    )
    assert response.offer_summary.scarcity_ratio == expected
    assert response.offer_summary.total_listings == len(checks)


def test_brands_are_sorted_by_products_then_name_and_add_up(api):
    _, client, _ = api
    body = client.get("/api/v1/brands").json()
    assert [
        (b["brand"], b["products"], b["offers"], b["min_price"], b["max_price"])
        for b in body["brands"]
    ] == [
        ("Apple", 2, 2, 50000, 70000),
        ("POCO", 1, 0, None, None),
        ("Samsung", 1, 1, 40000, 40000),
        ("Xiaomi", 1, 0, None, None),
    ]
    assert body["brands"][0]["storages_gb"] == [128, 256]
    assert body["brands"][2]["storages_gb"] == [1024]
    assert sum(b["products"] for b in body["brands"]) == len(summary_rows())


def test_platforms_count_leaders_and_offers_from_one_snapshot(api):
    _, client, _ = api
    body = client.get("/api/v1/platforms").json()
    assert [
        (p["platform"], p["platform_name"], p["leader_products"], p["offered_products"])
        for p in body["platforms"]
    ] == [
        ("trendyol", "Trendyol", 2, 3),
        ("hepsiburada", "Hepsiburada", 1, 2),
        ("n11", "N11", 0, 0),
    ]
    offer_products = sum(1 for row in summary_rows() if row.state == "offer")
    assert sum(p["leader_products"] for p in body["platforms"]) == offer_products
    assert all(p["leader_products"] <= p["offered_products"] for p in body["platforms"])


def test_empty_catalog_gives_empty_breakdowns(stub):
    _, client = stub
    assert client.get("/api/v1/brands").json()["brands"] == []
    assert client.get("/api/v1/platforms").json()["platforms"] == []


@pytest.mark.parametrize("path", PRODUCT_PATHS + CATALOG_PATHS)
def test_new_endpoints_support_etag_and_304(api, monkeypatch, path):
    _, client, _ = api
    first = client.get(path)
    etag = first.headers["ETag"]
    assert ETAG.fullmatch(etag)
    assert first.headers["Cache-Control"] == "no-cache"
    # Yalnız istek anı değişince ETag aynı kalır.
    monkeypatch.setattr(main, "utc_now", lambda: NOW + timedelta(minutes=5))
    again = client.get(path, headers={"If-None-Match": etag})
    assert again.status_code == 304
    assert again.content == b""
    assert again.headers["ETag"] == etag


def test_openapi_documents_new_endpoints(stub):
    _, client = stub
    spec = client.get("/openapi.json").json()
    offers = spec["paths"]["/api/v1/products/{product_key}/offers"]["get"]
    params = {entry["name"]: entry for entry in offers["parameters"]}
    assert set(params) == {"product_key", "platform", "include_outliers"}
    assert params["include_outliers"]["schema"]["default"] is True
    for name, default in (("history", 30), ("cimri-history", 366)):
        operation = spec["paths"][f"/api/v1/products/{{product_key}}/{name}"]["get"]
        days = {entry["name"]: entry["schema"] for entry in operation["parameters"]}
        assert days["days"] == {
            **days["days"],
            "default": default,
            "minimum": 1,
            "maximum": 366,
        }
    for path in PRODUCT_PATHS + CATALOG_PATHS:
        template = path.replace(KEY, "{product_key}")
        operation = spec["paths"][template]["get"]
        assert operation["tags"] == ["Ürünler"]
        assert {"404", "422", "503"} <= set(operation["responses"])
    schemas = spec["components"]["schemas"]
    reason = schemas["OfferWithOutlierResponse"]["properties"]["outlier_reason"]
    assert {"enum": ["hampel_low", "ratio_low"], "type": "string"} in reason["anyOf"]
    assert "error_message" not in schemas["OfferWithOutlierResponse"]["properties"]
    assert schemas["ProductStatisticsResponse"]["properties"]["currency"] == {
        "const": "TRY",
        "default": "TRY",
        "title": "Currency",
        "type": "string",
    }


# --- Gerçek test veritabanıyla uçtan uca ------------------------------------


def test_real_offers_and_statistics_read_the_test_database(client, world, monkeypatch):
    add_run(world, START, {"a": ("offer", 9000), "b": ("offer", 9500), "c": "error"})
    add_run(
        world,
        START + timedelta(days=1),
        {"a": ("offer", 10000), "b": "sold_out", "c": ("offer", 8000)},
    )
    # İstek anı son turdan 40 gün sonra: eski bir teslim paketindeki gibi.
    monkeypatch.setattr(main, "utc_now", lambda: START + timedelta(days=40))
    offers = client.get(f"{BASE}/offers").json()
    assert [offer["listing_id"] for offer in offers["offers"]] == ["a", "b", "c"]
    assert offers["outlier_count"] == 0
    assert offers["best_offer"]["listing_id"] == "c"
    statistics = client.get(f"{BASE}/statistics").json()
    # Pencere son tamamlanmış turdan geriye 10 gündür; istek anı 40 gün sonra
    # olsa da dip boş kalmaz ve bir gün önceki ilk tur da sayılır.
    assert [
        (item["platform"], item["low_10d_kurus"], item["observations"])
        for item in statistics["platform_low_10d"]
    ] == [("hepsiburada", 8000, 1), ("trendyol", 9000, 3)]
    assert statistics["offer_summary"]["sold_out_count"] == 1
    assert statistics["offer_summary"]["critical_stock_count"] == 0
    brands = client.get("/api/v1/brands").json()["brands"]
    assert [(b["brand"], b["offers"]) for b in brands] == [
        ("Apple", 1),
        ("Samsung", 0),
    ]
    platforms = client.get("/api/v1/platforms").json()["platforms"]
    assert [
        (p["platform"], p["leader_products"], p["offered_products"]) for p in platforms
    ] == [("hepsiburada", 1, 1), ("trendyol", 0, 1)]
