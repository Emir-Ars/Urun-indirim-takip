"""Kesin değerlendirme öncesi gölge kayıtlarının salt okunur ön izlemesi.

Resmî gösterim kapısını (`shadow_display.prediction_for`) açmaz; yalnız
tamamlanmış resmî kayıtları kaynak görüntüyle doğrulayıp okur. İstek sırasında
model, pickle veya sayısal kütüphane yüklenmez.

Envanter, ürün ön izlemeleri ve kaynak görüntüler süreç belleğinde önbelleğe
alınır. Anahtarlar dosya adı, boyutu ve `st_mtime_ns` bilgisini taşıdığından
kayıt ya da görüntü eklendiğinde, silindiğinde veya değiştiğinde önbellek
kendiliğinden geçersizleşir. Doğrulama hatası veren durumlar önbelleğe alınmaz.
"""

import copy
import json
import re
import threading
from collections import OrderedDict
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

_SNAPSHOT_CACHE_LIMIT = 32
_ENVELOPE_CACHE_LIMIT = 256
_PREVIEW_CACHE_LIMIT = 4

# Tek kilit bütün önbellek okuma ve yazmalarını korur. Eşzamanlı istekler aynı
# ağır okumayı ayrı ayrı yapmaz; ilki doldurur, sonrakiler bellekten döner.
_LOCK = threading.Lock()
# (yol, boyut, mtime_ns, sha256) -> (görüntü, seriler)
_SNAPSHOT_CACHE = OrderedDict()
# (yol, boyut, mtime_ns) -> görüntü zarfındaki sha256 (zarf sözlük değilse None)
_ENVELOPE_CACHE = OrderedDict()
# (kök, ayar anahtarı, klasör imzası) -> envanter ve ürün ön izlemeleri
_PREVIEW_CACHE = OrderedDict()


def clear_cache():
    """Bütün ön izleme önbelleklerini boşaltır (test ve bakım için)."""
    with _LOCK:
        _SNAPSHOT_CACHE.clear()
        _ENVELOPE_CACHE.clear()
        _PREVIEW_CACHE.clear()


def _remember(cache, key, value, limit):
    cache[key] = value
    cache.move_to_end(key)
    while len(cache) > limit:
        cache.popitem(last=False)


def _file_key(path):
    """Dosyanın (yol, boyut, mtime_ns) imzası; dosya yoksa None."""
    try:
        stat = path.stat()
    except FileNotFoundError:
        return None
    return str(path), stat.st_size, stat.st_mtime_ns


def _dir_signature(root):
    """Kayıt klasörleri ve kaynak görüntülerin sıralı dosya imzası."""
    folders = []
    for folder in sorted(root.glob(f"{RECORD_PREFIX}*")):
        if not folder.is_dir():
            continue
        files = []
        for path in sorted(folder.iterdir()):
            try:
                stat = path.stat()
            except FileNotFoundError:
                continue
            files.append((path.name, stat.st_size, stat.st_mtime_ns))
        folders.append((folder.name, tuple(files)))
    snapshots = []
    for path in sorted((root / "goruntuler").glob("*/snapshot.json")):
        try:
            stat = path.stat()
        except FileNotFoundError:
            continue
        snapshots.append(
            (path.relative_to(root).as_posix(), stat.st_size, stat.st_mtime_ns)
        )
    return tuple(folders), tuple(snapshots)


def _cache_key(root, config):
    config_key = (
        config.model_manifest_sha256,
        config.start_day.isoformat(),
        str(config.records_dir),
    )
    return str(root.resolve()), config_key, _dir_signature(root)


def _envelope_digest(file_key, path):
    """Görüntü zarfındaki sha256'yı (yol, boyut, mtime_ns) başına bir kez okur."""
    if file_key in _ENVELOPE_CACHE:
        _ENVELOPE_CACHE.move_to_end(file_key)
        return _ENVELOPE_CACHE[file_key]
    envelope = json.loads(path.read_bytes())
    digest = envelope.get("sha256") if isinstance(envelope, dict) else None
    _remember(_ENVELOPE_CACHE, file_key, digest, _ENVELOPE_CACHE_LIMIT)
    return digest


def _locate_snapshot(root, digest, preferred):
    """`source_snapshot` ile aynı sırada SHA'sı eşleşen ilk dosyanın imzası."""
    candidates = [preferred]
    candidates.extend(sorted((root / "goruntuler").glob("*/snapshot.json")))
    seen = set()
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        file_key = _file_key(path)
        if file_key is None:
            continue
        if _envelope_digest(file_key, path) == digest:
            return path, file_key
    return None, None


