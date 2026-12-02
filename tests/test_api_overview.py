"""Ana sayfa özeti ve karşılaştırma anahtarı kuralları (veritabanısız)."""

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.api.main import parse_compare_keys
from app.api.models import overview_response
from app.api.schemas import OverviewCounts
from app.database.read import OverviewSnapshot, RunSummaryRow
from tests.support.summary_rows import CHECKED_AT, summary_row, summary_rows

NOW = CHECKED_AT + timedelta(hours=1)
RUN = RunSummaryRow(
    run_id=42,
    trigger="scheduled",
    status="completed",
    started_at=datetime(2026, 12, 1, 19, 0, tzinfo=timezone.utc),
    finished_at=datetime(2026, 12, 1, 19, 31, tzinfo=timezone.utc),
    planned_count=10,
    offer_count=7,
    sold_out_count=2,
    error_count=1,
    unchecked_count=0,
    error_codes=(("network", 1),),
)


def ids(items):
    return [item.product.product_id for item in items]


def test_overview_counts_brands_leaders_and_opportunities():
    response = overview_response(OverviewSnapshot(summary_rows(), RUN), NOW)
    assert response.counts.model_dump() == {
        "total": 5,
        "offer": 3,
        "sold_out": 1,
        "unverified": 0,
        "no_history": 1,
        "stale": 0,
    }
    assert [(b.brand, b.products, b.offers) for b in response.brands] == [
        ("Apple", 2, 2),
        ("POCO", 1, 0),
        ("Samsung", 1, 1),
        ("Xiaomi", 1, 0),
    ]
    assert [
        (p.platform, p.platform_name, p.products) for p in response.platform_leaders
    ] == [
        ("trendyol", "Trendyol", 2),
        ("hepsiburada", "Hepsiburada", 1),
    ]
    # 2 yükseldi, 3'ün değişimi karşılaştırılabilir değil: yalnız 1 düşüş sayılır.
    assert ids(response.top_drops) == [1]
    assert response.top_drops[0].price_change_pct == -9.09
    assert ids(response.near_low) == [2, 1]
    assert response.last_run.run_id == 42
    assert response.last_run.duration_seconds == 1860.0
    assert [(c.code, c.count) for c in response.last_run.error_codes] == [
        ("network", 1)
    ]
    assert response.currency == "TRY"


def test_overview_lists_keep_at_most_five_and_count_stale_prices():
    rows = tuple(
        summary_row(
            index,
            "Apple",
            f"Model {index}",
            128,
            price=100000 - index * 1000,
            previous=100000,
            comparable=True,
            platform="trendyol",
            low=90000,
        )
        for index in range(1, 8)
    )
    response = overview_response(
        OverviewSnapshot(rows, None), CHECKED_AT + timedelta(hours=18)
    )
    assert ids(response.top_drops) == [7, 6, 5, 4, 3]
    assert ids(response.near_low) == [7, 6, 5, 4, 3]
    assert response.counts.stale == 7
    assert response.last_run is None


def test_empty_catalog_overview_is_valid_and_empty():
    response = overview_response(OverviewSnapshot((), None), NOW)
    assert response.counts.total == 0
    assert (response.brands, response.platform_leaders) == ((), ())
    assert (response.top_drops, response.near_low) == ((), ())


def test_overview_counts_must_add_up():
    with pytest.raises(ValidationError):
        OverviewCounts(
            total=3, offer=1, sold_out=1, unverified=0, no_history=0, stale=0
        )
    with pytest.raises(ValidationError):
        OverviewCounts(
            total=2, offer=1, sold_out=1, unverified=0, no_history=0, stale=2
        )


@pytest.mark.parametrize(
    "text, expected",
    [
        ("a,b", ("a", "b")),
        ("apple_iphone_15_128gb,b2,c_3,d", ("apple_iphone_15_128gb", "b2", "c_3", "d")),
    ],
)
def test_compare_keys_keep_requested_order(text, expected):
    assert parse_compare_keys(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "a",
        "a,b,c,d,e",
        "a,a",
        "a,",
        ",a",
        "a,,b",
        "a, b",
        "a,B",
        "a,1b",
        "a,b-c",
        "a,b\n",
        "a," + "b" * 129,
    ],
)
def test_invalid_compare_keys_are_rejected(text):
    assert parse_compare_keys(text) is None
