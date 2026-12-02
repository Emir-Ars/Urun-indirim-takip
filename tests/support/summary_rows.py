"""Özet arama/filtre/sıralama testleri için yapay katalog satırları."""

from datetime import datetime, timezone

from app.contracts import Product
from app.database.read import ProductSummaryRow

CHECKED_AT = datetime(2026, 12, 1, 19, 5, tzinfo=timezone.utc)


def summary_row(
    product_id,
    brand,
    model,
    storage_gb,
    *,
    price=None,
    previous=None,
    comparable=False,
    platform=None,
    low=None,
    sold_out=False,
    history=True,
):
    planned = 2 if history else 0
    return ProductSummaryRow(
        product=Product(
            product_id=product_id,
            product_key=f"product_{product_id}",
            brand=brand,
            model=model,
            storage_gb=storage_gb,
        ),
        run_id=10 if history else None,
        best_price=price,
        previous_best_price=previous,
        comparable_with_previous=comparable,
        platform=platform,
        platform_name=platform.title() if platform else None,
        seller_name="Satıcı" if price else None,
        stock_status="Stokta Var" if price else None,
        checked_at=CHECKED_AT if price else None,
        planned_pages=planned,
        answered_pages=planned,
        sold_out_pages=planned if sold_out else 0,
        error_pages=0,
        low_30d_price=low,
        offer_url=None,
        url=f"https://www.{platform}.com/p-{product_id}" if platform else None,
    )


def summary_rows():
    """Beş ürün: her durum, iki platform, 1 TB kapasite ve eşit/eksik değerler."""
    return (
        summary_row(
            1,
            "Apple",
            "iPhone 15",
            128,
            price=50000,
            previous=55000,
            comparable=True,
            platform="trendyol",
            low=48000,
        ),
        summary_row(
            2,
            "Apple",
            "iPhone 15 Pro",
            256,
            price=70000,
            previous=69000,
            comparable=True,
            platform="hepsiburada",
            low=70000,
        ),
        summary_row(
            3,
            "Samsung",
            "Galaxy S24",
            1024,
            price=40000,
            previous=45000,
            comparable=False,
            platform="trendyol",
        ),
        summary_row(4, "POCO", "X6 Pro", 512, sold_out=True),
        summary_row(5, "Xiaomi", "Redmi Note 14 Pro", 256, history=False),
    )