def _cached_source(root, digest, preferred):
    """Kaynak görüntü ve serilerini dosya imzası değişmedikçe bir kez okur.

    Dosya bulunamaz ya da zarfı okunamazsa önbellek atlanır ve hatayı
    `source_snapshot` kendisi verir; yalnız başarılı okumalar saklanır.
    """
    try:
        path, file_key = _locate_snapshot(root, digest, preferred)
    except (OSError, ValueError):
        path = file_key = None
    if file_key is not None:
        key = (*file_key, digest)
        if key in _SNAPSHOT_CACHE:
            _SNAPSHOT_CACHE.move_to_end(key)
            return _SNAPSHOT_CACHE[key]
    snapshot = source_snapshot(root, digest, preferred if path is None else path)
    value = snapshot, build_series(snapshot)[1]
    # Okuma sırasında dosya değiştiyse eski imzayla saklanmaz.
    if file_key is not None and _file_key(path) == file_key:
        _remember(_SNAPSHOT_CACHE, (*file_key, digest), value, _SNAPSHOT_CACHE_LIMIT)
    return value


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
        sources[digest] = _cached_source(root, digest, preferred / "snapshot.json")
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


def _inventory_entry(root, config, now):
    """Doğrulanmış envanteri önbellekten ya da diskten döndürür.

    Gelecek tarihli kayıt denetimi önbellekten dönerken de güncel `now` ile
    yapılır. Doğrulama hatası fırlatan durumlar saklanmaz.
    """
    key = _cache_key(root, config)
    entry = _PREVIEW_CACHE.get(key)
    if entry is None:
        inventory = _completed_records(root, config, now)
        latest = max(
            (
                parse_utc(manifest["snapshot_captured_at"])
                for _, manifest, _ in inventory
            ),
            default=None,
        )
        entry = dict(inventory=inventory, latest=latest, sources={}, previews={})
        _remember(_PREVIEW_CACHE, key, entry, _PREVIEW_CACHE_LIMIT)
    else:
        _PREVIEW_CACHE.move_to_end(key)
        if entry["latest"] is not None and entry["latest"] > now:
            raise ValueError("Resmi kaydın model veya zaman bilgisi uyuşmuyor")
    return entry


def _cached_preview(product, root, entry, now):
    """Ürün ön izlemesini önbellekten taze bir kopya olarak döndürür."""
    key = product.product_id, product.product_key
    if key not in entry["previews"]:
        result = _product_preview(
            product, root, entry["inventory"], now, entry["sources"]
        )
        result.pop("generated_at")
        entry["previews"][key] = result
    return dict(copy.deepcopy(entry["previews"][key]), generated_at=now)


def preview_for(product, config=None, now=None):
    """Ürünün resmî kayıtlardaki en son gününü kaynak görüntüyle doğrulayıp döndürür."""
    config = config or load_config()
    now = now or utc_now()
    root = resolve_path(config.records_dir)
    if not root.is_dir():
        return _response(now, "unavailable", (MISSING_RECORD_REASON,))
    with _LOCK:
        entry = _inventory_entry(root, config, now)
        return _cached_preview(product, root, entry, now)


def preview_for_products(products, config=None, now=None):
    """Birden çok ürünün ön izlemesini tek envanter okumasıyla döndürür.

    Sonuç `product_id` anahtarlıdır ve her değer `preview_for` ile aynıdır.
    Kayıt klasörü yoksa veya hiç tamamlanmış kayıt yoksa bütün ürünler
    diske gidilmeden `unavailable` döner. Kaynak görüntü ve seriler dosya
    imzası değişmedikçe bir kez okunur. Doğrulama hatası `preview_for`
    gibi fırlatılır; çağıran tarafı güvenli düşüşe karar verir.
    """
    products = tuple(products)
    config = config or load_config()
    now = now or utc_now()
    root = resolve_path(config.records_dir)
    if not root.is_dir():
        return {
            product.product_id: _response(now, "unavailable", (MISSING_RECORD_REASON,))
            for product in products
        }
    with _LOCK:
        entry = _inventory_entry(root, config, now)
        if not entry["inventory"]:
            return {
                product.product_id: _response(
                    now, "unavailable", (MISSING_RECORD_REASON,)
                )
                for product in products
            }
        return {
            product.product_id: _cached_preview(product, root, entry, now)
            for product in products
        }
