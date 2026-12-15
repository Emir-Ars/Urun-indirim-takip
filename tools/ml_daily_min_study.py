"""'Günün en düşük fiyatı' kuralının etkisini salt okunur ölçer.

Kendi serimizde (`own`) geçmiş günlerin fiyatı bugün yalnız 22:00 turundan
gelir. Bu araç, aynı başlangıç anları için geçmiş günlerde günün sağlam
turlarının (10:00 ve/veya 22:00) en düşük fiyatı kullanılsaydı girdilerin,
gösterilebilirliğin ve isteğe bağlı olarak dondurulan modelin olasılıklarının
nasıl değişeceğini ölçer. Model, girdi kuralları, gölge kayıtları ve 5 Ocak
2027 değerlendirmesi değişmez: araç yalnız yerel veri görüntüsünü (ve
verilirse gölge ayarını) okur, ağa ve veritabanına bağlanmaz, resmî gölge
kayıt klasörüne yazmaz.
"""

import argparse
import json
import sys
from collections import Counter
from datetime import date, timedelta
from math import floor
from pathlib import Path

from app.console import utf8_output
from app.ml.dataset import FILE_NAME, SnapshotError, read_snapshot
from app.ml.features import calculate_features, feature_rows
from app.ml.reporting import json_bytes
from app.ml.series import ANSWERED, build_series, dates
from app.ml.shadow_records import (
    CONFIG_PATH,
    FAMILY_REASON,
    HISTORY_REASON,
    MISSING_REASON,
    REASON_TITLES,
    SHADOW_RULES,
    load_config,
    resolve_path,
)

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.health_report import write_report  # noqa: E402

DEFAULT_START_DAY = date(2026, 10, 27)
RULES = ("current", "alternative")
RULE_TITLES = {
    "current": "Bugünkü kural (yalnız 22:00)",
    "alternative": "Alternatif kural (günün en düşüğü)",
}
NULL_FIELDS = (
    "log_return_1d",
    "log_return_7d",
    "log_return_14d",
    "log_return_30d",
    "volatility_30d",
)
ANCHOR_REASON_TITLES = {
    "missing_evening": "Akşam turu yok",
    "unusable_evening": "Akşam turu kullanılamaz",
    "duplicate_evening": "Akşam turu çift",
    "incomplete_evening_answers": "Akşam turunda sayfa hatası",
    "all_sold_out_evening": "Akşam turunda tümü tükendi",
    "product_not_planned": "Ürün akşam turunda planlanmamış",
}
THRESHOLDS = (0.01, 0.05)
DISCLAIMER = (
    "Bu ölçüm yalnız salt okunur bir analizdir: resmî gölge kaydına yazılmaz, "
    "dondurulan modeli ve girdi kurallarını değiştirmez ve 5 Ocak 2027 kesin "
    "değerlendirmesine girmez."
)


def daily_minimum(series, day, anchor_at=None):
    """Günün sağlam turlarındaki en düşük teklif; ileri taşıma yapılmaz.

    `own_minimum` bir turdaki sayfa hatasında bütün günü boş sayar. Burada
    tur bazında bakılır: hatalı tur atlanır, diğer turdaki bütün planlı
    sayfalar cevap verdiyse onun en düşük teklifi kullanılır. Başlangıç
    anından sonra biten tur okunmaz.
    """
    prices = []
    for view in series.runs.get(day, ()):
        if not view.usable(day) or not view.checks:
            continue
        if any(row.outcome not in ANSWERED for row in view.checks):
            continue
        if anchor_at is not None and view.run.finished_at > anchor_at:
            continue
        prices.extend(
            row.current_price for row in view.checks if row.outcome == "offer"
        )
    return min(prices, default=None)


def current_history(series, day):
    """`feature_rows` ile birebir aynı geçmiş: yalnız 22:00 fiyatı."""
    anchor = series.days[day]
    history = {}
    for at in dates(day - timedelta(days=30), day):
        value = series.days.get(at)
        price = value["reference_price"] if value else None
        if (
            value is not None
            and value["anchor_at"] is not None
            and value["anchor_at"] > anchor["anchor_at"]
        ):
            price = None
        history[at] = price
    return history


def alternative_history(series, day):
    """Başlangıç günü 22:00 fiyatında kalır; önceki 30 gün günün en düşüğüdür."""
    anchor = series.days[day]
    history = {
        at: daily_minimum(series, at, anchor["anchor_at"])
        for at in dates(day - timedelta(days=30), day - timedelta(days=1))
    }
    history[day] = anchor["reference_price"]
    return history


