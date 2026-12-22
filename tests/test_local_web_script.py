"""Canlı yerel web başlatıcı PowerShell betiğinin sözleşme testleri."""

from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/yerel_web.ps1"


def _shell():
    shell = shutil.which("pwsh") or shutil.which("powershell.exe")
    assert shell, "Yerel web betiği testleri için PowerShell gerekli."
    return shell


def test_local_web_script_has_utf8_bom_and_contract():
    raw = SCRIPT.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    for expected in (
        "postgresql://fiyat_takip_api@localhost:5432/fiyat_takip",
        "app.api.main:create_app",
        "app.web_gateway:create_gateway",
        "127.0.0.1",
        "8000",
        "8504",
        "http://127.0.0.1:8000/livez",
        "http://127.0.0.1:8504/_web/health",
        "$NoOpen",
        "$KisayolOlustur",
        "Stop-Process",
        # Worker'ı öldürmek süren turu açık bırakır; önce borusu kapatılır.
        "-m app.worker --supervised",
        "$info.RedirectStandardInput = $true",
        "$workerProc.StandardInput.Close()",
    ):
        assert expected in text
    lower = text.lower()
    assert "password=" not in lower
    assert "pgpass" not in lower
    assert "0.0.0.0" not in text


def test_local_web_script_parses_cleanly_in_powershell():
    command = (
        "$errors = $null; "
        "[void][System.Management.Automation.Language.Parser]::ParseFile("
        f"'{SCRIPT}', [ref]$null, [ref]$errors); "
        "if ($errors -and $errors.Count -gt 0) { "
        "$errors | ForEach-Object { Write-Error $_.Message }; exit 1 }"
    )
    result = subprocess.run(
        [_shell(), "-NoProfile", "-Command", command],
        capture_output=True,
        encoding="utf-8-sig",
        timeout=15,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_local_web_script_fails_cleanly_when_web_dist_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("WEB_DIST_DIR", str(tmp_path))
    result = subprocess.run(
        [
            _shell(),
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(SCRIPT),
            "-NoOpen",
        ],
        capture_output=True,
        encoding="utf-8-sig",
        timeout=15,
    )
    assert result.returncode == 1
    assert "web/dist/index.html" in result.stdout
    assert "npm.cmd run build" in result.stdout
