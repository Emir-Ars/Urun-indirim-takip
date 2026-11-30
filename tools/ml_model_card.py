"""Kayıtlı R2 + Platt modelinin katsayılarından Markdown ve SVG üretir."""

import argparse
import hashlib
import json
import math
import sys
from html import escape
from pathlib import Path

from app.console import utf8_output
from app.ml.shadow_records import CONFIG_PATH, load_config, resolve_path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.health_report import write_report  # noqa: E402


def read_model(config):
    directory = resolve_path(config.evidence.model)
    raw = (directory / "manifest.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != config.model_manifest_sha256:
        raise ValueError("Ön kayıtlı model manifesti eşleşmedi.")
    manifest = json.loads(raw)
    model_bytes = (directory / "model.json").read_bytes()
    if hashlib.sha256(model_bytes).hexdigest() != manifest["files"]["model.json"]:
        raise ValueError("model.json parmak izi eşleşmedi.")
    document = json.loads(model_bytes)
    model = document["model"]
    if (
        manifest["status"] != "complete"
        or (manifest["choice"], document["choice"], model["choice"])
        != ("r2_platt",) * 3
    ):
        raise ValueError("Tamamlanmış R2 + Platt modeli gerekli.")
    return model


def finite(value):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError("Sonlu bir katsayı bekleniyordu.")
    return value


def chart(items):
    height = 64 + len(items) * 28
    width = 900
    maximum = max((abs(v) for _, v in items), default=0) or 1
    rows = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        'font-family="sans-serif" font-size="14">',
        "<title>En büyük pozitif ve negatif R2 katsayıları</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="12" y="24">R2 katsayıları · merkez çizgisi sıfır</text>',
        f'<path d="M570 34 V{height-12}" stroke="#657786"/>',
    ]
    for i, (name, value) in enumerate(items):
        y = 40 + 28 * i
        length = 210 * abs(value) / maximum
        x = 570 - length if value < 0 else 570
        color = "#b45309" if value < 0 else "#147d83"
        rows += [
            f'<text x="12" y="{y+13}">{escape(name)}</text>',
            f'<rect x="{x:.2f}" y="{y}" width="{length:.2f}" '
            f'height="16" fill="{color}"/>',
            f'<text x="804" y="{y+13}">{value:+.4f}</text>',
        ]
    return "\n".join(rows + ["</svg>"])


def model_card(model, digest):
    coefficients = {k: finite(v) for k, v in model["r2"]["coefficients"].items()}
    ranked = sorted(coefficients.items(), key=lambda item: (-item[1], item[0]))
    top = [p for p in ranked if p[1] > 0][:5] + [p for p in ranked[::-1] if p[1] < 0][
        :5
    ]
    slope = finite(model["platt"]["slope"])
    intercept = finite(model["platt"]["intercept"])
    lines = [
        "# Dondurulmuş model kartı · R2 + Platt",
        "",
        f"Model manifesti: `{digest}`",
        "",
        f"Cimri eğitiminden {len(ranked)} katsayı. Sayısal girdiler eğitim "
        "ölçeğinde standartlaştırılır. Kategori katsayıları ilgili göstergenin "
        "etkinleşmesini temsil eder.",
        "",
        "![En büyük pozitif ve negatif katsayılar](coefficients.svg)",
        "",
        f"R2 sabit terimi {finite(model['r2']['intercept']):.5f}. "
        f"Platt eğimi {slope:.5f}, kesişimi {intercept:.5f}. "
        "Kalibrasyon formülü p = 1 / (1 + exp(eğim × skor + kesişim)).",
        "",
    ]
    for field, description in (
        (
            "ratio_min_30d",
            "Cimri serisinde tek bir olağandışı düşük minimum, "
            "güncel fiyatın 30 günlük minimuma oranını yükseltebilir.",
        ),
        (
            "missing_ratio_30d",
            "30 günlük pencerede fiyatı eksik günlerin payını ölçer.",
        ),
    ):
        value = coefficients[field]
        lines.append(
            f"- **{field}** — {description} Diğer girdiler sabitken "
            f"bir eğitim standart sapması artış, R2 doğrusal skorunu "
            f"{value:+.5f} değiştirir."
        )
    lines += ["", "| Özellik | R2 katsayısı |", "|---|---:|"]
    lines += [f"| {name} | {value:+.6f} |" for name, value in ranked]
    return {"report.md": "\n".join(lines) + "\n", "coefficients.svg": chart(top)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    utf8_output()
    try:
        config = load_config(args.config)
        files = model_card(read_model(config), config.model_manifest_sha256)
        write_report(args.output_dir, files)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"Model kartı hazırlanamadı: {exc}", file=sys.stderr)
        return 1
    print(f"Model kartı: {args.output_dir / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