def recent_missing_days(history, day):
    """Gölge kuralındaki son 14 gün (başlangıç günü dahil) eksik gün sayısı."""
    window = SHADOW_RULES["recent_window_days"]
    return sum(
        history.get(day - timedelta(days=back)) is None for back in range(window)
    )


def shadow_reasons(features, missing, training_families):
    reasons = []
    if features.history_days < SHADOW_RULES["minimum_history_days"]:
        reasons.append(HISTORY_REASON)
    if 100 * missing > (
        SHADOW_RULES["maximum_recent_missing_percent"]
        * SHADOW_RULES["recent_window_days"]
    ):
        reasons.append(MISSING_REASON)
    if training_families is not None and features.family not in training_families:
        reasons.append(FAMILY_REASON)
    return sorted(reasons)


def study_rows(snapshot, training_families=None):
    """Her kendi başlangıcı için iki kuralın girdileri ve gölge gerekçeleri."""
    closed_day, series_list = build_series(snapshot)
    products = {product.product_id: product for product in snapshot.products}
    rows, own_series, market_rows = [], [], []
    for series in series_list:
        product = products[series.product_id]
        if series.source == "cimri":
            market_rows.extend(feature_rows(series, product))
            continue
        own_series.append(series)
        for day, anchor in series.days.items():
            if anchor["reference_price"] is None:
                continue
            row = dict(
                product_id=product.product_id,
                product_key=product.product_key,
                anchor_day=day,
            )
            for rule, history in (
                ("current", current_history(series, day)),
                ("alternative", alternative_history(series, day)),
            ):
                features = calculate_features(
                    product, day, series.first_observation, history
                )
                missing = recent_missing_days(history, day)
                reasons = shadow_reasons(features, missing, training_families)
                row[rule] = dict(
                    features=features,
                    missing_days_14=missing,
                    reasons=reasons,
                    showable=not reasons,
                )
            rows.append(row)
    rows.sort(key=lambda row: (row["product_id"], row["anchor_day"]))
    return closed_day, own_series, rows, market_rows


def percentile(values, share):
    """Doğrusal aradeğerli yüzdelik (numpy varsayılanıyla aynı)."""
    ordered = sorted(values)
    position = (len(ordered) - 1) * share
    low = floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def distribution(values):
    if not values:
        return dict(
            count=0, mean=None, median=None, p90=None, max=None, positive_share=None
        )
    return dict(
        count=len(values),
        mean=sum(values) / len(values),
        median=percentile(values, 0.5),
        p90=percentile(values, 0.9),
        max=max(values),
        positive_share=sum(value > 0 for value in values) / len(values),
    )


def _in_period(day, start, end):
    return (start is None or day >= start) and day <= end


def missing_days(own_series, start, end):
    """Ölçüm 1: bugünkü kuralda boş olup alternatifte dolan ürün×gün."""
    missing, filled = Counter(), Counter()
    for series in own_series:
        for day, entry in series.days.items():
            if not _in_period(day, start, end) or entry["reference_price"] is not None:
                continue
            reasons = entry["anchor_reasons"] or ["unknown"]
            recovered = daily_minimum(series, day) is not None
            for reason in reasons:
                missing[reason] += 1
                filled[reason] += recovered
    total = sum(
        entry["reference_price"] is None
        for series in own_series
        for day, entry in series.days.items()
        if _in_period(day, start, end)
    )
    recovered = sum(
        entry["reference_price"] is None and daily_minimum(series, day) is not None
        for series in own_series
        for day, entry in series.days.items()
        if _in_period(day, start, end)
    )
    return dict(
        current_missing=total,
        filled_by_alternative=recovered,
        still_missing=total - recovered,
        reasons={
            reason: dict(missing=missing[reason], filled=filled[reason])
            for reason in sorted(missing)
        },
    )


def missing_ratio(rows, market_rows, start, end):
    """Ölçüm 2: `missing_ratio_30d` dağılımı ve Cimri ortalaması (ayrı seri)."""
    market = [
        row.features.missing_ratio_30d
        for row in market_rows
        if _in_period(row.metadata.anchor_day, start, end)
    ]
    result = {
        rule: distribution([row[rule]["features"].missing_ratio_30d for row in rows])
        for rule in RULES
    }
    result["cimri"] = dict(
        count=len(market), mean=sum(market) / len(market) if market else None
    )
    return result


def null_rates(rows):
    """Ölçüm 3: gecikmeli getiri ve oynaklık NULL sayıları."""
    total = len(rows)
    result = {}
    for name in NULL_FIELDS:
        result[name] = {}
        for rule in RULES:
            count = sum(getattr(row[rule]["features"], name) is None for row in rows)
            result[name][rule] = dict(
                nulls=count, share=count / total if total else None
            )
    return result


