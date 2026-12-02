"""AppTest ve tarayıcı önizlemesi için ortak, açıkça yapay ekran verisi."""

from datetime import date, datetime, timedelta, timezone

import httpx

from app.api.schemas import (
    ErrorCodeCount,
    ForecastResponse,
    HistoryResponse,
    IndicatorResponse,
    ListingResponse,
    MarketResponse,
    PredictionResponse,
    ProductResponse,
    ProductSummaryItem,
    ProductSummaryResponse,
    RunResponse,
    RunSummaryItem,
    RunsResponse,
    StatisticsResponse,
    StatusResponse,
    VolatilityResponse,
)
from app.contracts import Product
from app.ui.api_client import ApiClient
from app.ui.presentation import ISTANBUL

# AppTest'in süre sınırı yalnız takılan bir çalıştırmayı yakalamak içindir.
# Varsayılan 3 sn, yavaş makinede (CI, ilk içe aktarmalar) doğru ekranı da
# düşürebilir.
APP_TEST_TIMEOUT = 30
AT = datetime(2026, 10, 9, 9, tzinfo=timezone.utc)
PRODUCTS = (
    Product(
        product_id=1,
        product_key="apple_iphone_15_128gb",
        brand="Apple",
        model="iPhone 15",
        storage_gb=128,
    ),
    Product(
        product_id=2,
        product_key="samsung_galaxy_s24_256gb",
        brand="Samsung",
        model="Galaxy S24",
        storage_gb=256,
    ),
)
SCENARIOS = (
    "Teklif ve grafik boşlukları",
    "Tek fiyat gözlemi",
    "Eski teklif",
    "Kısmi kapsam",
    "Bütün sayfalar stoksuz",
    "Fiyat doğrulanamadı",
    "Yalnız Cimri geçmişi",
    "Cimri geçmişi yok",
    "Fiyatların hepsi eksik",
    "API bağlantı hatası",
    "Bozuk API cevabı",
    "Etkin telefon yok",
    "Tahmin gösterimi açık (yapay)",
    "Güncel tahmin kaydı yok",
    "Tahmin için kısa geçmiş",
    "Tahmin için eksik günler",
    "Tahminde görülmemiş aile",
    "Tahmin API hatası",
    "Bozuk tahmin cevabı",
)


def sample_prediction(
    state="closed",
    *,
    now=AT,
    reasons=None,
    probability=0.12345,
    price=5664900,
):
    day = now.astimezone(ISTANBUL).date() - timedelta(days=1)
    defaults = {
        "closed": ("display_closed",),
        "unavailable": ("expected_daily_record_missing",),
        "insufficient_data": ("history_below_30",),
        "available": (),
    }
    forecast = None
    if state == "available":
        forecast = ForecastResponse(
            probability=probability,
            model_name="r2_platt",
            anchor_day=day,
            anchor_at=datetime.combine(day, datetime.min.time(), timezone.utc).replace(
                hour=19, minute=34, second=37
            ),
            reference_price_kurus=price,
            target_start=day + timedelta(days=1),
            target_end=day + timedelta(days=7),
            recorded_at=now,
            listing_count=10,
        )
    return PredictionResponse(
        state=state,
        reasons=defaults[state] if reasons is None else reasons,
        forecast=forecast,
        generated_at=now,
    )


def sample_history(run_id=1, **updates) -> HistoryResponse:
    started = AT - timedelta(hours=12 * (7 - run_id))
    fields = dict(
        run_id=run_id,
        product_id=1,
        run_started_at=started,
        run_finished_at=started + timedelta(minutes=30),
        planned_pages=2,
        answered_pages=2,
        offer_pages=2,
        sold_out_pages=0,
        error_pages=0,
        best_price=3000001 - run_id * 10000,
        best_listing_id="a",
        best_checked_at=started + timedelta(minutes=5),
        last_checked_at=started + timedelta(minutes=20),
        previous_run_id=run_id - 1 if run_id > 1 else None,
        previous_best_price=3000001 - (run_id - 1) * 10000 if run_id > 1 else None,
        hours_since_previous=12.0 if run_id > 1 else None,
        comparable_with_previous=run_id > 1,
        planned_listing_ids=("a", "b"),
        partial=False,
        unchecked_pages=0,
    )
    fields.update(updates)
    return HistoryResponse(**fields)


