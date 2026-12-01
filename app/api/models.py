"""Veritabanı görüntüsünü ortak API cevabına dönüştürür."""

from datetime import datetime, timedelta

from app.api.schemas import (
    ProductResponse,
    ProductSummaryResponse,
    RunsResponse,
)
from app.database.read import ProductSnapshot, ProductSummaryRow, RunSummaryRow
from app.price_statistics import calculate_statistics

STALE_AFTER = timedelta(hours=18)


def product_response(
    snapshot: ProductSnapshot, generated_at: datetime
) -> ProductResponse:
    checked_at = snapshot.best_offer.checked_at if snapshot.best_offer else None
    age = generated_at - checked_at if checked_at is not None else None
    return ProductResponse.model_validate(
        {
            "product": snapshot.product,
            "state": snapshot.state,
            "current": snapshot.current,
            "checks": snapshot.checks,
            "best_offer": snapshot.best_offer,
            "last_successful_offer": snapshot.last_successful_offer,
            "history": snapshot.history,
            "cimri_history": snapshot.cimri_history,
            "statistics": calculate_statistics(snapshot),
            "generated_at": generated_at,
            "price_age_seconds": (
                max(0.0, age.total_seconds()) if age is not None else None
            ),
            "is_stale": age >= STALE_AFTER if age is not None else None,
        }
    )


def products_summary_response(
    rows: tuple[ProductSummaryRow, ...], generated_at: datetime
) -> ProductSummaryResponse:
    items = []
    for row in rows:
        change_kurus = None
        change_pct = None
        if (
            row.comparable_with_previous
            and row.best_price is not None
            and row.previous_best_price is not None
            and row.previous_best_price > 0
        ):
            change_kurus = row.best_price - row.previous_best_price
            change_pct = round((change_kurus / row.previous_best_price) * 100, 2)
        age = generated_at - row.checked_at if row.checked_at is not None else None
        items.append(
            {
                "product": row.product,
                "state": row.state,
                "run_id": row.run_id,
                "best_price": row.best_price,
                "previous_best_price": row.previous_best_price,
                "price_change_kurus": change_kurus,
                "price_change_pct": change_pct,
                "comparable_with_previous": row.comparable_with_previous,
                "platform": row.platform,
                "platform_name": row.platform_name,
                "seller_name": row.seller_name,
                "stock_status": row.stock_status,
                "checked_at": row.checked_at,
                "planned_pages": row.planned_pages,
                "answered_pages": row.answered_pages,
                "error_pages": row.error_pages,
                "partial": row.partial,
                "is_stale": age >= STALE_AFTER if age is not None else None,
                "low_30d_price": row.low_30d_price,
                "offer_url": row.offer_url,
                "url": row.url,
            }
        )
    return ProductSummaryResponse.model_validate(
        {"items": tuple(items), "generated_at": generated_at, "currency": "TRY"}
    )


def runs_response(
    rows: tuple[RunSummaryRow, ...], generated_at: datetime
) -> RunsResponse:
    runs = []
    for row in rows:
        duration = (
            max(0.0, (row.finished_at - row.started_at).total_seconds())
            if row.finished_at is not None
            else None
        )
        runs.append(
            {
                "run_id": row.run_id,
                "trigger": row.trigger,
                "status": row.status,
                "started_at": row.started_at,
                "finished_at": row.finished_at,
                "duration_seconds": duration,
                "planned_count": row.planned_count,
                "offer_count": row.offer_count,
                "sold_out_count": row.sold_out_count,
                "error_count": row.error_count,
                "unchecked_count": row.unchecked_count,
                "error_codes": tuple(
                    {"code": code, "count": count} for code, count in row.error_codes
                ),
            }
        )
    return RunsResponse.model_validate(
        {"runs": tuple(runs), "generated_at": generated_at}
    )
