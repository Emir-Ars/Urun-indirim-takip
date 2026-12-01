"""Komut satırı araçlarının ortak çıktı yardımcıları.

Görev Zamanlayıcı'nın pythonw.exe ile penceresiz başlattığı komutlar (fiyat turu ve
zamanlanmış keşif) çıktısını bir log dosyasına da yazar; ekran akışları yoktur
(sys.stdout ve sys.stderr None). İkisi aynı yardımcıları kullanır.
"""

import contextlib
import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path


def utf8_output() -> None:
    # Çıktı dosyaya yönlendirildiğinde de Türkçe karakterler bozulmasın; hata
    # çıktısı (stderr) da dahil. pythonw.exe altında akışlar hiç yoktur (None).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def open_log(log_dir: Path, prefix: str):
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / f"{prefix}_{datetime.now():%Y-%m-%d_%H-%M-%S_%f}.log"
    # Satır satır yazılır: iş ortasında bilgisayar kapanırsa o ana kadarki
    # satırlar dosyada kalır.
    return path.open("a", encoding="utf-8", buffering=1)


class _Tee:
    """Yazılanı log dosyasına ve (varsa) asıl akışa gönderir."""

    def __init__(self, log, stream):
        self.log = log
        self.stream = stream

    def write(self, text):
        self.log.write(text)
        if self.stream is not None:
            self.stream.write(text)
        return len(text)

    def flush(self):
        self.log.flush()
        if self.stream is not None:
            self.stream.flush()


@contextlib.contextmanager
def tee_output(log):
    """stdout ve stderr'e (ilerleme, hata, traceback) yazılanı log'a da yazar."""
    saved = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = _Tee(log, saved[0]), _Tee(log, saved[1])
    try:
        yield
    finally:
        sys.stdout, sys.stderr = saved


def _append_run_summary(
    log_dir: Path,
    *,
    prefix: str,
    title: str,
    log_path: Path,
    started_at: datetime,
    finished_at: datetime,
    duration_seconds: float,
    exit_code: int,
) -> None:
    entry = {
        "prefix": prefix,
        "title": title,
        "log_file": log_path.name,
        "started_at": started_at.isoformat(timespec="seconds"),
        "finished_at": finished_at.isoformat(timespec="seconds"),
        "duration_seconds": duration_seconds,
        "exit_code": exit_code,
    }
    with contextlib.suppress(OSError):
        with (log_dir / "runs.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_logged(log_dir: Path, prefix: str, title: str, work) -> int:
    """Zamanlanmış komutu log dosyasıyla çalıştırır ve çıkış kodunu döndürür.

    Ekransız çalışmanın tek yazılı kaydı log olduğu için log açılamazsa iş hiç
    başlamaz (1). `work` açılan log dosyasının yolunu alır ve çıkış kodu döndürür.
    """
    try:
        log = open_log(log_dir, prefix)
    except OSError as exc:
        print(f"Log dosyası açılamadı: {exc}", file=sys.stderr)
        return 1
    log_path = Path(log.name)
    started_at = datetime.now().astimezone()
    monotonic_start = time.monotonic()
    with log, tee_output(log):
        print(f"{title} · {started_at:%Y-%m-%d %H:%M:%S} (yerel saat)")
        try:
            code = work(log_path)
        except Exception:
            # Program hatası: ayrıntısı ekransız çalışmada da kaybolmasın.
            traceback.print_exc()
            code = 1
        finished_at = datetime.now().astimezone()
        duration_seconds = round(max(0.0, time.monotonic() - monotonic_start), 2)
        print(
            f"Bitiş: {finished_at:%Y-%m-%d %H:%M:%S} (yerel saat) · "
            f"Süre: {duration_seconds:.2f} sn"
        )
        print(f"Çıkış kodu: {code}")
    _append_run_summary(
        log_dir,
        prefix=prefix,
        title=title,
        log_path=log_path,
        started_at=started_at,
        finished_at=finished_at,
        duration_seconds=duration_seconds,
        exit_code=code,
    )
    return code
