"""Gölge ön izleme ucu: en son kayıt, olasılık gizliliği ve güvenli hata."""

import json
import subprocess
import sys
from datetime import timedelta

import pytest

from app.api import shadow_preview as preview
from app.api.schemas import ShadowPreviewResponse
from app.database import read
from app.ml import shadow_display as display
from app.ml.shadow_records import _summarize
from tests.support.ml import label_snapshot
from tests.support.shadow_display import (
    NOW,
    append_daily_record,
    display_case,
    seal_files,
    write_json,
)


@pytest.fixture
def case(tmp_path):
    return display_case(tmp_path)


def validated(case, now=NOW, product=None):
    return ShadowPreviewResponse.model_validate(
        preview.preview_for(product or case.product, case.config, now)
    )


def use_docker_layout(case):
    """Teslim paketindeki gibi görüntüleri SHA-256 adlı klasörlere taşır."""
    for folder in sorted((case.root / "goruntuler").glob("veri_*")):
        digest = json.loads((folder / "snapshot.json").read_bytes())["sha256"]
        folder.rename(folder.with_name(digest))


def rewrite_row(case, **updates):
    case.row.update(updates)
    write_json(case.folder / "predictions.jsonl", case.row)
    case.manifest["summary"] = dict(_summarize([case.row]), skipped_recorded=0)
    seal_files(case.folder, case.manifest)


@pytest.mark.parametrize("layout", ["local", "docker"])
def test_showable_record_returns_preview_without_display_approval(case, layout):
    # Ön izleme resmî gösterim onayına bağlı değildir.
    (case.root / display.APPROVAL_FILE).unlink()
    if layout == "docker":
        use_docker_layout(case)
    result = validated(case)
    assert result.state == "preview" and result.reasons == ()
    forecast = result.forecast
    assert forecast.probability == 0.37
    assert forecast.baseline_probability == 0.5
    assert forecast.baseline_diff == pytest.approx(-0.13)
    assert forecast.model_name == "r2_platt"
    assert forecast.reference_price_kurus == 10000
    assert forecast.listing_count == 1
    assert forecast.anchor_day.isoformat() == "2027-01-04"
    assert (forecast.anchor_at.hour, forecast.anchor_at.minute) == (19, 30)
    assert forecast.target_start.isoformat() == "2027-01-05"
    assert forecast.target_end.isoformat() == "2027-01-11"
    assert forecast.recorded_at == display.records.parse_utc(
        case.manifest["snapshot_captured_at"]
    )


@pytest.mark.parametrize("layout", ["local", "docker"])
def test_latest_recorded_anchor_day_is_selected(case, layout):
    snapshot = label_snapshot(count=370, prices=[10000] * 369 + [15000])
    append_daily_record(case, snapshot, probability=0.42)
    if layout == "docker":
        use_docker_layout(case)
    before = {
        path: path.read_bytes() for path in case.root.rglob("*") if path.is_file()
    }
    # Ön izleme güne bağlı değildir; günler sonra da en son kayıt görünür.
    result = validated(case, NOW + timedelta(days=10))
    assert result.state == "preview"
    assert result.forecast.anchor_day.isoformat() == "2027-01-05"
    assert result.forecast.probability == 0.42
    assert result.forecast.baseline_probability == 0.5
    assert result.forecast.baseline_diff == pytest.approx(-0.08)
    assert result.forecast.reference_price_kurus == 15000
    assert result.forecast.target_start.isoformat() == "2027-01-06"
    assert result.forecast.target_end.isoformat() == "2027-01-12"
    after = {path: path.read_bytes() for path in case.root.rglob("*") if path.is_file()}
    assert before == after


