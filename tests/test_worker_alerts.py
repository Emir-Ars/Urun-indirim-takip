"""Worker'ın portföy denetimi: uyarının açılması, sürmesi ve kapanması (_test DB)."""

from datetime import datetime, timedelta, timezone
import os

import psycopg
import pytest

from app.database import seller_store as store
from app.database.connection import connect
from app.settings import Settings
from app.worker import alerts, service
from app.worker.service import Worker
from tests.support.read_world import KEY, add_run, close_run

NOW = datetime(2026, 12, 22, 9, tzinfo=timezone.utc)
UNDERCUT = "competitor_below_target"


class Portfolio:
    """Saati elle ilerleyen worker ve tek kayıtlı portföy."""

    def __init__(self, seller_db, db):
        self.conn, self.db, self.now, self.lines = seller_db, db, NOW, []
        self.worker = Worker(
            seller_db, Settings(), clock=lambda: self.now, out=self.lines.append
        )

    def tour(self, a, b=("offer", 5_050_000), c=("offer", 5_100_000)):
        self.now += timedelta(hours=12)
        add_run(self.db, self.now - timedelta(hours=1), {"a": a, "b": b, "c": c})
        self.worker.check_portfolio()

    def alerts(self, status="open"):
        return store.list_alerts(self.conn, status)

    def types(self, status="open"):
        return {alert.alert_type for alert in self.alerts(status)}


def terms(**fields):
    return store.ListingTerms(
        **{
            "platform": None,
            "target_price_kurus": 5_000_000,
            "cost_inc_vat_kurus": None,
            "commission_rate_override": None,
            "commission_includes_vat": True,
            "shipping_inc_vat_kurus": 9834,
            "service_fee_inc_vat_kurus": 1200,
            "is_same_day_ship": False,
            "return_risk_rate": 0.0,
            "min_net_margin": 0.0,
            "strategy_mode": "balanced",
            "is_refurbished": False,
            **fields,
        }
    )


@pytest.fixture
def portfolio(world, seller_db):
    return Portfolio(seller_db, world)


@pytest.fixture
def listing(portfolio):
    return store.create_listing(portfolio.conn, KEY, terms())


def test_alert_opens_once_follows_the_price_and_closes(portfolio, listing):
    portfolio.tour(("offer", 5_000_000))
    assert portfolio.alerts() == ()
    portfolio.tour(("offer", 4_800_000))
    [opened] = portfolio.alerts()
    assert (opened.alert_type, opened.listing_id) == (UNDERCUT, listing.id)
    portfolio.tour(("offer", 4_700_000))
    [followed] = portfolio.alerts()
    assert (followed.id, followed.created_at) == (opened.id, opened.created_at)
    assert followed.payload["competitor_kurus"] == 4_700_000
    portfolio.tour(("offer", 5_000_000))
    assert portfolio.alerts() == ()
    assert [alert.id for alert in portfolio.alerts("resolved")] == [opened.id]
    assert [line.split("  ")[1] for line in portfolio.lines] == [
        f"Uyarı {text}: Apple iPhone 15 128 GB · {UNDERCUT}"
        for text in ("açıldı", "kapandı")
    ]


def test_dismissed_alert_returns_only_after_the_condition_ended(portfolio, listing):
    portfolio.tour(("offer", 4_800_000))
    [first] = portfolio.alerts()
    store.dismiss_alert(portfolio.conn, first.id)
    portfolio.tour(("offer", 4_700_000))
    assert (portfolio.alerts(), portfolio.types("dismissed")) == ((), {UNDERCUT})
    portfolio.tour(("offer", 5_000_000))
    assert portfolio.types("resolved") == {UNDERCUT}
    portfolio.tour(("offer", 4_800_000))
    [second] = portfolio.alerts()
    assert second.id != first.id


def test_unreadable_page_keeps_the_alert_as_it_was(portfolio, listing):
    portfolio.tour(("offer", 4_800_000))
    before = portfolio.alerts()
    portfolio.tour("error")
    assert portfolio.alerts() == before
    portfolio.tour("sold_out")
    assert portfolio.alerts() == ()


