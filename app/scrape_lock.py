"""Siteye giden bütün girişlerin paylaştığı kilit.

İstekler arası 3 sn bekleme süreç içinde tutulur; iki süreç aynı anda çalışırsa
aynı siteye iki kat hızla gidilir. Fiyat turu, keşif ve canlı kontrol araçları
bu kilidi alır: biri sürerken diğeri başlamaz, beklemez. Süreç çökse bile
işletim sistemi kilidi bırakır.
"""

from contextlib import contextmanager, suppress
import json
import os
from pathlib import Path
import sys

from filelock import FileLock, Timeout

from app.contracts import utc_now
from app.settings import Settings


class ScrapeBusy(Exception):
    """Başka bir fiyat turu, keşif veya canlı kontrol sürüyor."""


def _owner_path(lock_path: Path) -> Path:
    return lock_path.with_name(f"{lock_path.name}.owner.json")


def _describe_owner(lock_path: Path) -> str:
    owner_file = _owner_path(lock_path)
    try:
        data = json.loads(owner_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    if not isinstance(data, dict):
        return ""
    parts = []
    if data.get("pid") is not None:
        parts.append(f"PID={data['pid']}")
    if data.get("started_at"):
        parts.append(f"başlangıç={data['started_at']}")
    if data.get("command"):
        parts.append(f"komut={data['command']}")
    return f"; tutan: {', '.join(parts)}" if parts else ""


def _write_owner(lock_path: Path) -> None:
    payload = {
        "pid": os.getpid(),
        "command": " ".join(sys.argv)[:200],
        "started_at": utc_now().isoformat().replace("+00:00", "Z"),
    }
    with suppress(OSError):
        _owner_path(lock_path).write_text(
            json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8"
        )


@contextmanager
def scrape_lock(path: Path | None = None):
    path = Path(path or Settings().lock_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = FileLock(str(path), timeout=0)
    try:
        lock.acquire()
    except Timeout as exc:
        owner_note = _describe_owner(path)
        raise ScrapeBusy(
            "Başka bir fiyat turu, keşif veya canlı kontrol sürüyor "
            f"(kilit: {path}{owner_note})"
        ) from exc
    _write_owner(path)
    try:
        yield
    finally:
        with suppress(OSError):
            _owner_path(path).unlink(missing_ok=True)
        lock.release()