@pytest.mark.parametrize(
    "kind,reason",
    [
        ("short", "history_below_30"),
        ("missing", "recent_missing_over_30_percent"),
        ("unseen", "family_not_in_training"),
    ],
)
def test_unshowable_record_never_leaks_probability(tmp_path, kind, reason):
    options = (
        {kind: True}
        if kind != "missing"
        else {"prices": [10000] * 363 + [None] * 5 + [10000]}
    )
    case = display_case(tmp_path, **options)
    raw = preview.preview_for(case.product, case.config, NOW)
    result = ShadowPreviewResponse.model_validate(raw)
    assert result.state == "insufficient_data"
    assert reason in result.reasons
    assert result.reasons == tuple(sorted(case.row["reasons"]))
    assert result.forecast is None
    text = json.dumps(raw, default=str)
    assert "probability" not in text and "0.37" not in text


@pytest.mark.parametrize("mode", ["no_dir", "incomplete", "other_product"])
def test_missing_record_is_unavailable(case, tmp_path, mode):
    config, product = case.config, case.product
    if mode == "no_dir":
        config = config.model_copy(update=dict(records_dir=str(tmp_path / "none")))
    elif mode == "incomplete":
        (case.folder / "manifest.json").unlink()
    else:
        product = product.model_copy(update=dict(product_id=product.product_id + 1))
    result = ShadowPreviewResponse.model_validate(
        preview.preview_for(product, config, NOW)
    )
    assert result.state == "unavailable"
    assert result.reasons == ("shadow_record_missing",)
    assert result.forecast is None


def test_endpoint_returns_preview_and_unknown_product_404(case, stub, monkeypatch):
    _, client = stub
    monkeypatch.setattr(read, "read_product_identity", lambda *args: case.product)
    monkeypatch.setattr(preview, "load_config", lambda: case.config)
    monkeypatch.setattr(preview, "utc_now", lambda: NOW)
    response = client.get(f"/api/v1/products/{case.product.product_key}/shadow-preview")
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "preview"
    assert body["forecast"]["probability"] == 0.37
    assert body["forecast"]["baseline_probability"] == 0.5

    monkeypatch.setattr(read, "read_product_identity", lambda *args: None)
    monkeypatch.setattr(
        preview,
        "preview_for",
        lambda *args: pytest.fail("Bilinmeyen ürün için kayıt okundu"),
    )
    response = client.get("/api/v1/products/unknown/shadow-preview")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "product_not_found"


@pytest.mark.parametrize(
    "failure",
    [
        "manifest",
        "hash",
        "model",
        "source_hash",
        "source_corrupt",
        "anchor",
        "features",
        "reasons",
        "missing_days",
        "key",
    ],
)
def test_broken_evidence_returns_safe_503(case, stub, monkeypatch, failure):
    _, client = stub
    if failure == "manifest":
        (case.folder / "manifest.json").write_bytes(b"{private")
    elif failure == "hash":
        (case.folder / "predictions.jsonl").write_bytes(b"private")
    elif failure == "model":
        case.manifest["model_manifest_sha256"] = "b" * 64
        seal_files(case.folder, case.manifest)
    elif failure.startswith("source"):
        path = case.root / "goruntuler" / "veri_01" / "snapshot.json"
        content = json.loads(path.read_bytes())
        if failure == "source_hash":
            content["sha256"] = "c" * 64
        else:
            content["payload"]["products"][0]["model"] = "private"
        write_json(path, content)
    elif failure == "anchor":
        rewrite_row(case, anchor_at="2027-01-04T18:30:00Z")
    elif failure == "features":
        features = dict(case.row["features"])
        features["history_days"] += 1
        rewrite_row(case, features=features)
    elif failure == "reasons":
        rewrite_row(case, reasons=["recent_missing_over_30_percent"], showable=False)
    elif failure == "missing_days":
        rewrite_row(case, missing_days_14=case.row["missing_days_14"] + 1)
    else:
        rewrite_row(case, product_key="unknown")
    monkeypatch.setattr(read, "read_product_identity", lambda *args: case.product)
    monkeypatch.setattr(preview, "load_config", lambda: case.config)
    monkeypatch.setattr(preview, "utc_now", lambda: NOW)
    response = client.get(f"/api/v1/products/{case.product.product_key}/shadow-preview")
    assert response.status_code == 503
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json()["detail"]["code"] == "prediction_unavailable"
    assert "private" not in response.text
    assert client.get("/api/v1/products").status_code == 200