def sample_offer(run_id=7, **updates) -> ListingResponse:
    fields = dict(
        run_id=run_id,
        listing_id="a",
        product_id=1,
        platform="trendyol",
        platform_name="Trendyol",
        platform_active=True,
        url="https://example.com/ornek-telefon",
        offer_url=None,
        color="Siyah",
        listing_active=True,
        checked_at=AT + timedelta(minutes=5),
        outcome="offer",
        current_price=2930001,
        original_price=3150000,
        seller_name="Örnek Satıcı",
        seller_rating=9.25,
        seller_rating_scale=10.0,
        stock_status="Stokta Var",
        error_code=None,
    )
    fields.update(updates)
    return ListingResponse(**fields)


def sample_market(day=date(2026, 10, 8), price=2950000) -> MarketResponse:
    return MarketResponse(
        day=day,
        price_kurus=price,
        source="cimri",
        source_product_id="12345",
        source_url="https://example.com/ornek-gecmis",
        captured_at=AT,
    )


def sample_product(
    scenario=SCENARIOS[0], *, now=AT + timedelta(minutes=30), product=PRODUCTS[0]
):
    history = (
        sample_history(1),
        sample_history(2),
        sample_history(
            3,
            best_price=None,
            best_listing_id=None,
            best_checked_at=None,
            offer_pages=0,
            sold_out_pages=2,
        ),
        sample_history(4),
        sample_history(5),
        sample_history(
            6,
            answered_pages=1,
            offer_pages=1,
            partial=True,
            unchecked_pages=1,
            comparable_with_previous=False,
        ),
        sample_history(7, comparable_with_previous=False),
    )
    current = history[-1]
    best = sample_offer()
    previous = sample_offer(
        6, current_price=history[-2].best_price, checked_at=history[-2].best_checked_at
    )
    other = sample_offer(
        listing_id="b",
        platform="hepsiburada",
        platform_name="Hepsiburada",
        current_price=2990000,
        original_price=None,
        seller_name="İkinci Örnek Satıcı",
    )
    checks, state = (best, other), "offer"
    market = tuple(
        sample_market(
            date(2026, 9, 29) + timedelta(days=i),
            None if i in (3, 4) else 3100000 - i * 15000,
        )
        for i in range(10)
    )
    if scenario == "Kısmi kapsam":
        other = other.model_copy(
            update=dict(
                outcome="error",
                current_price=None,
                error_code="network",
                stock_status=None,
            )
        )
        current = current.model_copy(
            update=dict(answered_pages=1, offer_pages=1, error_pages=1, partial=True)
        )
        history = history[:-1] + (current,)
        checks = best, other
    elif scenario in (
        "Bütün sayfalar stoksuz",
        "Fiyat doğrulanamadı",
        "Fiyatların hepsi eksik",
    ):
        sold_out = scenario == "Bütün sayfalar stoksuz"
        state = "sold_out" if sold_out else "unverified"
        checks = tuple(
            offer.model_copy(
                update=dict(
                    outcome="sold_out" if sold_out else "error",
                    current_price=None,
                    original_price=None,
                    seller_name=None,
                    seller_rating=None,
                    seller_rating_scale=None,
                    stock_status="Tükendi" if sold_out else None,
                    error_code=None if sold_out else "parse",
                )
            )
            for offer in checks
        )
        current = current.model_copy(
            update=dict(
                answered_pages=2 if sold_out else 0,
                offer_pages=0,
                sold_out_pages=2 if sold_out else 0,
                error_pages=0 if sold_out else 2,
                best_price=None,
                best_listing_id=None,
                best_checked_at=None,
                partial=not sold_out,
            )
        )
        history = history[:-1] + (current,)
        best = None
    elif scenario == "Yalnız Cimri geçmişi":
        state, current, best, previous, history, checks = (
            "no_history",
            None,
            None,
            None,
            (),
            (),
        )
    elif scenario == "Cimri geçmişi yok":
        market = ()
    elif scenario == "Tek fiyat gözlemi":
        current = current.model_copy(
            update=dict(
                previous_run_id=None,
                previous_best_price=None,
                hours_since_previous=None,
                comparable_with_previous=False,
            )
        )
        history = (current,)
        market = market[-1:]
    if scenario == "Fiyatların hepsi eksik":
        history = tuple(
            point.model_copy(
                update=dict(
                    best_price=None,
                    best_checked_at=None,
                    best_listing_id=None,
                    answered_pages=2,
                    offer_pages=0,
                    sold_out_pages=2,
                    error_pages=0,
                    partial=False,
                    unchecked_pages=0,
                )
            )
            for point in history
        )
        market = tuple(
            point.model_copy(update=dict(price_kurus=None)) for point in market
        )
    scope_reasons = (
        ("no_history",)
        if current is None
        else ("incomplete_scope",) if current.partial else ()
    )
    scope = history[-1:] if history and not current.partial else ()
    period = dict(
        period_started_at=current.run_started_at if scope else None,
        period_ended_at=current.run_started_at if current else None,
        observations=sum(point.best_price is not None for point in scope),
    )
    if scope_reasons:
        period = dict(period_started_at=None, period_ended_at=None, observations=0)
    statistics = StatisticsResponse(
        source_run_id=current.run_id if current else None,
        scope_started_at=period["period_started_at"],
        scope_ended_at=period["period_ended_at"],
        scope_runs=len(scope),
        planned_listing_ids=current.planned_listing_ids if current else (),
        low_30d=IndicatorResponse(
            value=None, reasons=scope_reasons or ("insufficient_period",), **period
        ),
        high_in_scope=IndicatorResponse(
            value=(
                None
                if scope_reasons
                else max(
                    (p.best_price for p in scope if p.best_price is not None),
                    default=None,
                )
            ),
            reasons=scope_reasons
            or (("no_prices",) if not period["observations"] else ()),
            **period,
        ),
        volatility_30d=VolatilityResponse(
            value=None,
            reasons=scope_reasons or ("insufficient_transitions", "insufficient_days"),
            transitions=0,
            days=0,
            **period,
        ),
    )
    age = max(0.0, (now - best.checked_at).total_seconds()) if best else None
    if scenario == "Eski teklif" and best:
        best = best.model_copy(update=dict(checked_at=now - timedelta(hours=18)))
        checks = best, other
        current = current.model_copy(update=dict(best_checked_at=best.checked_at))
        history = history[:-1] + (current,)
        age = 18 * 3600.0
    if best is not None:
        previous = best
    return ProductResponse(
        product=product,
        state=state,
        current=(
            current.model_copy(update={"product_id": product.product_id})
            if current
            else None
        ),
        checks=tuple(
            p.model_copy(update={"product_id": product.product_id}) for p in checks
        ),
        best_offer=(
            best.model_copy(update={"product_id": product.product_id}) if best else None
        ),
        last_successful_offer=(
            previous.model_copy(update={"product_id": product.product_id})
            if previous
            else None
        ),
        history=tuple(
            p.model_copy(update={"product_id": product.product_id}) for p in history
        ),
        cimri_history=market,
        statistics=statistics,
        generated_at=now,
        price_age_seconds=age,
        is_stale=age >= 18 * 3600 if age is not None else None,
    )


