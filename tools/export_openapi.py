"""FastAPI OpenAPI şemasının web arayüzü için sözleşme kopyası (yazma ve denetim).

`python tools/export_openapi.py` şemayı `web/openapi.json` dosyasına yazar;
`--check` dosyaya dokunmadan güncel olup olmadığını denetler (CI). Şema
üretilirken veritabanına bağlanılmaz: havuz yalnız uygulama başlarken açılır.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.api.main import create_app

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "web" / "openapi.json"
WRITE_COMMAND = "python tools/export_openapi.py"


def render_schema() -> bytes:
    """Aynı koddan her seferinde aynı baytları üretir (UTF-8, LF, sonda satır sonu)."""
    schema = create_app().openapi()
    text = json.dumps(schema, ensure_ascii=False, indent=2) + "\n"
    return text.encode("utf-8")


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "API OpenAPI şemasını web/openapi.json sözleşmesine yazar veya denetler."
        )
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Dosyayı değiştirmeden şemayla aynı olup olmadığını denetle",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Sözleşme dosyası (varsayılan: web/openapi.json)",
    )
    args = parser.parse_args(argv)
    expected = render_schema()
    name = _display(args.output)

    if args.check:
        try:
            current = args.output.read_bytes()
        except FileNotFoundError:
            print(f"OpenAPI sözleşmesi bulunamadı: {name}")
            print(f"Üretmek için `{WRITE_COMMAND}` çalıştırıp dosyayı commit edin.")
            return 1
        if current != expected:
            print(f"OpenAPI sözleşmesi API şemasıyla aynı değil: {name}")
            print(
                f"Backend şeması değiştiyse `{WRITE_COMMAND}` çalıştırın, farkı "
                "inceleyin ve dosyayı aynı commit'e ekleyin."
            )
            return 1
        print(f"OpenAPI sözleşmesi güncel: {name}")
        return 0

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(expected)
    print(f"OpenAPI sözleşmesi yazıldı: {name} ({len(expected):,} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