def test_preview_and_app_do_not_load_model_libraries(case):
    code = """
import pickle, socket, sys
from datetime import datetime
from pathlib import Path
def forbidden(*args, **kwargs):
    raise AssertionError("Model, pickle veya ağ kullanıldı")
pickle.load = pickle.loads = socket.create_connection = forbidden
from app.api.shadow_preview import preview_for
from app.ml.shadow_records import load_config
from app.ml.dataset import read_snapshot
from app.api.main import create_app
create_app()
config = load_config(sys.argv[1])
snapshot, _ = read_snapshot(Path(sys.argv[2]))
result = preview_for(snapshot.products[0], config, datetime.fromisoformat(sys.argv[3]))
assert result['state'] == 'preview'
heavy = {'numpy', 'sklearn', 'lightgbm'}
assert not any(name.split('.')[0] in heavy for name in sys.modules)
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(case.path),
            str(case.root / "goruntuler" / "veri_01"),
            NOW.isoformat(),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "payload",
    [
        dict(state="preview", reasons=[], forecast=None),
        dict(state="unavailable", reasons=[], forecast=None),
        dict(state="unavailable", reasons=["history_below_30"], forecast=None),
        dict(
            state="insufficient_data",
            reasons=["family_not_in_training", "history_below_30"],
            forecast=None,
        ),
        dict(state="insufficient_data", reasons=["display_closed"], forecast=None),
    ],
)
def test_schema_rejects_incoherent_payload(payload):
    with pytest.raises(ValueError):
        ShadowPreviewResponse.model_validate(
            dict(payload, generated_at=NOW.isoformat())
        )


def test_schema_rejects_wrong_baseline_diff(case):
    raw = preview.preview_for(case.product, case.config, NOW)
    raw["forecast"]["baseline_diff"] = 0.1
    with pytest.raises(ValueError):
        ShadowPreviewResponse.model_validate(raw)


# --- Toplu ön izleme (satıcı özeti) -----------------------------------------


def test_batch_preview_matches_single_preview_and_reads_source_once(case, monkeypatch):
    other = case.product.model_copy(
        update=dict(product_id=case.product.product_id + 1, product_key="diger")
    )
    reads = []
    original = preview.source_snapshot

    def counted(*args):
        reads.append(args[1])
        return original(*args)

    monkeypatch.setattr(preview, "source_snapshot", counted)
    result = preview.preview_for_products(
        (case.product, case.product, other), case.config, NOW
    )
    assert set(result) == {case.product.product_id, other.product_id}
    assert result[case.product.product_id] == preview.preview_for(
        case.product, case.config, NOW
    )
    missing = ShadowPreviewResponse.model_validate(result[other.product_id])
    assert missing.state == "unavailable"
    assert missing.reasons == ("shadow_record_missing",)
    # Aynı görüntü toplu okumada bir kez, tekli okumada bir kez okunur.
    assert len(reads) == 2


@pytest.mark.parametrize("mode", ["no_dir", "incomplete"])
def test_batch_preview_without_records_is_unavailable_for_all(case, tmp_path, mode):
    config = case.config
    if mode == "no_dir":
        config = config.model_copy(update=dict(records_dir=str(tmp_path / "none")))
    else:
        (case.folder / "manifest.json").unlink()
    result = preview.preview_for_products((case.product,), config, NOW)
    assert ShadowPreviewResponse.model_validate(
        result[case.product.product_id]
    ).reasons == ("shadow_record_missing",)
    assert preview.preview_for_products((), config, NOW) == {}


def test_batch_preview_raises_on_broken_record(case):
    (case.folder / "manifest.json").write_bytes(b"{private")
    with pytest.raises(display.READ_ERRORS):
        preview.preview_for_products((case.product,), case.config, NOW)