def sample_status() -> StatusResponse:
    return StatusResponse(
        running=None,
        completed=RunResponse(
            run_id=99,
            trigger="scheduled",
            status="completed",
            started_at=AT,
            finished_at=AT + timedelta(minutes=30),
            planned_count=2,
        ),
    )


def sample_products_summary(
    *, now=AT + timedelta(minutes=30)
) -> ProductSummaryResponse:
    extra_products = (
        Product(
            product_id=3,
            product_key="xiaomi_14t_pro_512gb",
            brand="Xiaomi",
            model="14T Pro",
            storage_gb=512,
        ),
        Product(
            product_id=4,
            product_key="poco_x6_pro_256gb",
            brand="POCO",
            model="X6 Pro",
            storage_gb=256,
        ),
    )
    items = (
        ProductSummaryItem(
            product=PRODUCTS[0],
            state="offer",
            run_id=7,
            best_price=2930001,
            previous_best_price=3000001,
            price_change_kurus=-70000,
            price_change_pct=-2.33,
            comparable_with_previous=True,
            platform="trendyol",
            platform_name="Trendyol",
            seller_name="Örnek Satıcı",
            stock_status="Stokta Var",
            checked_at=now - timedelta(minutes=15),
            planned_pages=2,
            answered_pages=2,
            error_pages=0,
            partial=False,
            is_stale=False,
            low_30d_price=2900000,
            offer_url="https://www.trendyol.com/apple/phone-p-1?merchantId=7",
            url="https://www.trendyol.com/apple/phone-p-1",
        ),
        ProductSummaryItem(
            product=PRODUCTS[1],
            state="offer",
            run_id=7,
            best_price=3499900,
            previous_best_price=3450000,
            price_change_kurus=49900,
            price_change_pct=1.45,
            comparable_with_previous=True,
            platform="hepsiburada",
            platform_name="Hepsiburada",
            seller_name="İkinci Örnek Satıcı",
            stock_status="Kritik Stok",
            checked_at=now - timedelta(minutes=20),
            planned_pages=3,
            answered_pages=3,
            error_pages=0,
            partial=False,
            is_stale=False,
            low_30d_price=3499900,
            offer_url=None,
            url="https://www.hepsiburada.com/samsung-s24-p-HBC1",
        ),
        ProductSummaryItem(
            product=extra_products[0],
            state="sold_out",
            run_id=7,
            best_price=None,
            previous_best_price=None,
            price_change_kurus=None,
            price_change_pct=None,
            comparable_with_previous=False,
            platform=None,
            platform_name=None,
            seller_name=None,
            stock_status=None,
            checked_at=None,
            planned_pages=2,
            answered_pages=2,
            error_pages=0,
            partial=False,
            is_stale=None,
            low_30d_price=3850000,
            offer_url=None,
            url=None,
        ),
        ProductSummaryItem(
            product=extra_products[1],
            state="offer",
            run_id=7,
            best_price=1949900,
            previous_best_price=2099900,
            price_change_kurus=-150000,
            price_change_pct=-7.14,
            comparable_with_previous=True,
            platform="hepsiburada",
            platform_name="Hepsiburada",
            seller_name="POCO Satıcısı",
            stock_status="Stokta Var",
            checked_at=now - timedelta(hours=20),
            planned_pages=2,
            answered_pages=2,
            error_pages=0,
            partial=False,
            is_stale=True,
            low_30d_price=1920000,
            offer_url=None,
            url="https://www.hepsiburada.com/poco-x6-pro-p-HBC2",
        ),
    )
    return ProductSummaryResponse(
        items=items,
        total_count=len(items),
        filtered_count=len(items),
        generated_at=now,
        currency="TRY",
    )


