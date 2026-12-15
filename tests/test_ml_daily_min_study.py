"""'Günün en düşük fiyatı' ölçüm aracı: yapay veri görüntüsüyle (ağsız, DB'siz)."""

import json
from datetime import date, datetime, time, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pytest

from app.ml.dataset import build_snapshot, write_snapshot
from app.ml.features import feature_rows
from app.ml.series import build_series
from tools import ml_daily_min_study as study

FIRST = date(2026, 10, 1)
FAMILY = "Apple iPhone 15"
PRODUCT = dict(
    product_id=1,
    product_key="apple_iphone_15_128gb",
    brand="Apple",
    model="iPhone 15",
    storage_gb=128,
    active=True,
)
LISTINGS = ("hepsiburada_a", "trendyol_b")


def offers(first, second=None):
    return {
        "hepsiburada_a": ("offer", first),
        "trendyol_b": ("offer", second if second is not None else first + 50),
    }


def full(price):
    return offers(price), offers(price)


def day_of(index):
    return FIRST + timedelta(days=index)


def snapshot_for(days, market=None):
    """Her gün (10:00 sayfaları, 22:00 sayfaları); None o turun hiç olmadığıdır."""
    runs, checks = [], []
    for index, slots in enumerate(days):
        for hour, pages in zip((10, 22), slots):
            if pages is None:
                continue
            run_id = len(runs) + 1
            # İstanbul UTC+3: 10:00 ve 22:00 turları 07:00 ve 19:00 UTC'de başlar.
            start = datetime.combine(day_of(index), time(hour - 3), timezone.utc)
            runs.append(
                dict(
                    run_id=run_id,
                    trigger="scheduled",
                    status="completed",
                    started_at=start,
                    finished_at=start + timedelta(minutes=30),
                    planned_count=len(pages),
                )
            )
            for minute, listing in enumerate(sorted(pages), start=1):
                outcome, price = pages[listing]
                checks.append(
                    dict(
                        run_id=run_id,
                        listing_id=listing,
                        product_id=1,
                        checked_at=start + timedelta(minutes=minute),
                        outcome=outcome,
                        current_price=price,
                    )
                )
    captured = datetime.combine(day_of(len(days)), time(6), timezone.utc)
    tables = dict(
        products=[PRODUCT],
        platforms=[
            dict(key="hepsiburada", active=True),
            dict(key="trendyol", active=True),
        ],
        listings=[
            dict(
                listing_id=listing,
                product_id=1,
                platform=listing.split("_")[0],
                active=True,
            )
            for listing in LISTINGS
        ],
        collection_runs=runs,
        listing_checks=checks,
        market_history=[
            dict(
                product_id=1,
                source="cimri",
                source_product_id="123456",
                day=day_of(index),
                price_kurus=price,
                captured_at=captured,
            )
            for index, price in sorted((market or {}).items())
        ],
    )
    return build_snapshot(tables, captured, 5)


def own_series(snapshot):
    _, series_list = build_series(snapshot)
    return next(series for series in series_list if series.source == "own")


def row_on(rows, day):
    return next(row for row in rows if row["anchor_day"] == day)


def showable_scenario():
    """41 gün; son günden önceki 14 günde 5 akşam eksik, 4'ünün sabahı sağlam."""
    days = [full(10_000 + 10 * index) for index in range(41)]
    for back in (1, 3, 5, 7):
        days[40 - back] = (offers(9_000 + back), None)
    days[40 - 9] = (None, None)
    market = {index: 20_000 for index in range(41) if index not in (12, 20, 25)}
    return snapshot_for(days, market)


def test_missing_evening_is_filled_by_a_sound_morning_and_counted():
    snapshot = snapshot_for([full(1_000), (offers(900), None), full(1_000)])
    series = own_series(snapshot)
    assert series.days[day_of(1)]["anchor_reasons"] == ["missing_evening"]

    closed_day, own, rows, _ = study.study_rows(snapshot)
    row = row_on(rows, day_of(2))
    assert study.current_history(series, day_of(2))[day_of(1)] is None
    assert study.alternative_history(series, day_of(2))[day_of(1)] == 900
    assert row["current"]["features"].log_return_1d is None
    assert row["alternative"]["features"].log_return_1d == pytest.approx(
        np.log(1_000 / 900)
    )

    result = study.missing_days(own, None, closed_day)
    assert result == dict(
        current_missing=1,
        filled_by_alternative=1,
        still_missing=0,
        reasons={"missing_evening": dict(missing=1, filled=1)},
    )


