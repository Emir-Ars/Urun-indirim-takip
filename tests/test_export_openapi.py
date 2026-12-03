"""OpenAPI sözleşme aracı: deterministik yazım, --check ve repodaki kopya."""

import json
from pathlib import Path

from app.api import database
from tools import export_openapi

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "web" / "openapi.json"


def test_repository_contract_matches_current_api_schema():
    assert (
        CONTRACT.read_bytes() == export_openapi.render_schema()
    ), "web/openapi.json güncel değil; `python tools/export_openapi.py` çalıştırın"


def test_render_is_deterministic_utf8_lf_and_parsable():
    first = export_openapi.render_schema()
    assert first == export_openapi.render_schema()
    assert b"\r" not in first and first.endswith(b"}\n")
    text = first.decode("utf-8")
    assert "Sağlık ve Sistem" in text and "\\u" not in text
    schema = json.loads(text)
    assert schema["openapi"].startswith("3.")
    assert {"/api/v1/metrics", "/api/v1/compare"} <= set(schema["paths"])


def test_schema_is_rendered_without_database(monkeypatch):
    monkeypatch.delenv("API_DATABASE_URL", raising=False)

    def no_pool():
        raise AssertionError("Şema üretimi havuz açmamalı")

    monkeypatch.setattr(database, "create_pool", no_pool)
    assert export_openapi.render_schema()


def test_write_creates_folder_and_check_passes_without_touching_file(tmp_path, capsys):
    target = tmp_path / "web" / "openapi.json"
    assert export_openapi.main(["--output", str(target)]) == 0
    written = target.read_bytes()
    assert written == export_openapi.render_schema()
    before = target.stat().st_mtime_ns
    assert export_openapi.main(["--check", "--output", str(target)]) == 0
    assert target.read_bytes() == written
    assert target.stat().st_mtime_ns == before
    assert "güncel" in capsys.readouterr().out


def test_check_fails_for_missing_file_and_does_not_create_it(tmp_path, capsys):
    target = tmp_path / "web" / "openapi.json"
    assert export_openapi.main(["--check", "--output", str(target)]) == 1
    assert not target.exists() and not target.parent.exists()
    out = capsys.readouterr().out
    assert "bulunamadı" in out and export_openapi.WRITE_COMMAND in out


def test_check_fails_for_changed_or_crlf_file(tmp_path, capsys):
    target = tmp_path / "openapi.json"
    expected = export_openapi.render_schema()
    changed = [
        expected.replace(b"/api/v1/metrics", b"/api/v1/metrik"),
        expected.replace(b"\n", b"\r\n"),
        expected.rstrip(b"\n"),
    ]
    for content in changed:
        target.write_bytes(content)
        assert export_openapi.main(["--check", "--output", str(target)]) == 1
        assert target.read_bytes() == content
        assert export_openapi.WRITE_COMMAND in capsys.readouterr().out
