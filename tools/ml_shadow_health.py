"""Doğrulanmış gölge değerlendirmelerinden tarih sıralı bir izleme raporu üretir."""

import argparse
import sys
from datetime import date
from pathlib import Path

from app.console import utf8_output
from app.ml.shadow_evaluation import EVALUATION_RULES, read_outputs
from app.ml.shadow_records import CONFIG_PATH, load_config, resolve_path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.health_report import write_report  # noqa: E402

GATES = {
    "calendar_span": "Takvim günü",
    "november_covered": "Kasım kapsandı",
    "outside_november_days": "Kasım dışı gün",
    "positive_clusters": "Olumlu küme",
    "brier_skill": "Brier skill",
    "mean_gap": "Ortalama fark",
    "supported_bin_gap": "Destekli kova farkı",
}
STATUS = {
    "not_evaluable": "Değerlendirilemedi",
    "met": "Karşılandı",
    "not_met": "Karşılanmadı",
}


def number(value):
    if value is None:
        return "—"
    if type(value) is bool:
        return "Evet" if value else "Hayır"
    return f"{value:.4f}" if isinstance(value, float) else str(value)


def timeline(config):
    points = []
    for path in resolve_path(config.records_dir).glob("degerlendirme_*"):
        if not path.is_dir():
            continue
        report, _ = read_outputs(path)
        source = report["input"]
        if source["model_manifest_sha256"] != config.model_manifest_sha256:
            raise ValueError(f"Farklı model kaydı: {path.name}")
        choice = source["choice"]
        gate = report["gate"]
        points.append(
            dict(
                day=date.fromisoformat(source["last_closed_day"]),
                folder=path.name,
                scores=report["scores"]["main"][choice],
                status=STATUS[gate["status"]],
                gate={
                    v["name"]: v["value"]
                    for v in gate["readiness"] + gate["performance"]
                },
                slices={
                    name: report["information_slices"][name][choice]
                    for name in (
                        "missing_at_most_10_percent",
                        "missing_over_10_percent",
                    )
                },
            )
        )
    if not points:
        raise ValueError("Gölge değerlendirme klasörü bulunamadı.")
    return sorted(points, key=lambda p: (p["day"], p["folder"]))


def trend_chart(points):
    first, last = points[0]["day"], points[-1]["day"]
    days = max(1, (last - first).days)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 284" '
        'font-family="sans-serif" font-size="14">',
        "<title>Asıl grupta ortalama kesinlik (AP) ve Brier puanı</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="45" y="24" fill="#086d77">AP · yüksek daha iyi</text>',
        '<text x="320" y="24" fill="#9a4314">Brier · düşük daha iyi</text>',
    ]
    for v in (0, 0.25, 0.5, 0.75, 1):
        y = 236 - 190 * v
        svg += [
            f'<path d="M46 {y} H716" stroke="#ddd"/>',
            f'<text x="5" y="{y+4}">{v:g}</text>',
        ]
    for key, color in (("average_precision", "#086d77"), ("brier", "#9a4314")):
        prev = None
        for p in points:
            value = p["scores"][key]
            if value is None:
                prev = None
                continue
            x = 46 + 670 * (p["day"] - first).days / days
            y = 236 - 190 * value
            if prev is not None:
                svg.append(
                    f'<path d="M{prev[0]} {prev[1]} L{x} {y}" stroke="{color}"/>'
                )
            svg.append(
                f'<circle cx="{x}" cy="{y}" r="4" fill="{color}">'
                f'<title>{p["day"]} · {key}: {value:.4f}</title></circle>'
            )
            prev = (x, y)
    svg.append(f'<text x="46" y="267">{first}</text>')
    if last != first:
        svg.append(f'<text x="716" y="267" text-anchor="end">{last}</text>')
    return "\n".join(svg + ["</svg>"])


def trend_report(points):
    final = date.fromisoformat(EVALUATION_RULES["final_evaluation_date"])
    remaining = max(0, (final - points[-1]["day"]).days)
    lines = [
        "# Gölge değerlendirme eğilimi",
        "",
        f"Son kapanmış veri gününden {final} tarihine {remaining} gün. "
        "Her satır, o rapordaki birikimli asıl grubu gösterir.",
        "",
        "| Son gün | " + " | ".join(GATES.values()) + " | Kapı |",
        "|---|" + "---:|" * len(GATES) + "---|",
    ]
    for p in points:
        values = " | ".join(number(p["gate"][key]) for key in GATES)
        lines.append(f"| {p['day']} | {values} | {p['status']} |")
    lines += [
        "",
        "![AP ve Brier eğilimi](trend.svg)",
        "",
        "## Eksik fiyat günlerinin payına göre karşılaştırma",
        "",
        "| Rapor | Son gün | Eksik gün payı | Satır | AP | Brier |",
        "|---|---|---|---:|---:|---:|",
    ]
    for p in points:
        for name, label in (
            ("missing_at_most_10_percent", "≤ %10"),
            ("missing_over_10_percent", "> %10"),
        ):
            s = p["slices"][name]
            lines.append(
                f"| {p['folder']} | {p['day']} | {label} | {s['rows']} | "
                f"{number(s['average_precision'])} | {number(s['brier'])} |"
            )
    return {"report.md": "\n".join(lines) + "\n", "trend.svg": trend_chart(points)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    utf8_output()
    try:
        write_report(args.output_dir, trend_report(timeline(load_config(args.config))))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"Gölge eğilimi hazırlanamadı: {exc}", file=sys.stderr)
        return 1
    print(f"Gölge eğilimi: {args.output_dir / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