def showable_effect(rows, family_check):
    """Ölçüm 4: gölge eşikleriyle gösterilebilirlik ve gerekçe kırılımı."""
    return dict(
        rows=len(rows),
        family_check_applied=family_check,
        showable={rule: sum(row[rule]["showable"] for row in rows) for rule in RULES},
        newly_showable=sum(
            row["alternative"]["showable"] and not row["current"]["showable"]
            for row in rows
        ),
        no_longer_showable=sum(
            row["current"]["showable"] and not row["alternative"]["showable"]
            for row in rows
        ),
        reasons={
            rule: dict(
                sorted(
                    Counter(
                        reason for row in rows for reason in row[rule]["reasons"]
                    ).items()
                )
            )
            for rule in RULES
        },
        missing_days_14={
            rule: distribution([row[rule]["missing_days_14"] for row in rows])
            for rule in RULES
        },
    )


def difference_summary(differences):
    absolute = [abs(value) for value in differences]
    if not differences:
        return dict(
            rows=0,
            mean_absolute=None,
            median_absolute=None,
            p95_absolute=None,
            max_absolute=None,
            mean_signed=None,
            **{f"at_least_{limit:g}": 0 for limit in THRESHOLDS},
        )
    return dict(
        rows=len(differences),
        mean_absolute=sum(absolute) / len(absolute),
        median_absolute=percentile(absolute, 0.5),
        p95_absolute=percentile(absolute, 0.95),
        max_absolute=max(absolute),
        mean_signed=sum(differences) / len(differences),
        **{
            f"at_least_{limit:g}": sum(value >= limit for value in absolute)
            for limit in THRESHOLDS
        },
    )


def probability_differences(rows, model):
    """Ölçüm 5: yalnız bellekte; alternatif eksi bugünkü olasılık."""
    from app.ml.models import design_matrix, predict_frozen

    predictable = [
        row
        for row in rows
        if row["current"]["features"].history_days
        >= SHADOW_RULES["minimum_history_days"]
    ]
    if not predictable:
        return dict(all_predicted={}, both_showable={})
    predicted = {
        rule: predict_frozen(
            model.loaded.frozen,
            design_matrix([row[rule]["features"] for row in predictable]),
        )
        for rule in RULES
    }
    both = [
        index
        for index, row in enumerate(predictable)
        if row["current"]["showable"] and row["alternative"]["showable"]
    ]
    result = dict(all_predicted={}, both_showable={})
    for name in sorted(predicted["current"]):
        differences = [
            float(after) - float(before)
            for before, after in zip(
                predicted["current"][name], predicted["alternative"][name]
            )
        ]
        result["all_predicted"][name] = difference_summary(differences)
        result["both_showable"][name] = difference_summary(
            [differences[index] for index in both]
        )
    return result


def period_study(own_series, rows, market_rows, start, end, model):
    selected = [row for row in rows if _in_period(row["anchor_day"], start, end)]
    result = dict(
        start_day=start,
        end_day=end,
        anchor_rows=len(selected),
        missing_days=missing_days(own_series, start, end),
        missing_ratio_30d=missing_ratio(selected, market_rows, start, end),
        null_rates=null_rates(selected),
        showable=showable_effect(selected, model is not None),
        probability_differences=None,
    )
    if model is not None:
        result["probability_differences"] = probability_differences(selected, model)
    return result


def build_study(snapshot, snapshot_sha256, start_day, model=None):
    families = model.training_families if model is not None else None
    closed_day, own_series, rows, market_rows = study_rows(snapshot, families)
    if start_day > closed_day:
        raise ValueError(
            f"Başlangıç günü ({start_day}) son kapanmış günden ({closed_day}) sonra"
        )
    first_days = [min(series.days) for series in own_series if series.days]
    full_start = min(first_days, default=closed_day)
    study = dict(
        format_version=1,
        kind="daily_minimum_study",
        read_only=True,
        official_shadow_record=False,
        final_evaluation_included=False,
        snapshot_sha256=snapshot_sha256,
        snapshot_captured_at=snapshot.captured_at,
        last_closed_day=closed_day,
        shadow_rules=SHADOW_RULES,
        model=None,
        periods=dict(
            primary=period_study(
                own_series, rows, market_rows, start_day, closed_day, model
            ),
            full_series=period_study(
                own_series, rows, market_rows, full_start, closed_day, model
            ),
        ),
    )
    if model is not None:
        study["model"] = dict(
            choice=model.loaded.frozen.choice,
            manifest_sha256=model.loaded.manifest_sha256,
        )
    return json.loads(json_bytes(study))


