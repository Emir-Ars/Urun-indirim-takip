"""Portföy denetimi: yeni tur bitince veya portföy değişince uyarıları eşitler.

Pazaryerine istek atmaz ve tarama kilidi almaz; bu yüzden zamanlanmış saatlerin
yakınında da çalışır.
"""

from collections.abc import Callable
from datetime import datetime, timedelta

import psycopg

from app.api.models import SellerQuery, seller_advice
from app.database import read, seller_store
from app.seller import alerts
from app.seller.pricing import STALE_HOURS


def refresh(
    conn: psycopg.Connection,
    seen: tuple | None,
    now: datetime,
    say: Callable[[str], None],
) -> tuple:
    """Son denetimden beri değişiklik varsa uyarıları eşitler; yeni durumu döndürür."""
    # Durum veriden önce okunur: denetim sırasındaki değişiklik sonraki turda görülür.
    state = seller_store.portfolio_state(conn)
    if state == seen:
        return state
    listings = seller_store.list_listings(conn)
    if not listings:
        return state
    ongoing = seller_store.ongoing_alerts(conn)
    products = {
        data.snapshot.product.product_id: data
        for data in read.read_seller_overview(conn)
    }
    for listing in listings:
        data = products.get(listing.product.product_id)
        if data is None:
            continue  # Takipten çıkan telefonun fiyatı yenilenmez.
        result = _assess(listing, data, ongoing.get(listing.id, {}), now)
        opened, closed = seller_store.sync_alerts(
            conn, listing, result.alerts, held=result.held
        )
        product = listing.product
        name = f"{product.brand} {product.model} {product.storage_gb} GB"
        for text, types in (("açıldı", opened), ("kapandı", closed)):
            for alert_type in types:
                say(f"Uyarı {text}: {name} · {alert_type}")
    return state


def _assess(
    listing: seller_store.SellerListing,
    data: read.ProductStatisticsSnapshot,
    ongoing: dict[str, dict],
    now: datetime,
) -> alerts.Assessment:
    query = SellerQuery(
        platform=listing.platform,
        target_price_kurus=listing.target_price_kurus,
        cost_inc_vat_kurus=listing.cost_inc_vat_kurus,
        shipping_inc_vat_kurus=listing.shipping_inc_vat_kurus,
        service_fee_inc_vat_kurus=listing.service_fee_inc_vat_kurus,
        commission_rate=listing.commission_rate_override,
        commission_includes_vat=listing.commission_includes_vat,
        is_same_day_ship=listing.is_same_day_ship,
        return_risk_rate=listing.return_risk_rate,
        min_net_margin=listing.min_net_margin,
        is_refurbished=listing.is_refurbished,
    )
    # Gölge olasılığı verilmez: model kesin kabul almadan uyarı üretmez.
    advice, _ = seller_advice(data, None, now, query)
    current = data.snapshot.current
    fresh = current is not None and now - current.run_finished_at < timedelta(
        hours=STALE_HOURS
    )
    return alerts.assess(advice, ongoing, fresh=fresh)