def sample_runs(*, now=AT + timedelta(minutes=30)) -> RunsResponse:
    runs = (
        RunSummaryItem(
            run_id=99,
            trigger="scheduled",
            status="completed",
            started_at=now - timedelta(minutes=45),
            finished_at=now - timedelta(minutes=10),
            duration_seconds=2100.0,
            planned_count=392,
            offer_count=248,
            sold_out_count=144,
            error_count=0,
            unchecked_count=0,
            error_codes=(),
        ),
        RunSummaryItem(
            run_id=98,
            trigger="scheduled",
            status="completed",
            started_at=now - timedelta(hours=12, minutes=45),
            finished_at=now - timedelta(hours=12, minutes=9),
            duration_seconds=2160.0,
            planned_count=392,
            offer_count=245,
            sold_out_count=145,
            error_count=2,
            unchecked_count=0,
            error_codes=(ErrorCodeCount(code="network", count=2),),
        ),
    )
    return RunsResponse(runs=runs, generated_at=now)


def preview_client(scenario: str) -> ApiClient:
    def respond(request):
        if scenario == "API bağlantı hatası":
            raise httpx.ConnectError("Sahte bağlantı hatası", request=request)
        if scenario == "Bozuk API cevabı":
            return httpx.Response(200, content=b"{}")
        if request.url.path == "/health":
            return httpx.Response(200, json={"ready": True})
        if request.url.path == "/api/v1/products":
            return httpx.Response(
                200,
                json=(
                    []
                    if scenario == "Etkin telefon yok"
                    else [p.model_dump(mode="json") for p in PRODUCTS]
                ),
            )
        if request.url.path == "/api/v1/products/summary":
            summary = sample_products_summary(now=datetime.now(timezone.utc))
            if scenario == "Etkin telefon yok":
                summary = summary.model_copy(
                    update={"items": (), "total_count": 0, "filtered_count": 0}
                )
            return httpx.Response(200, json=summary.model_dump(mode="json"))
        if request.url.path == "/api/v1/runs":
            return httpx.Response(
                200,
                json=sample_runs(now=datetime.now(timezone.utc)).model_dump(
                    mode="json"
                ),
            )
        if request.url.path == "/api/v1/status":
            return httpx.Response(200, json=sample_status().model_dump(mode="json"))
        prediction_path = request.url.path.endswith("/prediction")
        key = (
            request.url.path.rsplit("/", 2)[-2]
            if prediction_path
            else request.url.path.rsplit("/", 1)[-1]
        )
        product = next(p for p in PRODUCTS if p.product_key == key)
        if prediction_path:
            if scenario == "Tahmin API hatası":
                return httpx.Response(
                    503,
                    json={
                        "detail": {
                            "code": "prediction_unavailable",
                            "message": "Tahmin kaydı şu anda doğrulanamıyor.",
                        }
                    },
                )
            if scenario == "Bozuk tahmin cevabı":
                return httpx.Response(200, content=b"{}")
            state, reasons = {
                "Tahmin gösterimi açık (yapay)": ("available", ()),
                "Güncel tahmin kaydı yok": (
                    "unavailable",
                    ("expected_daily_record_missing",),
                ),
                "Tahmin için kısa geçmiş": ("insufficient_data", ("history_below_30",)),
                "Tahmin için eksik günler": (
                    "insufficient_data",
                    ("recent_missing_over_30_percent",),
                ),
                "Tahminde görülmemiş aile": (
                    "insufficient_data",
                    ("family_not_in_training",),
                ),
            }.get(scenario, ("closed", ("display_closed",)))
            response = sample_prediction(
                state,
                reasons=reasons,
                now=datetime.now(timezone.utc),
                probability=0.12345 if product == PRODUCTS[0] else 0.237,
                price=5664900 if product == PRODUCTS[0] else 3499900,
            )
            return httpx.Response(200, json=response.model_dump(mode="json"))
        snapshot = sample_product(
            scenario, now=datetime.now(timezone.utc), product=product
        )
        days = int(request.url.params["history_days"])
        cimri_days = int(request.url.params["cimri_days"])
        history = (
            tuple(
                p
                for p in snapshot.history
                if p.run_started_at
                >= snapshot.history[-1].run_started_at - timedelta(days=days)
            )
            if snapshot.history
            else ()
        )
        market = (
            tuple(
                p
                for p in snapshot.cimri_history
                if p.day
                >= snapshot.cimri_history[-1].day - timedelta(days=cimri_days - 1)
            )
            if snapshot.cimri_history
            else ()
        )
        snapshot = snapshot.model_copy(
            update={"history": history, "cimri_history": market}
        )
        return httpx.Response(200, json=snapshot.model_dump(mode="json"))

    return ApiClient(transport=httpx.MockTransport(respond))


def messages(app):
    return "\n".join(
        str(element.value)
        for kind in ("caption", "text", "markdown", "info", "warning", "error")
        for element in app.get(kind)
    )