def test_listing_change_is_checked_without_a_new_tour(portfolio, listing):
    portfolio.tour(("offer", 4_800_000))
    changes = {"target_price_kurus": 4_800_000, "cost_inc_vat_kurus": 4_700_000}
    store.update_listing(portfolio.conn, listing.id, listing.version, changes)
    portfolio.worker.check_portfolio()
    assert portfolio.types() == {"price_war_below_floor", "target_below_floor"}


def test_nothing_is_read_while_nothing_changed(portfolio, listing, monkeypatch):
    portfolio.tour(("offer", 4_800_000))

    def unexpected(conn):
        raise AssertionError("değişiklik yokken fiyatlar okunmamalı")

    monkeypatch.setattr(alerts.read, "read_seller_overview", unexpected)
    portfolio.worker.check_portfolio()
    # Süren tur bitene kadar yeni veri sayılmaz.
    at = portfolio.now + timedelta(hours=1)
    run_id = add_run(portfolio.db, at, {"a": "planned"}, status="running")
    portfolio.worker.check_portfolio()
    monkeypatch.undo()
    close_run(portfolio.db, run_id, at, "interrupted")
    assert portfolio.worker.portfolio_seen != store.portfolio_state(portfolio.conn)


def test_old_prices_do_not_open_or_close_market_alerts(portfolio, listing):
    portfolio.tour(("offer", 4_800_000))
    portfolio.now += timedelta(hours=20)
    changes = {"target_price_kurus": 4_800_000}
    store.update_listing(portfolio.conn, listing.id, listing.version, changes)
    portfolio.worker.check_portfolio()
    assert portfolio.types() == {UNDERCUT}


def test_listing_changed_or_deleted_meanwhile_gets_no_alert(portfolio, listing):
    portfolio.tour(("offer", 5_000_000))
    wanted = [alerts.alerts.Alert(UNDERCUT, "warning", {})]
    changed = store.update_listing(
        portfolio.conn, listing.id, listing.version, {"target_price_kurus": 1}
    )
    assert store.sync_alerts(portfolio.conn, listing, wanted) == ([], [])
    store.delete_listing(portfolio.conn, listing.id, changed.version)
    assert store.sync_alerts(portfolio.conn, changed, wanted) == ([], [])
    assert portfolio.alerts() == ()


def test_failed_check_waits_and_does_not_stop_the_worker(
    portfolio, listing, monkeypatch, capsys
):
    calls = []

    def broken(conn):
        calls.append(1)
        raise ValueError("bozuk")

    monkeypatch.setattr(alerts.read, "read_seller_overview", broken)
    portfolio.tour(("offer", 4_800_000))
    portfolio.worker.check_portfolio()
    assert (len(calls), portfolio.alerts()) == (1, ())
    assert "bozuk" in capsys.readouterr().err
    monkeypatch.undo()
    portfolio.worker.alerts_retry_at = 0
    portfolio.worker.check_portfolio()
    assert portfolio.types() == {UNDERCUT}


def test_lost_connection_reaches_the_reconnect_loop(world, seller_db):
    with connect(os.environ["TEST_SELLER_DATABASE_URL"]) as conn:
        worker = Worker(conn, Settings(), out=lambda text: None)
        seller_db.execute("SELECT pg_terminate_backend(%s)", (conn.info.backend_pid,))
        with pytest.raises(psycopg.OperationalError):
            worker.check_portfolio()


def test_main_loop_checks_even_near_a_scheduled_run(portfolio, listing, monkeypatch):
    add_run(portfolio.db, NOW - timedelta(hours=1), {"a": ("offer", 4_800_000)})

    class Stop(Exception):
        pass

    def stop(seconds):
        raise Stop

    monkeypatch.setattr(Worker, "blocked_until", lambda self: portfolio.now)
    monkeypatch.setattr(service.time, "sleep", stop)
    with pytest.raises(Stop):
        portfolio.worker.run()
    assert portfolio.types() == {UNDERCUT}
