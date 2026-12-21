"""Kesin değerlendirme öncesi gölge kayıtlarının salt okunur ön izlemesi.

Resmî gösterim kapısını (`shadow_display.prediction_for`) açmaz; yalnız
tamamlanmış resmî kayıtları kaynak görüntüyle doğrulayıp okur. İstek sırasında
model, pickle veya sayısal kütüphane yüklenmez.
"""

import re
from datetime import date, timedelta

from app.contracts import utc_now
from app.ml.features import feature_rows
from app.ml.series import ISTANBUL, build_series
from app.ml.shadow_display import source_snapshot
from app.ml.shadow_records import (
    FAMILY_REASON,
    HISTORY_REASON,
    MISSING_REASON,
    RECORD_PREFIX,
    load_config,
    parse_utc,
    read_shadow_outputs,
    resolve_path,
)

MISSING_RECORD_REASON = "shadow_record_missing"


def _completed_records(root, config, now):
    """Tamamlanmış klasörleri doğrular; aynı (ürün, gün) iki kez sayılmaz."""
    keys, product_keys, choices, inventory = set(), set(), set(), []
    for folder in sorted(root.glob(f"{RECORD_PREFIX}*")):
        if not folder.is_dir():
            continue
        try:
            (folder / "manifest.json").stat()
        except FileNotFoundError:
            continue
        manifest, rows = read_shadow_outputs(folder)
        captured = parse_utc(manifest["snapshot_captured_at"])
        closed = captured.astimezone(ISTANBUL).date() - timedelta(days=1)
        if (
            manifest["model_manifest_sha256"] != config.model_manifest_sha256
            or manifest["last_closed_day"] != closed.isoformat()
            or manifest["start_day"] != config.start_day.isoformat()
            or captured > now
            or not re.fullmatch(r"[0-9a-f]{64}", manifest["snapshot_sha256"])
        ):
            raise ValueError("Resmi kaydın model veya zaman bilgisi uyuşmuyor")
        choices.add(manifest["choice"])
        for row in rows:
            day = date.fromisoformat(row["anchor_day"])
            key = row["product_id"], day
            product_key = row["product_key"], day
            if (
                key in keys
                or product_key in product_keys
                or not config.start_day <= day <= closed
            ):
                raise ValueError("Resmi kayıt anahtarı tekrarlı veya tarih dışı")
            if row["recorded_after_days"] != (closed + timedelta(days=1) - day).days:
                raise ValueError("Resmi kaydın gecikme bilgisi uyuşmuyor")
            keys.add(key)
            product_keys.add(product_key)
            inventory.append((folder, manifest, row))
    if len(choices) > 1:
        raise ValueError("Resmi kayıtlar farklı model seçimleri taşıyor")
    return inventory


def _response(now, state, reasons=(), forecast=None):
    return dict(state=state, reasons=reasons, forecast=forecast, generated_at=now)