def test_evening_page_error_uses_the_complete_morning_without_forward_fill():
    error = ("error", None)
    snapshot = snapshot_for(
        [
            full(1_000),
            # Akşam bir sayfa 404: bugün gün boş; sabah tüm sayfalar cevap verdi.
            (offers(900, 950), {"hepsiburada_a": ("offer", 800), "trendyol_b": error}),
            # İki turda da hata: gün boş kalır.
            (
                {"hepsiburada_a": error, "trendyol_b": ("offer", 700)},
                {"hepsiburada_a": ("offer", 800), "trendyol_b": error},
            ),
            # Sabah hepsi tükendi, akşam hata: fiyat yok, önceki gün taşınmaz.
            (
                {name: ("sold_out", None) for name in LISTINGS},
                {"hepsiburada_a": ("sold_out", None), "trendyol_b": error},
            ),
            full(1_000),
        ]
    )
    series = own_series(snapshot)
    for index in (1, 2, 3):
        entry = series.days[day_of(index)]
        assert entry["anchor_reasons"] == ["incomplete_evening_answers"]
        # Mevcut ortak kural hatalı turu tüm güne yayar; bu araç yaymaz.
        assert entry["minimum_price"] is None
    assert study.daily_minimum(series, day_of(1)) == 900
    assert study.daily_minimum(series, day_of(2)) is None
    assert study.daily_minimum(series, day_of(3)) is None

    history = study.alternative_history(series, day_of(4))
    assert [history[day_of(index)] for index in range(4)] == [1_000, 900, None, None]

    closed_day, own, _, _ = study.study_rows(snapshot)
    assert study.missing_days(own, None, closed_day) == dict(
        current_missing=3,
        filled_by_alternative=1,
        still_missing=2,
        reasons={"incomplete_evening_answers": dict(missing=3, filled=1)},
    )


def test_anchor_price_stays_at_22_and_nothing_after_the_anchor_is_read():
    days = [full(1_000 + index) for index in range(6)]
    days[3] = (offers(700), offers(1_200))
    # Başlangıçtan sonraki ucuz günler sızarsa oranlar değişirdi.
    days[4] = full(100)
    days[5] = full(100)
    anchor = day_of(3)
    whole = snapshot_for(days)
    cut = snapshot_for(days[:4])

    series = own_series(whole)
    for rule in (study.current_history, study.alternative_history):
        history = rule(series, anchor)
        assert history[anchor] == 1_200
        assert max(history) == anchor
    assert study.alternative_history(series, anchor)[day_of(2)] == 1_002

    morning_end = series.days[anchor]["anchor_at"] - timedelta(hours=12)
    assert study.daily_minimum(series, anchor, morning_end) == 700
    assert (
        study.daily_minimum(series, anchor, morning_end - timedelta(minutes=1)) is None
    )

    _, _, rows_whole, _ = study.study_rows(whole)
    _, _, rows_cut, _ = study.study_rows(cut)
    for rule in study.RULES:
        assert row_on(rows_whole, anchor)[rule] == row_on(rows_cut, anchor)[rule]
        assert row_on(rows_whole, anchor)[rule]["features"].ratio_min_7d == (
            pytest.approx(1_200 / min(1_000, 1_001, 1_002, 1_200))
        )

    # Bugünkü kural ortak girdi koduyla birebir aynıdır.
    product = whole.products[0]
    expected = {
        row.metadata.anchor_day: row.features for row in feature_rows(series, product)
    }
    assert {row["anchor_day"]: row["current"]["features"] for row in rows_whole} == (
        expected
    )


