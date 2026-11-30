"""Sağlık araçlarının UTF-8 rapor dosyalarını yeni bir klasöre yazar."""

from pathlib import Path
from tempfile import TemporaryDirectory


def write_report(directory: Path, files: dict[str, str]):
    directory.parent.mkdir(parents=True, exist_ok=True)
    if directory.exists():
        raise FileExistsError(f"Yeni bir çıktı klasörü seçin: {directory}")
    # Okuyucu, Markdown hazırken grafiğin henüz yazılmadığı bir paket görmesin.
    with TemporaryDirectory(dir=directory.parent) as temporary:
        staged = Path(temporary) / "report"
        staged.mkdir()
        for name, content in files.items():
            (staged / name).write_text(content, encoding="utf-8", newline="\n")
        staged.rename(directory)
