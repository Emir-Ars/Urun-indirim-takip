"""PowerShell teslim yöneticisinin seçim ve hata kurtarma sözleşmesi."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def controller_root(case, tmp_path):
    if case != "prepare_paths":
        yield tmp_path
        return
    package = tmp_path / "deep"
    package.mkdir()
    file = package / ("x" * (259 - len(str(package))))
    # Sınırı aşan gerçek dosyayı Windows'un genişletilmiş yoluyla yalnız test kurar.
    native = Path("\\\\?\\" + str(file)) if os.name == "nt" else file
    native.write_bytes(b"")
    try:
        yield tmp_path
    finally:
        native.unlink()


@pytest.mark.parametrize(
    "case",
    [
        "selection",
        "bad_selection",
        "same_package",
        "stopped_switch",
        "running_switch",
        "failed_switch",
        "failed_recovery",
        "failed_selection_write",
        "healthy_start",
        "recreate_pair",
        "check_failure",
        "port_conflict",
        "record_integrity",
        "environment",
        "logs",
        "half_prepared",
        "exclusive_action",
        "prepare_paths",
        "start_open",
        "status_metadata",
    ],
)
def test_delivery_controller(case, controller_root):
    shell = shutil.which("powershell.exe") or shutil.which("pwsh")
    assert shell, "Teslim komutu testleri için PowerShell gerekli."
    result = subprocess.run(
        [
            shell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "tests/support/delivery_cli.ps1"),
            "-Case",
            case,
            "-Root",
            str(controller_root),
        ],
        capture_output=True,
        encoding="utf-8-sig",
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "OK:" + case in result.stdout


def test_delivery_powershell_files_have_bom():
    for name in ("teslim", "teslim_ortak", "teslim_paket", "teslim_hazirla"):
        assert (ROOT / f"scripts/{name}.ps1").read_bytes().startswith(b"\xef\xbb\xbf")


@pytest.mark.parametrize(
    "args",
    [
        ["-Action", "Start", "-Bundle", "unused"],
        ["-Action", "Prepare"],
        ["-Action", "Stop", "-Lines", "5"],
        ["-Action", "Export", "-Image", "unused:image"],
        ["-Action", "Status", "-Open"],
    ],
)
def test_invalid_action_options_fail_before_docker(args):
    shell = shutil.which("pwsh") or shutil.which("powershell.exe")
    assert shell, "Teslim komutu testleri için PowerShell gerekli."
    result = subprocess.run(
        [
            shell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "scripts/teslim.ps1"),
            *args,
        ],
        capture_output=True,
        encoding="utf-8-sig",
        timeout=15,
    )
    assert result.returncode == 1
    assert "Bundle yalnız Prepare" in result.stdout
    assert "Docker" not in result.stdout + result.stderr
