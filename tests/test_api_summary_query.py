"""Ürün özetinin arama, filtre, sıralama ve sayfalama kuralları (veritabanısız)."""

from datetime import timedelta

import pytest

from app.api.models import SummaryQuery, fold_text, products_summary_response
from tests.support.summary_rows import CHECKED_AT, summary_rows

NOW = CHECKED_AT + timedelta(hours=1)


def select(**options):
    response = products_summary_response(summary_rows(), NOW, SummaryQuery(**options))
    ids = [item.product.product_id for item in response.items]
    return ids, response.filtered_count, response.total_count


def test_default_query_keeps_catalog_order_and_every_item():
    assert select() == ([1, 2, 3, 4, 5], 5, 5)


def test_turkish_letters_case_and_accents_are_ignored_in_search():
    assert fold_text("İSTANBUL Işık şğüöç") == "istanbul isik sguoc"
    assert select(q="İPHONE")[0] == [1, 2]
    assert select(q="ıphone")[0] == [1, 2]
    assert select(q="IPHONE")[0] == [1, 2]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("iphone pro", [2]),
        ("apple 128", [1]),
        ("128gb", [1]),
        ("128 gb", [1]),
        ("1tb", [3]),
        ("1 TB", [3]),
        ("  redmi   note ", [5]),
        ("   ", [1, 2, 3, 4, 5]),
        ("nokia", []),
    ],
)
def test_every_search_word_must_appear(text, expected):
    assert select(q=text)[0] == expected


@pytest.mark.parametrize(
    "options, expected",
    [
        ({"brand": "APPLE"}, [1, 2]),
        ({"brand": "poco"}, [4]),
        ({"brand": "Appl"}, []),
        ({"storage_gb": 256}, [2, 5]),
        ({"state": "offer"}, [1, 2, 3]),
        ({"state": "sold_out"}, [4]),
        ({"state": "unverified"}, []),
        ({"state": "no_history"}, [5]),
        ({"platform": "trendyol"}, [1, 3]),
        ({"platform": "hepsiburada"}, [2]),
        ({"platform": "amazon"}, []),
        ({"min_price": 50000}, [1, 2]),
        ({"max_price": 50000}, [1, 3]),
        ({"min_price": 40000, "max_price": 40000}, [3]),
        ({"brand": "apple", "max_price": 60000}, [1]),
    ],
)
def test_filters_combine_and_price_filter_excludes_missing_prices(options, expected):
    ids, filtered, total = select(**options)
    assert ids == expected
    assert filtered == len(expected)
    assert total == 5


@pytest.mark.parametrize(
    "sort, expected",
    [
        ("price_asc", [3, 1, 2, 4, 5]),
        ("price_desc", [2, 1, 3, 4, 5]),
        # Yalnız karşılaştırılabilir değişimin yüzdesi vardır; 3 sona düşer.
        ("drop_pct", [1, 2, 3, 4, 5]),
        # 2 tam dipte (oran 1,0), 1 dipten %4 yukarıda; 3'ün 30g dibi yok.
        ("near_low_30d", [2, 1, 3, 4, 5]),
        ("name", [1, 2, 4, 3, 5]),
    ],
)
def test_sorting_puts_missing_values_last_and_breaks_ties_by_id(sort, expected):
    assert select(sort=sort)[0] == expected


def test_pagination_cuts_after_filter_and_sort_and_reports_counts():
    assert select(sort="price_asc", limit=2) == ([3, 1], 5, 5)
    assert select(sort="price_asc", limit=2, offset=2) == ([2, 4], 5, 5)
    assert select(sort="price_asc", limit=2, offset=4) == ([5], 5, 5)
    assert select(sort="price_asc", limit=2, offset=10) == ([], 5, 5)
    assert select(offset=3) == ([4, 5], 5, 5)
    assert select(brand="apple", limit=1) == ([1], 2, 5)


def test_items_keep_their_computed_fields_after_selection():
    response = products_summary_response(
        summary_rows(), NOW, SummaryQuery(sort="drop_pct", limit=1)
    )
    item = response.items[0]
    assert item.price_change_kurus == -5000
    assert item.price_change_pct == -9.09
    assert item.is_stale is False
    assert response.currency == "TRY"


def test_empty_catalog_has_zero_counts():
    response = products_summary_response((), NOW, SummaryQuery(q="iphone"))
    assert (response.items, response.filtered_count, response.total_count) == (
        (),
        0,
        0,
    )
