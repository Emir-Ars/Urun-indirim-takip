"""Web arayüzünün derlemeye giren kaynaklarının parmak izi.

Teslim imajında web kaynakları bulunmaz, yalnız derlenmiş dosyalar vardır.
Bu yüzden aynı değer Docker derlemesinde bu dosya betik olarak çalıştırılıp
hesaplanır ve imaja yazılır; kaynak bilgisayarda doğrudan kaynaklardan
hesaplanır. İki tarafın aynı kodu kullanması için modül yalnız standart
kütüphaneye dayanır (`python web_source.py <web klasörü>`).
"""

import hashlib
import json
import sys
from pathlib import Path

# Derlemeye giren dosyalar; `.dockerignore` aynı listeyi imaja izin verir.
# Lint/biçim ayarları, OpenAPI kopyası ve betikler derleme çıktısını
# değiştirmediği için parmak izine girmez.
BUILD_FILES = (
    ".npmrc",
    "index.html",
    "package-lock.json",
    "package.json",
    "tsconfig.json",
    "vite.config.ts",
)
BUILD_DIRS = ("public", "src")


def build_inputs(web: Path) -> list[Path]:
    missing = [name for name in BUILD_FILES if not (web / name).is_file()]
    if missing:
        raise FileNotFoundError("Web derleme dosyası eksik: " + ", ".join(missing))
    paths = [web / name for name in BUILD_FILES]
    for name in BUILD_DIRS:
        paths += [path for path in (web / name).rglob("*") if path.is_file()]
    return sorted(paths, key=lambda path: path.relative_to(web).as_posix())


def web_source_sha256(web: Path) -> str:
    values = {}
    for path in build_inputs(web):
        # Windows çalışma kopyası ile Linux derlemesi aynı değeri vermeli.
        content = path.read_bytes().removeprefix(b"\xef\xbb\xbf")
        content = content.replace(b"\r\n", b"\n")
        values[path.relative_to(web).as_posix()] = hashlib.sha256(content).hexdigest()
    encoded = json.dumps(values, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


if __name__ == "__main__":
    print(web_source_sha256(Path(sys.argv[1])))
