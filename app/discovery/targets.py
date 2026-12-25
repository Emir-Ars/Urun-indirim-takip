"""Keşif hedefleri: istenen telefonu config/discovery.json hedefiyle eşler ve ekler."""

import json
from pathlib import Path
import re
import unicodedata

from pydantic import ValidationError

from app.contracts import DiscoveryConfig, DiscoveryTarget
from app.discovery.service import write_atomic
from app.scraper.parsing import excluded_term, matches_model


class TargetConflict(ValueError):
    """İstenen telefon mevcut hedeflerle çelişiyor; mesaj kullanıcıya gösterilir."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.casefold().replace("ı", "i"))
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "_", plain).strip("_")


def _model_name(brand: str, model: str) -> str:
    """Kimlik kuralının ayırt edebildiği model adı.

    Kural, aranan adda "+" işaretini görmez ve "S25+" için düz S25 sayfalarını
    kabul ederdi; "S25 Plus" yazımında düz S25 reddedilir.
    """
    model = " ".join(model.replace("+", " Plus ").split())
    if model.casefold().startswith(f"{brand.casefold()} "):
        model = model[len(brand) :].strip()
    return model


def same_phone(item, brand: str, model: str) -> bool:
    """Katalogdaki tekillik kuralı gibi marka ve modeli harf duyarsız karşılaştırır."""
    return (item.brand.casefold(), item.model.casefold()) == (
        brand.casefold(),
        model.casefold(),
    )


def _network(item) -> str | None:
    if getattr(item, "network", None):
        return item.network
    if excluded_term([item.model], ["5G"]):
        return "5G"
    return "4G" if "5G" in getattr(item, "exclude_terms", ()) else None


def _similar_phone(wanted: DiscoveryTarget, items):
    """Adı farklı olsa da aynı sayfaları sahiplenecek telefon (ör. S25, Galaxy S25)."""
    for item in items:
        if item.brand.casefold() != wanted.brand.casefold():
            continue
        networks = {_network(item), _network(wanted)}
        if networks == {"4G", "5G"}:
            continue
        if matches_model(item.model, wanted.model) or matches_model(
            wanted.model, item.model
        ):
            return item
    return None


def plan_target(
    config: DiscoveryConfig,
    *,
    brand: str,
    model: str,
    network: str | None = None,
    exclude_terms=(),
    storages_gb=(),
    products=(),
) -> tuple[DiscoveryTarget, bool]:
    """Telefonun hedefini döndürür; ikinci değer hedefin yeni olup olmadığıdır.

    `storages_gb` yalnız yeni hedefe yazılır; var olanın sınırı `allow_storage` ile
    genişler.
    """
    # Ürün adı kataloğa hedefteki yazımla girer: "samsung" ikinci bir marka olmasın.
    brands = {
        item.brand.casefold(): item.brand for item in (*products, *config.targets)
    }
    brand = brands.get(brand.casefold(), brand)
    model = _model_name(brand, model)
    for target in config.targets:
        if not same_phone(target, brand, model):
            continue
        known = _network(target)
        if network and known and network != known:
            # 4G telefonların başlığı "4G" yazmaz; o ad hiçbir sayfayla eşleşmezdi.
            advice = (
                '5G sürümünü model adına "5G" yazarak ekleyin.'
                if network == "5G"
                else "4G sürümü otomatik eklenemez."
            )
            raise TargetConflict(
                "network_conflict",
                f"{target.brand} {target.model} adı {known} sürümü için "
                f"kullanılıyor; {advice}",
            )
        if not target.active:
            raise TargetConflict(
                "target_inactive",
                f"{target.brand} {target.model} keşif ayarlarında kapatılmış; "
                "önce config/discovery.json içinde açılmalı.",
            )
        return target, False
    key = _slug(f"{brand} {model}")
    suffix = f"_{network.lower()}" if network else ""
    if not key.endswith(suffix):
        key += suffix
    if any(target.key == key for target in config.targets):
        raise TargetConflict(
            "target_key_taken",
            f"{brand} {model} için gereken {key} anahtarı başka bir telefonda.",
        )
    try:
        target = DiscoveryTarget(
            key=key,
            brand=brand,
            model=model,
            network=network,
            exclude_terms=list(exclude_terms),
            storages_gb=list(storages_gb),
        )
    except ValidationError as exc:
        raise TargetConflict(
            "invalid_target", f"{brand} {model} için geçerli bir anahtar üretilemedi."
        ) from exc
    # Hedefi olan ürünün ağını hedef bilir; ürün yalnız hedefi yoksa karşılaştırılır.
    others = [
        product
        for product in products
        if not same_phone(product, brand, model)
        and not any(same_phone(t, product.brand, product.model) for t in config.targets)
    ]
    similar = _similar_phone(target, [*config.targets, *others])
    if similar is not None:
        raise TargetConflict(
            "similar_phone",
            f"{brand} {model}, takip edilen {similar.brand} {similar.model} ile "
            "karışıyor; tam model adını, gerekirse ağını (4G/5G) seçerek yazın.",
        )
    return target, True


def allow_storage(target: DiscoveryTarget, storage_gb: int) -> DiscoveryTarget:
    """Hedefin depolama sınırını istenen depolamayı kapsayacak şekilde genişletir.

    Sınırsız hedef zaten her depolamayı alır; sınır eklemek onu daraltırdı.
    """
    if not target.storages_gb or storage_gb in target.storages_gb:
        return target
    return target.model_copy(
        update={"storages_gb": sorted([*target.storages_gb, storage_gb])}
    )


def _with_target(raw: bytes, target: DiscoveryTarget) -> bytes:
    """Yeni hedefi ekler; hedef dosyadaysa yalnız depolama sınırını değiştirir."""
    data = json.loads(raw.decode("utf-8-sig"))
    saved = next((item for item in data["targets"] if item["key"] == target.key), None)
    if saved is not None:
        saved["storages_gb"] = target.storages_gb
    else:
        entry = {"key": target.key, "brand": target.brand, "model": target.model}
        if target.network:
            entry["network"] = target.network
        if target.exclude_terms:
            entry["exclude_terms"] = target.exclude_terms
        if target.storages_gb:
            entry["storages_gb"] = target.storages_gb
        data["targets"].append({**entry, "active": True})
    text = json.dumps(data, ensure_ascii=False, indent=4) + "\n"
    # Kısa metin ve sayı listeleri dosyada tek satırdır; değişiklik Git'te yalnız
    # ilgili hedefi göstersin.
    item = r'(?:"(?:[^"\\]|\\.)*"|\d+)'
    text = re.sub(
        rf"\[\n\s+({item}(?:,\n\s+{item})*)\n\s+\]",
        lambda match: "[" + re.sub(r",\n\s+", ", ", match[1]) + "]",
        text,
    )
    DiscoveryConfig.model_validate_json(text)
    return text.encode("utf-8")


def write_trial_config(config_path: Path, trial_path: Path, target) -> None:
    """Hedefin denendiği ayar kopyasını yazar; asıl dosya değişmez."""
    write_atomic(trial_path, _with_target(config_path.read_bytes(), target))


def add_target(config_path: Path, target: DiscoveryTarget) -> bool:
    """Hedefi asıl ayara ekler; zaten varsa dokunmaz.

    Çağıran `scrape_lock` tutar: süren keşif, ayarın tarama sırasında değiştiğini
    görürse sonucunu yazmaz.
    """
    raw = config_path.read_bytes()
    config = DiscoveryConfig.model_validate_json(raw.decode("utf-8-sig"))
    if any(item.key == target.key for item in config.targets):
        return False
    write_atomic(config_path, _with_target(raw, target))
    return True


def widen_target(config_path: Path, target: DiscoveryTarget, storage_gb: int) -> bool:
    """Asıl ayardaki hedefin sınırına depolamayı ekler; zaten kapsıyorsa dokunmaz.

    `add_target` gibi `scrape_lock` altında çağrılır. Sınır dosyanın güncel hâlinden
    genişletilir. Hedefin kimlik kuralı aramadan sonra değiştiyse bulunan sayfalar
    eski kuralla seçilmiştir; hiçbir şey yazılmaz.
    """
    raw = config_path.read_bytes()
    config = DiscoveryConfig.model_validate_json(raw.decode("utf-8-sig"))
    saved = next((item for item in config.targets if item.key == target.key), None)
    if saved is None or _without_limit(saved) != _without_limit(target):
        raise TargetConflict(
            "target_changed", f"{target.key} hedefi arama sırasında değişti."
        )
    widened = allow_storage(saved, storage_gb)
    if widened == saved:
        return False
    write_atomic(config_path, _with_target(raw, widened))
    return True


def _without_limit(target: DiscoveryTarget) -> DiscoveryTarget:
    return target.model_copy(update={"storages_gb": []})