def _product_preview(product, root, inventory, now, sources):
    """Ürünün envanterdeki en son gününü kaynak görüntüyle doğrulayıp döndürür.

    `sources`, `snapshot_sha256` başına doğrulanmış görüntü ve serileri tutar;
    aynı görüntüyü paylaşan ürünler diski ve seri hesabını yeniden kullanır.
    """
    matches = [
        item for item in inventory if item[2]["product_id"] == product.product_id
    ]
    if not matches:
        return _response(now, "unavailable", (MISSING_RECORD_REASON,))
    folder, manifest, row = max(matches, key=lambda item: item[2]["anchor_day"])
    if row["product_key"] != product.product_key:
        raise ValueError("Resmi kayıt ürün kimliği uyuşmuyor")
    day = date.fromisoformat(row["anchor_day"])
    digest = manifest["snapshot_sha256"]
    if digest not in sources:
        preferred = root / "goruntuler" / folder.name.replace(RECORD_PREFIX, "veri_", 1)
        snapshot = source_snapshot(root, digest, preferred / "snapshot.json")
        sources[digest] = snapshot, build_series(snapshot)[1]
    snapshot, series = sources[digest]
    recorded_at = parse_utc(manifest["snapshot_captured_at"])
    if snapshot.captured_at != recorded_at:
        raise ValueError("Kaynak görüntü zamanı uyuşmuyor")
    source_product = next(
        (item for item in snapshot.products if item.product_id == product.product_id),
        None,
    )
    if source_product is None or source_product.product_key != product.product_key:
        raise ValueError("Kaynak görüntü ürün kimliği uyuşmuyor")
    own = next(
        item
        for item in series
        if item.source == "own" and item.product_id == product.product_id
    )
    feature = next(
        (
            item
            for item in feature_rows(own, source_product)
            if item.metadata.anchor_day == day
        ),
        None,
    )
    if (
        feature is None
        or row["anchor_at"] != feature.metadata.model_dump(mode="json")["anchor_at"]
        or row["features"] != feature.features.model_dump(mode="json")
    ):
        raise ValueError("Kayıt girdileri kaynak görüntüyle uyuşmuyor")
    missing = sum(
        own.days.get(day - timedelta(days=back), {}).get("reference_price") is None
        for back in range(14)
    )
    checked = []
    if feature.features.history_days < 30:
        checked.append(HISTORY_REASON)
    if 100 * missing > 30 * 14:
        checked.append(MISSING_REASON)
    # Eğitim aileleri model kanıtları açılmadan bilinemez; bu gerekçe kayıttan
    # alınır, diğer iki gerekçe kaynak görüntüden yeniden hesaplanır.
    recorded = [reason for reason in row["reasons"] if reason != FAMILY_REASON]
    if recorded != checked or row["missing_days_14"] != missing:
        raise ValueError("Kayıt yeterliliği kaynak görüntüyle uyuşmuyor")
    if not row["showable"]:
        return _response(now, "insufficient_data", tuple(sorted(row["reasons"])))
    choice = manifest["choice"]
    probability = row["probabilities"][choice]
    baseline = row["probabilities"]["r0"]
    anchor = own.days[day]
    return _response(
        now,
        "preview",
        forecast=dict(
            probability=probability,
            baseline_probability=baseline,
            baseline_diff=probability - baseline,
            model_name=choice,
            anchor_day=day,
            anchor_at=anchor["anchor_at"],
            reference_price_kurus=anchor["reference_price"],
            target_start=day + timedelta(days=1),
            target_end=day + timedelta(days=7),
            recorded_at=recorded_at,
            listing_count=len(anchor["scope"]),
        ),
    )


def preview_for(product, config=None, now=None):
    """Ürünün resmî kayıtlardaki en son gününü kaynak görüntüyle doğrulayıp döndürür."""
    config = config or load_config()
    now = now or utc_now()
    root = resolve_path(config.records_dir)
    if not root.is_dir():
        return _response(now, "unavailable", (MISSING_RECORD_REASON,))
    inventory = _completed_records(root, config, now)
    return _product_preview(product, root, inventory, now, {})


def preview_for_products(products, config=None, now=None):
    """Birden çok ürünün ön izlemesini tek envanter okumasıyla döndürür.

    Sonuç `product_id` anahtarlıdır ve her değer `preview_for` ile aynıdır.
    Kayıt klasörü yoksa veya hiç tamamlanmış kayıt yoksa bütün ürünler
    diske gidilmeden `unavailable` döner. Kaynak görüntü ve seriler
    `snapshot_sha256` başına bir kez okunur. Doğrulama hatası `preview_for`
    gibi fırlatılır; çağıran tarafı güvenli düşüşe karar verir.
    """
    products = tuple(products)
    config = config or load_config()
    now = now or utc_now()
    root = resolve_path(config.records_dir)
    inventory = _completed_records(root, config, now) if root.is_dir() else []
    if not inventory:
        return {
            product.product_id: _response(now, "unavailable", (MISSING_RECORD_REASON,))
            for product in products
        }
    sources = {}
    return {
        product.product_id: _product_preview(product, root, inventory, now, sources)
        for product in products
    }
