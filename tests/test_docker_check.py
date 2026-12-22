"""Docker kabul aracının canlı adres ve mevcut çıktı alanını kullanmaması."""

import base64
import json
from types import SimpleNamespace

import pytest

from tools import docker_check


@pytest.fixture
def check(tmp_path, monkeypatch):
    (tmp_path / "compose.yaml").write_text("services: {}\n", encoding="utf-8")
    monkeypatch.setattr(docker_check, "ROOT", tmp_path)
    output = docker_check.new_output(tmp_path / "artifacts/check")
    return docker_check.DockerCheck(output, "default")


def test_output_rejects_existing_and_external_directories(tmp_path, monkeypatch):
    monkeypatch.setattr(docker_check, "ROOT", tmp_path)
    existing = tmp_path / "artifacts/existing"
    existing.mkdir(parents=True)
    marker = existing / "keep"
    marker.write_text("existing")
    for target in (existing, tmp_path / "outside"):
        with pytest.raises(ValueError):
            docker_check.new_output(target)
    assert marker.read_text() == "existing"
    assert not (tmp_path / "outside").exists()


def test_docker_does_not_receive_live_environment(check, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "private-live-url")
    monkeypatch.setenv("API_DATABASE_URL", "private-reader-url")
    monkeypatch.setenv("SELLER_DATABASE_URL", "private-seller-url")
    monkeypatch.setenv("PGPASSWORD", "private-password")
    monkeypatch.setenv("DOCKER_HOST", "tcp://foreign:2375")
    fresh = docker_check.DockerCheck(check.output / "other", "default")

    def run(command, **kwargs):
        assert command[:3] == ["docker", "--context", "default"]
        assert not any(
            key in kwargs["env"]
            for key in (
                "DATABASE_URL",
                "API_DATABASE_URL",
                "SELLER_DATABASE_URL",
                "PGPASSWORD",
                "DOCKER_HOST",
            )
        )
        return SimpleNamespace(returncode=0, stdout=b"ok", stderr=b"")

    monkeypatch.setattr(docker_check.subprocess, "run", run)
    assert fresh.docker("info") == "ok"


def test_foreign_engine_is_rejected_before_build(check, monkeypatch):
    calls = []

    def docker(*args, **kwargs):
        calls.append(args)
        return "tcp://foreign:2375"

    monkeypatch.setattr(check, "docker", docker)
    with pytest.raises(ValueError):
        check.source()
    assert len(calls) == 1


def test_failure_diagnostic_masks_generated_secrets(check, monkeypatch):
    check.private_values = ["fake-sensitive"]
    monkeypatch.setattr(
        docker_check.subprocess,
        "run",
        lambda *a, **kw: SimpleNamespace(
            returncode=1, stdout=b"fake-sensitive", stderr=b"error"
        ),
    )
    with pytest.raises(RuntimeError):
        check.docker("info")
    diagnostic = (check.output / "failure.log").read_text()
    assert "fake-sensitive" not in diagnostic
    assert "[gizli]" in diagnostic


def test_cleanup_failure_keeps_masked_logs_and_original_failure(check, monkeypatch):
    check.private_values = ["fake-sensitive"]
    check.projects = [dict(name="p1"), dict(name="p2")]
    (check.output / "failure.log").write_text("asıl hata", encoding="utf-8")
    calls = []

    def compose(project, *arguments, expected=0, record_failure=True):
        calls.append((project["name"], arguments[0], record_failure))
        if arguments[0] == "logs":
            return "log fake-sensitive"
        raise RuntimeError("down")

    monkeypatch.setattr(check, "compose", compose)
    assert check.cleanup(failed=True) is False
    # Ağ birikmemesi için stop değil down; kapanış asıl hatayı ezmez.
    assert calls == [
        ("p2", "logs", False),
        ("p2", "down", False),
        ("p1", "logs", False),
        ("p1", "down", False),
    ]
    logs = (check.output / "compose_logs.txt").read_text(encoding="utf-8")
    assert "===== p2 =====" in logs and "[gizli]" in logs
    assert "fake-sensitive" not in logs
    assert (check.output / "failure.log").read_text(encoding="utf-8") == "asıl hata"


