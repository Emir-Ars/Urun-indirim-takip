"""Web kaynak parmak izi: derleme girdileri, satır sonu ve imaj/kaynak eşliği."""

import ast
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from app.delivery import bundle, web_source
from app.delivery.web_source import BUILD_FILES, web_source_sha256

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def web(tmp_path):
    root = tmp_path / "web"
    (root / "src" / "pages").mkdir(parents=True)
    for name in BUILD_FILES:
        (root / name).write_bytes(b"{}\n" if name.endswith(".json") else b"x\n")
    (root / "src" / "main.tsx").write_bytes(b"render();\n")
    (root / "src" / "pages" / "Home.tsx").write_bytes(b"export {};\n")
    return root


def test_build_inputs_change_the_fingerprint(web):
    before = web_source_sha256(web)
    for path in (
        web / "src/pages/Home.tsx",
        web / "package-lock.json",
        web / "vite.config.ts",
    ):
        original = path.read_bytes()
        path.write_bytes(original + b"// degisti\n")
        assert web_source_sha256(web) != before
        path.write_bytes(original)
    assert web_source_sha256(web) == before


def test_new_or_renamed_source_changes_the_fingerprint(web):
    before = web_source_sha256(web)
    (web / "src/pages/Home.tsx").rename(web / "src/pages/Ana.tsx")
    assert web_source_sha256(web) != before
    (web / "public").mkdir()
    (web / "public/logo.svg").write_bytes(b"<svg/>")
    with_public = web_source_sha256(web)
    (web / "public/logo.svg").unlink()
    assert web_source_sha256(web) != with_public


def test_files_outside_build_inputs_do_not_change_the_fingerprint(web):
    before = web_source_sha256(web)
    for relative in (
        "node_modules/vite/index.js",
        "dist/assets/index-abc.js",
        "eslint.config.js",
        "openapi.json",
        "scripts/generate-api-types.mjs",
        ".prettierrc.json",
    ):
        path = web / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"degisiklik")
    assert web_source_sha256(web) == before


def test_line_endings_and_bom_do_not_change_the_fingerprint(web):
    before = web_source_sha256(web)
    path = web / "src/main.tsx"
    path.write_bytes(b"\xef\xbb\xbfrender();\r\n")
    assert web_source_sha256(web) == before


def test_missing_build_file_is_an_error(web):
    (web / "package-lock.json").unlink()
    with pytest.raises(FileNotFoundError, match="package-lock.json"):
        web_source_sha256(web)


def test_script_mode_matches_module_and_uses_only_standard_library(web):
    # Docker derlemesi dosyayı tek başına betik olarak çalıştırır; app paketi
    # ve üçüncü taraf kütüphane olmadan aynı değeri vermelidir.
    script = Path(web_source.__file__)
    isolated = web.parent / "isolated"
    isolated.mkdir()
    shutil.copyfile(script, isolated / "web_source.py")
    result = subprocess.run(
        [sys.executable, "-I", str(isolated / "web_source.py"), str(web)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == web_source_sha256(web)
    modules = set()
    for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.add(node.module or "")
    assert modules <= set(sys.stdlib_module_names)


def test_repository_web_sources_are_fingerprinted():
    assert len(web_source_sha256(ROOT / "web")) == 64


def test_code_fingerprint_includes_web_sources(monkeypatch, tmp_path):
    monkeypatch.setattr(bundle, "WEB_FINGERPRINT", tmp_path / "yok.sha256")
    assert bundle.web_fingerprint() == web_source_sha256(ROOT / "web")
    monkeypatch.setattr(bundle, "web_fingerprint", lambda: "a" * 64)
    first = bundle.code_sha256()
    monkeypatch.setattr(bundle, "web_fingerprint", lambda: "b" * 64)
    assert bundle.code_sha256() != first


def test_image_fingerprint_file_is_preferred_and_validated(monkeypatch, tmp_path):
    stored = tmp_path / "web_source.sha256"
    monkeypatch.setattr(bundle, "WEB_FINGERPRINT", stored)
    stored.write_text("c" * 64 + "\n", encoding="ascii")
    assert bundle.web_fingerprint() == "c" * 64
    stored.write_text("gecersiz", encoding="ascii")
    with pytest.raises(bundle.DeliveryError):
        bundle.web_fingerprint()


def test_missing_web_sources_without_image_value_is_delivery_error(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(bundle, "WEB_FINGERPRINT", tmp_path / "yok.sha256")
    monkeypatch.setattr(bundle, "ROOT", tmp_path)
    with pytest.raises(bundle.DeliveryError):
        bundle.web_fingerprint()