def _number(value, digits=4):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _percent(value):
    return "—" if value is None else f"%{100 * value:.1f}"


def _period_markdown(title, period):
    days = period["missing_days"]
    ratio = period["missing_ratio_30d"]
    show = period["showable"]
    lines = [
        f"## {title}: {period['start_day']} – {period['end_day']}",
        "",
        f"Başlangıç satırı (22:00 fiyatı olan ürün×gün): {period['anchor_rows']}",
        "",
        "### 1. Eksik ürün×gün ve kapanma nedenleri",
        "",
        "| Ölçü | Ürün×gün |",
        "|---|---:|",
        f"| Bugünkü kuralda eksik | {days['current_missing']} |",
        f"| Alternatif kuralda dolan | {days['filled_by_alternative']} |",
        f"| Alternatifte de eksik kalan | {days['still_missing']} |",
        "",
    ]
    if days["reasons"]:
        lines += ["| Akşam nedeni | Eksik | Alternatifte dolan |", "|---|---:|---:|"]
        lines += [
            f"| {ANCHOR_REASON_TITLES.get(reason, reason)} (`{reason}`) | "
            f"{entry['missing']} | {entry['filled']} |"
            for reason, entry in period["missing_days"]["reasons"].items()
        ]
    else:
        lines.append("Bu dönemde eksik ürün×gün yok.")
    lines += [
        "",
        "### 2. `missing_ratio_30d` dağılımı",
        "",
        "| Kural | Satır | Ortalama | Medyan | p90 | Maks | > 0 satır payı |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for rule in RULES:
        entry = ratio[rule]
        lines.append(
            f"| {RULE_TITLES[rule]} | {entry['count']} | {_number(entry['mean'])} | "
            f"{_number(entry['median'])} | {_number(entry['p90'])} | "
            f"{_number(entry['max'])} | {_percent(entry['positive_share'])} |"
        )
    lines += [
        f"| Cimri serisi (yalnız karşılaştırma) | {ratio['cimri']['count']} | "
        f"{_number(ratio['cimri']['mean'])} | — | — | — | — |",
        "",
        "Cimri ve kendi serimiz birleştirilmez; Cimri satırı yalnız kıyas içindir.",
        "",
        "### 3. Gecikmeli getiri ve oynaklık NULL oranları",
        "",
        "| Girdi | Bugünkü NULL | Bugünkü oran | Alternatif NULL | Alternatif oran |",
        "|---|---:|---:|---:|---:|",
    ]
    for name in NULL_FIELDS:
        entry = period["null_rates"][name]
        lines.append(
            f"| `{name}` | {entry['current']['nulls']} | "
            f"{_percent(entry['current']['share'])} | "
            f"{entry['alternative']['nulls']} | "
            f"{_percent(entry['alternative']['share'])} |"
        )
    lines += [
        "",
        "### 4. Gösterilebilirlik etkisi",
        "",
        "| Ölçü | Bugünkü | Alternatif |",
        "|---|---:|---:|",
        f"| Gösterilebilir satır | {show['showable']['current']} | "
        f"{show['showable']['alternative']} |",
    ]
    for reason in sorted(set(show["reasons"]["current"]) | set(REASON_TITLES)):
        if reason == FAMILY_REASON and not show["family_check_applied"]:
            continue
        lines.append(
            f"| {REASON_TITLES[reason]} | "
            f"{show['reasons']['current'].get(reason, 0)} | "
            f"{show['reasons']['alternative'].get(reason, 0)} |"
        )
    lines += [
        f"| Son 14 günde ortalama eksik gün | "
        f"{_number(show['missing_days_14']['current']['mean'], 2)} | "
        f"{_number(show['missing_days_14']['alternative']['mean'], 2)} |",
        "",
        f"Alternatif kuralla yeni gösterilebilir olan satır: "
        f"{show['newly_showable']}; gösterilebilirken düşen satır: "
        f"{show['no_longer_showable']}.",
        "",
    ]
    if not show["family_check_applied"]:
        lines += [
            "Aile kontrolü (eğitim diliminde olmayan aile) uygulanmadı: "
            "`--shadow-config` verilmediği için model yüklenmedi.",
            "",
        ]
    lines += ["### 5. Model olasılık farkı (yalnız analiz)", ""]
    differences = period["probability_differences"]
    if differences is None:
        lines += [
            "Hesaplanmadı: `--shadow-config` verilmediği için model yüklenmedi.",
            "",
        ]
        return lines
    lines += [DISCLAIMER, ""]
    if not differences["all_predicted"]:
        return lines + ["Geçmişi 30 gün ve üzeri olan satır yok.", ""]
    lines += [
        "Fark = alternatif girdilerle olasılık − bugünkü girdilerle olasılık.",
        "",
        "| Model | Grup | Satır | Ort. mutlak | Medyan mutlak | p95 mutlak | "
        "Maks mutlak | Ort. işaretli | ≥ 0.01 | ≥ 0.05 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for group, label in (
        ("all_predicted", "Tüm tahminli satırlar"),
        ("both_showable", "İki kuralda da gösterilebilir"),
    ):
        for name, entry in differences[group].items():
            lines.append(
                f"| `{name}` | {label} | {entry['rows']} | "
                f"{_number(entry['mean_absolute'])} | "
                f"{_number(entry['median_absolute'])} | "
                f"{_number(entry['p95_absolute'])} | "
                f"{_number(entry['max_absolute'])} | "
                f"{_number(entry['mean_signed'])} | "
                f"{entry['at_least_0.01']} | {entry['at_least_0.05']} |"
            )
    return lines + [""]


def markdown_report(study):
    lines = [
        "# 'Günün en düşük fiyatı' kuralının etkisi (salt okunur ölçüm)",
        "",
        f"Veri görüntüsü: {study['snapshot_captured_at']} (UTC) · SHA-256 "
        f"{study['snapshot_sha256']}",
        f"Son kapanmış gün: {study['last_closed_day']}",
    ]
    if study["model"] is not None:
        lines.append(
            f"Model: {study['model']['choice']} (manifest SHA-256 "
            f"{study['model']['manifest_sha256']})"
        )
    lines += [
        "",
        DISCLAIMER,
        "",
        "Başlangıç anı iki kuralda da aynıdır: satır yalnız 22:00 turu sağlam "
        "günlerde oluşur ve başlangıç gününün fiyatı 22:00 fiyatıdır. Bugünkü "
        "kural önceki 30 günde yalnız 22:00 fiyatını kullanır. Alternatif kural "
        "önceki 30 günde, başlangıç anından önce biten ve bütün planlı sayfaları "
        "cevap vermiş turların (10:00 ve/veya 22:00) en düşük teklifini kullanır; "
        "önceki günden fiyat taşınmaz.",
        "",
    ]
    lines += _period_markdown("İnceleme dönemi", study["periods"]["primary"])
    lines += _period_markdown("Tam seri", study["periods"]["full_series"])
    return "\n".join(lines).rstrip("\n") + "\n"


def snapshot_directory(path):
    path = Path(path)
    if path.is_file():
        if path.name != FILE_NAME:
            raise ValueError(f"Veri görüntüsü dosyası {FILE_NAME} olmalı: {path}")
        return path.parent
    return path


def official_records_dir(shadow_config):
    path = shadow_config or (CONFIG_PATH if CONFIG_PATH.is_file() else None)
    if path is None:
        return None
    return resolve_path(load_config(path).records_dir).resolve()


def check_output_dir(directory, records_dir):
    directory = Path(directory).resolve()
    if records_dir is not None and (
        directory == records_dir or records_dir in directory.parents
    ):
        raise ValueError(
            f"Resmî gölge kayıt klasörüne yazılmaz; başka bir klasör seçin: "
            f"{directory}"
        )
    if directory.exists():
        raise FileExistsError(f"Yeni bir çıktı klasörü seçin: {directory}")


def load_shadow_model(path):
    from app.ml.shadow import load_model

    return load_model(load_config(path))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument(
        "--start-day", type=date.fromisoformat, default=DEFAULT_START_DAY
    )
    parser.add_argument("--shadow-config", type=Path)
    args = parser.parse_args(argv)
    utf8_output()
    try:
        if args.output_dir is not None:
            check_output_dir(args.output_dir, official_records_dir(args.shadow_config))
        snapshot, digest = read_snapshot(snapshot_directory(args.snapshot))
        model = (
            load_shadow_model(args.shadow_config)
            if args.shadow_config is not None
            else None
        )
        study = build_study(snapshot, digest, args.start_day, model)
        report = markdown_report(study)
        if args.output_dir is None:
            sys.stdout.write(report)
            return 0
        write_report(
            args.output_dir,
            {
                "study.json": json_bytes(study).decode("utf-8") + "\n",
                "report.md": report,
            },
        )
    except (OSError, ValueError, KeyError, TypeError, SnapshotError) as exc:
        print(f"Ölçüm hazırlanamadı: {exc}", file=sys.stderr)
        return 1
    print(f"Ölçüm raporu: {args.output_dir / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