def test_cleanup_success_runs_down_without_volume_removal(check, monkeypatch):
    check.projects = [dict(name="p1")]
    calls = []

    def compose(project, *arguments, expected=0, record_failure=True):
        calls.append((arguments, record_failure))
        return ""

    monkeypatch.setattr(check, "compose", compose)
    assert check.cleanup(failed=False) is True
    assert calls == [(("down", "--timeout", "30"), True)]
    assert not (check.output / "compose_logs.txt").exists()


def test_docker_failure_without_record_keeps_failure_log(check, monkeypatch):
    (check.output / "failure.log").write_text("asıl hata", encoding="utf-8")
    monkeypatch.setattr(
        docker_check.subprocess,
        "run",
        lambda *a, **kw: SimpleNamespace(returncode=1, stdout=b"x", stderr=b"y"),
    )
    with pytest.raises(RuntimeError):
        check.docker("compose", "down", record_failure=False)
    assert (check.output / "failure.log").read_text(encoding="utf-8") == "asıl hata"


def test_probe_uses_process_tmp_with_namespace_test_package(check, monkeypatch):
    support = docker_check.ROOT / "tests/support"
    support.mkdir(parents=True)
    (support / "docker_probe.py").write_bytes(b"print('probe')")
    calls = []
    monkeypatch.setattr(check, "compose", lambda *a, **kw: "fake-container")

    def docker(*args, **kwargs):
        assert args[:3] == ("exec", "-i", "fake-container")
        payload = json.loads(kwargs["input_data"])
        assert payload["tests/__init__.py"] == ""
        assert base64.b64decode(payload["tests/support/docker_probe.py"]) == (
            b"print('probe')"
        )
        calls.append(args)

    monkeypatch.setattr(check, "docker", docker)
    check.install_probes({})
    assert len(calls) == 2


def test_compose_and_dockerfile_hardening_contract():
    root = docker_check.ROOT
    compose = (root / "compose.yaml").read_text(encoding="utf-8")
    dockerfile = (root / "Dockerfile").read_text(encoding="utf-8")
    assert "/tmp:mode=1777,size=64m,noexec,nosuid,nodev" in compose
    assert "http.client.HTTPConnection('127.0.0.1', 8000" in compose
    assert "ApiClient().get_health()" not in compose
    assert "mem_limit:" in compose
    assert "pids_limit: 256" in compose
    # db servisi de init ve no-new-privileges taşır.
    db_section = compose.split("  db:\n", 1)[1].split("  api:\n", 1)[0]
    assert "init: true" in db_section
    assert "no-new-privileges:true" in db_section
    assert "org.opencontainers.image.title=" in dockerfile
    assert "org.opencontainers.image.source=" in dockerfile


def test_delivery_ui_runs_web_gateway_not_streamlit():
    compose = (docker_check.ROOT / "compose.yaml").read_text(encoding="utf-8")
    ui_section = compose.split("  ui:\n", 1)[1].split("  transfer:\n", 1)[0]
    assert '"app.web_gateway:create_gateway", --factory' in ui_section
    assert "WEB_DIST_DIR: /app/web_dist" in ui_section
    assert "'/_web/health'" in ui_section
    assert "network_mode: service:api" in ui_section
    # Ağ geçidi ayar dosyası okumaz; Streamlit'in ayar birimi verilmez.
    assert "streamlit" not in ui_section and "/app/config" not in ui_section
    assert '"127.0.0.1:8503:8501"' in compose
    source = (docker_check.ROOT / "tools/docker_check.py").read_text(encoding="utf-8")
    assert "http://127.0.0.1:8503/_web/health" in source
    assert "_stcore" not in source