def test_missing_ratio_null_rates_and_showable_threshold():
    from app.ml.shadow import _recent_missing_days

    snapshot = showable_scenario()
    anchor = day_of(40)
    closed_day, own, rows, market_rows = study.study_rows(snapshot)
    assert closed_day == anchor
    row = row_on(rows, anchor)
    assert row["current"]["missing_days_14"] == 5
    assert row["current"]["missing_days_14"] == _recent_missing_days(own[0], anchor)
    assert row["alternative"]["missing_days_14"] == 1
    assert row["current"]["reasons"] == ["recent_missing_over_30_percent"]
    assert row["alternative"]["reasons"] == []

    selected = [row]
    ratio = study.missing_ratio(selected, market_rows, anchor, anchor)
    assert ratio["current"]["mean"] == pytest.approx(5 / 30)
    assert ratio["alternative"]["mean"] == pytest.approx(1 / 30)
    assert ratio["alternative"]["positive_share"] == 1
    assert ratio["cimri"] == dict(count=1, mean=pytest.approx(3 / 30))

    nulls = study.null_rates(selected)
    assert nulls["log_return_1d"]["current"] == dict(nulls=1, share=1)
    assert nulls["log_return_1d"]["alternative"] == dict(nulls=0, share=0)
    assert nulls["log_return_7d"]["current"]["nulls"] == 1
    assert nulls["log_return_7d"]["alternative"]["nulls"] == 0
    for name in ("log_return_14d", "log_return_30d", "volatility_30d"):
        assert nulls[name]["current"]["nulls"] == 0
        assert nulls[name]["alternative"]["nulls"] == 0

    effect = study.showable_effect(selected, family_check=False)
    assert effect["showable"] == dict(current=0, alternative=1)
    assert effect["newly_showable"] == 1
    assert effect["no_longer_showable"] == 0
    assert effect["reasons"] == dict(
        current={"recent_missing_over_30_percent": 1}, alternative={}
    )

    full_period = study.build_study(snapshot, "0" * 64, FIRST)["periods"]
    days = full_period["full_series"]["missing_days"]
    assert days["current_missing"] == 5
    assert days["filled_by_alternative"] == 4
    assert days["reasons"] == {"missing_evening": dict(missing=5, filled=4)}


def test_alternative_never_loses_showable_rows_and_distribution_math():
    assert study.percentile([1, 2, 3, 4], 0.9) == pytest.approx(3.7)
    assert study.distribution([]) == dict(
        count=0, mean=None, median=None, p90=None, max=None, positive_share=None
    )
    summary = study.difference_summary([0.02, -0.06, 0.0])
    assert summary["rows"] == 3
    assert summary["mean_signed"] == pytest.approx(-0.04 / 3)
    assert summary["max_absolute"] == pytest.approx(0.06)
    assert summary["at_least_0.01"] == 2
    assert summary["at_least_0.05"] == 1

    snapshot = showable_scenario()
    _, _, rows, _ = study.study_rows(snapshot)
    for row in rows:
        assert (
            row["alternative"]["missing_days_14"] <= row["current"]["missing_days_14"]
        )
    assert study.showable_effect(rows, False)["no_longer_showable"] == 0


@pytest.fixture
def snapshot_dir(tmp_path):
    path = tmp_path / "snapshot"
    write_snapshot(showable_scenario(), path)
    return path


def test_cli_writes_study_and_report_without_loading_a_model(
    snapshot_dir, tmp_path, monkeypatch, capsys
):
    def forbidden(path):
        raise AssertionError("Model yüklenmemeli")

    monkeypatch.setattr(study, "load_shadow_model", forbidden)
    out = tmp_path / "out"
    args = ["--snapshot", str(snapshot_dir / "snapshot.json"), "--output-dir", str(out)]
    assert study.main(args + ["--start-day", "2026-11-10"]) == 0
    assert sorted(path.name for path in out.iterdir()) == ["report.md", "study.json"]

    result = json.loads((out / "study.json").read_text(encoding="utf-8"))
    assert result["read_only"] is True
    assert result["official_shadow_record"] is False
    assert result["final_evaluation_included"] is False
    assert result["model"] is None
    primary = result["periods"]["primary"]
    assert primary["start_day"] == "2026-11-10"
    assert primary["anchor_rows"] == 1
    assert primary["probability_differences"] is None
    assert primary["showable"]["family_check_applied"] is False
    assert result["periods"]["full_series"]["start_day"] == FIRST.isoformat()

    report = (out / "report.md").read_text(encoding="utf-8")
    assert "Aile kontrolü (eğitim diliminde olmayan aile) uygulanmadı" in report
    assert "Hesaplanmadı: `--shadow-config` verilmediği" in report
    assert "## Tam seri" in report

    # Var olan klasörün üstüne yazılmaz.
    before = (out / "report.md").read_bytes()
    assert study.main(args) == 1
    assert "Yeni bir çıktı klasörü" in capsys.readouterr().err
    assert (out / "report.md").read_bytes() == before

    # Klasör verilmezse rapor standart çıktıya basılır.
    assert study.main(["--snapshot", str(snapshot_dir)]) == 0
    assert "Günün en düşük fiyatı" in capsys.readouterr().out


