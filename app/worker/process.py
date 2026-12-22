"""Canlı komutu ayrı süreçte çalıştırır ve gerektiğinde bütün ağacıyla durdurur.

İş parçacığı zorla durdurulamaz, süreç durdurulabilir. Çıktı boruya değil dosyaya
gider: okunmayan boru dolunca komut kilitlenir.
"""

from collections.abc import Callable, Mapping
from contextlib import suppress
import os
from pathlib import Path
import signal
import subprocess
import time

POLL_SECONDS = 0.5
# Tur, süren sayfa isteği (en çok 20 sn) bitince durabilir. Kuyruk kirasından
# (queue.LEASE) kısa olmalı.
STOP_GRACE_SECONDS = 30
KILL_WAIT_SECONDS = 10
WINDOWS = os.name == "nt"
# Ayrı grup: worker'a basılan Ctrl+C komuta gitmez, durdurmayı worker yönetir.
_OWN_GROUP = (
    {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    if WINDOWS
    else {"start_new_session": True}
)


def run_command(
    args: list[str],
    *,
    log_path: Path,
    env: Mapping[str, str] | None = None,
    tick: Callable[[], None],
) -> int:
    """Komut bitene kadar `tick` çağırır; `tick` hata verirse komutu durdurur."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as log:
        process = subprocess.Popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONUNBUFFERED": "1", **(env or {})},
            **_OWN_GROUP,
        )
        try:
            while True:
                with suppress(subprocess.TimeoutExpired):
                    return process.wait(POLL_SECONDS)
                tick()
        except BaseException:
            stop(process)
            raise


def stop(process: subprocess.Popen) -> None:
    """Önce kapanmasını ister, süre dolarsa süreç ağacını öldürür."""
    if process.poll() is not None:
        return
    # Konsolsuz worker'da sinyal gönderilemez (OSError); doğrudan bekleme ve
    # zorla kapatma kalır.
    with suppress(OSError):
        if WINDOWS:
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(process.pid, signal.SIGTERM)
    deadline = time.monotonic() + STOP_GRACE_SECONDS
    try:
        # Kısa dilimler: Windows'ta uzun beklemeyi ikinci Ctrl+C kesemez.
        while time.monotonic() < deadline:
            with suppress(subprocess.TimeoutExpired):
                process.wait(POLL_SECONDS)
                return
    except BaseException:
        _kill_tree(process)
        raise
    _kill_tree(process)


def _kill_tree(process: subprocess.Popen) -> None:
    if WINDOWS:
        # .venv python.exe asıl yorumlayıcıyı alt süreç olarak açar.
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(process.pid)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    else:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
    process.wait(KILL_WAIT_SECONDS)
