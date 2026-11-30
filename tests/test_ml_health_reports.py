"""Model kartı ve zaman serisi için yapay, parmak izli raporlar."""

import hashlib
import json
from datetime import date
from xml.etree import ElementTree

from tests.support.ml import write_shadow_config
from tools import ml_model_card as card, ml_shadow_health as trend


def test_trend_reads_a_sealed_evaluation_and_rejects_a_changed_report(
    fast_bootstrap, evaluation_evidence, tmp_path
):
    import shutil

    from app.ml.__main__ import main as ml

    records = tmp_path / "records"
    shutil.copytree(evaluation_evidence["record"], records / "tahmin_test")
    config = write_shadow_config(
        tmp_path / "settings.json", evaluation_evidence, records
    )
    folder = records / "degerlendirme_test"
    assert (
        ml(
            [
                "shadow-evaluate",
                "--config",
                str(config),
                "--snapshot",
                str(evaluation_evidence["source"]),
                "--output-dir",
                str(folder),
            ]
        )
        == 0
    )
    args = ["--config", str(config), "--output-dir"]
    assert trend.main(args + [str(tmp_path / "out")]) == 0
    with (folder / "report.json").open("ab") as stream:
        stream.write(b" ")
    assert trend.main(args + [str(tmp_path / "bad")]) == 1
    assert not (tmp_path / "bad").exists()


def test_model_card_checks_both_hashes_and_never_needs_pickle(tmp_path):
    model = dict(
        choice="r2_platt",
        r2=dict(
            intercept=0.2,
            coefficients={"ratio_min_30d": -1.25, "missing_ratio_30d": 0.75, "a&b": 0},
        ),
        platt=dict(slope=-2, intercept=0.1),
    )
    data = json.dumps(dict(choice="r2_platt", model=model)).encode()
    (tmp_path / "model.json").write_bytes(data)
    manifest = json.dumps(
        dict(
            status="complete",
            choice="r2_platt",
            files={"model.json": hashlib.sha256(data).hexdigest()},
        )
    ).encode()
    (tmp_path / "manifest.json").write_bytes(manifest)
    evidence = dict.fromkeys(("labels", "features", "split", "model"), tmp_path)
    config = write_shadow_config(
        tmp_path / "config.json",
        evidence,
        tmp_path,
        sha=hashlib.sha256(manifest).hexdigest(),
    )
    args = ["--config", str(config), "--output-dir", str(tmp_path / "out")]
    assert card.main(args) == 0
    ElementTree.parse(tmp_path / "out/coefficients.svg")
    report = (tmp_path / "out/report.md").read_text(encoding="utf-8")
    assert "-1.25000" in report and "0.75000" in report
    (tmp_path / "model.json").write_bytes(data + b" ")
    assert card.main(args[:-1] + [str(tmp_path / "bad")]) == 1
    (tmp_path / "manifest.json").write_bytes(manifest + b" ")
    assert card.main(args[:-1] + [str(tmp_path / "bad")]) == 1
    assert not (tmp_path / "bad").exists()


def test_trend_orders_by_data_date_and_leaves_undefined_scores_blank(
    tmp_path, monkeypatch
):
    config = write_shadow_config(
        tmp_path / "config.json",
        dict.fromkeys(("labels", "features", "split", "model"), tmp_path),
        tmp_path,
        sha="b" * 64,
    )
    reports = {}
    for suffix, day, value in (("z", 1, 0.2), ("a", 8, None), ("c", 15, 0.4)):
        path = tmp_path / f"degerlendirme_{suffix}"
        path.mkdir()
        scores = dict(rows=7, average_precision=value, brier=0.3)
        group = {"r2_platt": scores}
        reports[path] = dict(
            input=dict(
                last_closed_day=f"2026-11-{day:02d}",
                choice="r2_platt",
                model_manifest_sha256="b" * 64,
            ),
            scores=dict(main=group),
            gate=dict(
                status="not_evaluable",
                readiness=[dict(name=k, value=None) for k in trend.GATES],
                performance=[],
            ),
            information_slices=dict(
                missing_at_most_10_percent=group, missing_over_10_percent=group
            ),
        )
    monkeypatch.setattr(trend, "read_outputs", lambda path: (reports[path], []))
    points = trend.timeline(trend.load_config(config))
    assert [p["day"] for p in points] == [date(2026, 11, d) for d in (1, 8, 15)]
    assert (
        trend.main(["--config", str(config), "--output-dir", str(tmp_path / "out")])
        == 0
    )
    chart = ElementTree.parse(tmp_path / "out/trend.svg")
    ns = {"s": "http://www.w3.org/2000/svg"}
    assert len(chart.findall(".//s:circle", ns)) == 5
    assert not chart.findall(".//s:path[@stroke='#086d77']", ns)
    text = (tmp_path / "out/report.md").read_text(encoding="utf-8")
    assert "≤ %10" in text and "—" in text and "Değerlendirilemedi" in text
    reports[path]["input"]["model_manifest_sha256"] = "a" * 64
    assert (
        trend.main(["--config", str(config), "--output-dir", str(tmp_path / "bad")])
        == 1
    )