def test_web_is_built_in_separate_stage_without_node_in_final_image():
    root = docker_check.ROOT
    dockerfile = (root / "Dockerfile").read_text(encoding="utf-8")
    stages = [line for line in dockerfile.splitlines() if line.startswith("FROM ")]
    assert len(stages) == 3
    # Node ve Python taban imajları sürüm ve özetle sabittir.
    assert all("@sha256:" in line for line in stages)
    major = (
        json.loads((root / "web/package.json").read_text(encoding="utf-8"))["engines"][
            "node"
        ]
        .split()[0]
        .removeprefix(">=")
    )
    assert stages[0].startswith(f"FROM node:{major}.")
    assert stages[0].endswith(" AS web-builder")
    assert stages[1].endswith(" AS web-fingerprint")
    assert stages[2].startswith("FROM python:") and " AS " not in stages[2]
    final = dockerfile.split(stages[2], 1)[1]
    # Node'un son imajda olmadığı, kabul aracında çalışan imajda ayrıca denetlenir.
    assert "npm" not in final and "node:" not in final
    assert (
        "COPY --from=web-builder --chown=10001:10001 /src/web/dist /app/web_dist"
        in (final)
    )
    assert (
        "COPY --from=web-fingerprint /opt/web_source.sha256 "
        "/opt/delivery/web_source.sha256"
    ) in final
    assert "npm ci --ignore-scripts" in dockerfile


def test_docker_context_allows_exactly_web_build_inputs():
    from app.delivery.web_source import BUILD_DIRS, BUILD_FILES

    rules = (docker_check.ROOT / ".dockerignore").read_text(encoding="utf-8")
    lines = rules.splitlines()
    allowed = {
        line.removeprefix("!web/")
        for line in lines
        if line.startswith("!web/") and line != "!web/"
    }
    expected = set(BUILD_FILES)
    for name in BUILD_DIRS:
        expected |= {name + "/", name + "/**"}
    assert allowed == expected
    assert "web/**" in lines
    # Yereldeki derleme çıktısı ve paketler imaj bağlamına hiç girmez.
    assert lines.index("web/node_modules/") > lines.index("!web/src/**")
    assert lines.index("web/dist/") > lines.index("!web/src/**")


@pytest.mark.parametrize("image_value, passes", [("a" * 64, True), ("b" * 64, False)])
def test_image_web_fingerprint_must_match_source(
    check, monkeypatch, image_value, passes
):
    calls = []

    def docker(*args, **kwargs):
        calls.append(args)
        return image_value

    monkeypatch.setattr(check, "docker", docker)
    monkeypatch.setattr(check, "local_web_fingerprint", lambda: "a" * 64)
    if passes:
        check.image_contents()
        assert check.checks
    else:
        with pytest.raises(AssertionError):
            check.image_contents()
        assert check.checks == []
    [args] = calls
    assert args[:7] == (
        "run",
        "--rm",
        "--pull",
        "never",
        "--network",
        "none",
        "--read-only",
    )
    assert args[7] == check.image


def test_local_web_fingerprint_runs_standalone_script():
    from app.delivery.web_source import web_source_sha256

    check = object.__new__(docker_check.DockerCheck)
    assert check.local_web_fingerprint() == web_source_sha256(docker_check.ROOT / "web")


def test_project_accepts_custom_bundle_dir(check, tmp_path):
    custom = tmp_path / "custom_bundle"
    project = check.project("v2", "img:v2", bundle_dir=custom)
    assert project["environment"]["DELIVERY_BUNDLE_DIR"] == str(custom)


def test_seller_tables_match_delivery_contract():
    from app.delivery import database

    assert frozenset(docker_check.SELLER_TABLES) == database.SELLER_TABLES


def test_docker_check_cli_runs_without_app_package():
    import subprocess
    import sys

    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            str(docker_check.ROOT / "tools/docker_check.py"),
            "--help",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


def test_compose_dump_excludes_seller_table_data(check, monkeypatch):
    calls = []

    def fake_docker(*args, **kwargs):
        calls.append((args, kwargs))
        return b"PGDMP"

    monkeypatch.setattr(check, "docker", fake_docker)
    assert check.compose_dump({"name": "p1", "environment": {}}) == b"PGDMP"
    [args] = [call[0] for call in calls]
    for table in docker_check.SELLER_TABLES:
        assert f"--exclude-table-data=public.{table}" in args