def test_cli_rejects_bad_inputs(snapshot_dir, tmp_path, capsys):
    other = tmp_path / "other.json"
    other.write_text("{}", encoding="utf-8")
    assert study.main(["--snapshot", str(other)]) == 1
    assert (
        study.main(["--snapshot", str(snapshot_dir), "--start-day", "2026-12-01"]) == 1
    )
    err = capsys.readouterr().err
    assert "snapshot.json olmalı" in err
    assert "son kapanmış günden" in err


def write_config(path, records):
    path.write_text(
        json.dumps(
            dict(
                start_day="2026-10-27",
                model_manifest_sha256="a" * 64,
                evidence=dict(labels="l", features="f", split="s", model="m"),
                records_dir=str(records),
            )
        ),
        encoding="utf-8",
    )
    return path


class Constant:
    def __init__(self, value):
        self.value = value

    def predict_proba(self, x):
        rate = np.full(len(x), self.value)
        return np.column_stack([1 - rate, rate])


class ByMissingRatio:
    def predict_proba(self, x):
        from app.ml.models import COLUMNS

        ratio = x[:, COLUMNS.index("missing_ratio_30d")].astype(float)
        rate = 0.5 + 0.5 * ratio
        return np.column_stack([1 - rate, rate])


def test_cli_probability_differences_with_a_fake_model(
    snapshot_dir, tmp_path, monkeypatch, capsys
):
    import app.ml.shadow as shadow

    records = tmp_path / "records"
    config = write_config(tmp_path / "shadow.json", records)
    model = shadow.ShadowModel(
        loaded=SimpleNamespace(
            frozen=SimpleNamespace(
                choice="r2_platt", reference=Constant(0.2), platt=ByMissingRatio()
            ),
            manifest_sha256="a" * 64,
        ),
        training_families=frozenset({FAMILY}),
    )
    loaded = []
    monkeypatch.setattr(
        shadow, "load_model", lambda settings: loaded.append(settings) or model
    )

    # Resmî kayıt klasörüne yazılmaz; model de yüklenmeden reddedilir.
    official = records / "tahmin_deneme"
    args = ["--snapshot", str(snapshot_dir), "--shadow-config", str(config)]
    assert study.main(args + ["--output-dir", str(official)]) == 1
    assert "Resmî gölge kayıt klasörüne yazılmaz" in capsys.readouterr().err
    assert not official.exists()
    assert loaded == []

    out = tmp_path / "out"
    assert (
        study.main(args + ["--output-dir", str(out), "--start-day", "2026-11-10"]) == 0
    )
    assert len(loaded) == 1
    assert not records.exists()

    result = json.loads((out / "study.json").read_text(encoding="utf-8"))
    assert result["model"] == dict(choice="r2_platt", manifest_sha256="a" * 64)
    primary = result["periods"]["primary"]
    assert primary["showable"]["family_check_applied"] is True
    differences = primary["probability_differences"]
    choice = differences["all_predicted"]["r2_platt"]
    # Tek satır: 0.5·(1/30 − 5/30) = −2/30.
    assert choice["rows"] == 1
    assert choice["mean_signed"] == pytest.approx(-2 / 30)
    assert choice["max_absolute"] == pytest.approx(2 / 30)
    assert choice["at_least_0.01"] == 1
    assert choice["at_least_0.05"] == 1
    assert differences["all_predicted"]["r0"]["max_absolute"] == 0
    # Bugünkü kuralda gösterilemeyen satır ortak gruba girmez.
    assert differences["both_showable"]["r2_platt"]["rows"] == 0

    full_rows = result["periods"]["full_series"]
    predicted = full_rows["probability_differences"]["all_predicted"]["r2_platt"]
    assert predicted["rows"] == full_rows["anchor_rows"] - 29

    report = (out / "report.md").read_text(encoding="utf-8")
    assert "resmî gölge kaydına yazılmaz" in report
    assert "5 Ocak 2027" in report
    assert "Ailesi eğitim diliminde yok" in report
