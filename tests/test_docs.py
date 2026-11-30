"""Belge bütçesi, aktif yerel bağlantılar, .ps1 BOM ve CI güvenliği testleri."""

import json
from pathlib import Path
import re

from tools import doc_check

ROOT = Path(__file__).resolve().parents[1]


def _write_utf8(path: Path, text: str, *, bom: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    prefix = doc_check.UTF8_BOM if bom else b""
    path.write_bytes(prefix + text.encode("utf-8"))


def test_repository_docs_and_powershell_bom_pass():
    report = doc_check.check_repository(ROOT)
    assert report.ok, [
        f"{issue.kind}: {issue.path}:{issue.line} {issue.message}"
        for issue in report.issues
    ]
    assert report.checked_docs >= 6
    assert report.checked_links >= 50
    assert report.checked_ps1 >= 8
    assert report.sizes["README.md"] <= 15_000
    assert report.sizes["docs/teknik.md"] <= 200_000


def test_github_slug_turkish_and_duplicates():
    text = (
        "# Başlık\n"
        "## İlk kez kurulum\n"
        "### Veri görüntüsü (`python -m app.ml snapshot`)\n"
        "## Tekrar\n"
        "## Tekrar\n"
    )
    anchors = doc_check.collect_anchors(text)
    assert "i\u0307lk-kez-kurulum" in anchors
    assert "veri-görüntüsü-python--m-appml-snapshot" in anchors
    assert "tekrar" in anchors
    assert "tekrar-1" in anchors


def test_extract_local_links_ignores_code_and_external():
    text = (
        "Dış [site](https://example.com) ve satır içi `[sahte](yok.md)` atlanır.\n"
        "```markdown\n"
        "[kod-ici](olmayan.md#baslik)\n"
        "```\n"
        "Gerçek [rehber](docs/teknik.md#kurulum).\n"
    )
    assert doc_check.extract_local_links(text) == [(5, "docs/teknik.md#kurulum")]


def test_detects_size_budget_broken_link_anchor_and_missing_bom(tmp_path):
    _write_utf8(
        tmp_path / "README.md",
        "# Özet\n\n"
        + "[Eksik dosya](docs/yok.md)\n"
        + "[Eksik başlık](docs/rehber.md#olmayan)\n"
        + "[Geçerli](docs/rehber.md#i%CC%87lk-ad%C4%B1m)\n"
        + ("a" * 200),
    )
    _write_utf8(tmp_path / "docs/rehber.md", "# Rehber\n\n## İlk adım\n")
    # Dondurulmuş arşiv kırık linkleri raporlanmaz.
    _write_utf8(tmp_path / "docs/arsiv/eski.md", "[Eski](olmayan.md)\n")
    _write_utf8(tmp_path / "scripts/tamam.ps1", "Write-Host 'Merhaba'\n", bom=True)
    _write_utf8(tmp_path / "scripts/eksik.ps1", "Write-Host 'Merhaba'\n", bom=False)

    report = doc_check.check_repository(tmp_path, budgets={"README.md": 100})
    kinds = {issue.kind for issue in report.issues}
    assert kinds == {"size_budget", "broken_link", "broken_anchor", "missing_bom"}
    paths = {issue.path for issue in report.issues}
    assert "docs/arsiv/eski.md" not in paths
    assert "scripts/eksik.ps1" in paths
    assert "scripts/tamam.ps1" not in paths


def test_cli_json_output_and_exit_codes(tmp_path, capsys):
    _write_utf8(tmp_path / "README.md", "# Ana\n\n[Alt](#alt)\n\n## Alt\n")
    _write_utf8(tmp_path / "scripts/ornek.ps1", "Write-Host 'OK'\n", bom=True)

    assert doc_check.main(["--root", str(tmp_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["checked_docs"] == 1
    assert payload["checked_links"] == 1
    assert payload["checked_ps1"] == 1

    _write_utf8(tmp_path / "README.md", "# Ana\n\n[Kırık](yok.md)\n")
    assert doc_check.main(["--root", str(tmp_path)]) == 1
    assert "broken_link" in capsys.readouterr().out


def test_ci_workflows_pin_actions_and_restrict_permissions():
    workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
    assert len(workflows) >= 2
    uses_re = re.compile(r"^\s*-?\s*uses:\s*([^\s#]+)")
    sha_re = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")
    for wf in workflows:
        text = wf.read_text(encoding="utf-8")
        assert "permissions:\n  contents: read" in text, wf.name
        uses = [
            match.group(1)
            for line in text.splitlines()
            if (match := uses_re.match(line))
        ]
        assert uses, wf.name
        for ref in uses:
            assert sha_re.match(ref), f"{wf.name}: sabitlenmemiş action: {ref}"

    ci_text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "python tools/doc_check.py" in ci_text
    assert "concurrency:" in ci_text
    assert "artifacts/docker-ci/failure.log" in ci_text
