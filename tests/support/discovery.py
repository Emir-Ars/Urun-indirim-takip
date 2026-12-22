"""Keşif testlerinin ortak örnek dosyaları, sabit katalog ve hedefleri."""

import json
from html import escape
from pathlib import Path

from app.contracts import (
    DiscoveryCandidate,
    DiscoveryEvidence,
    DiscoveryFact,
    DiscoveryResult,
    DiscoveryTarget,
    utc_now,
)
from app.discovery.acceptance import decide
from app.discovery.base import BaseDiscovery

FIXTURES = Path(__file__).parents[1] / "fixtures" / "discovery"
# Gerçek katalog keşifle değişir; testler 25 Eylül 2026 tarihli sabit kopyayı okur.
CATALOG = FIXTURES / "catalog.json"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def acceptance_sample(product_id):
    return next(
        sample
        for sample in fixture("acceptance_examples.json")
        if sample["evidence"]["platform_product_id"] == product_id
    )


def page_html(page, platform):
    scripts = [
        f'<script type="application/ld+json">{json.dumps(p)}</script>'
        for p in page["jsonld"]
    ]
    if platform == "trendyol":
        state = {"product": page["product"]}
        scripts.append(
            f"<script>window['__envoy__SHARED_PROPS'] = {json.dumps(state)};</script>"
        )
    else:
        state = {
            "productState": {"product": page["details"][0] if page["details"] else {}},
            "recommendations": page["details"][1:],
            "allVariantCombinations": page["variants"],
        }
        scripts.append(f'<script type="application/json">{json.dumps(state)}</script>')
        scripts.append(f'<h1>{escape(page["heading"])}</h1>')
    return "\n".join(scripts)


def target(model="iPhone 16"):
    return DiscoveryTarget(key="apple_iphone_16", brand="Apple", model=model)


def network_target():
    return DiscoveryTarget(
        key="xiaomi_redmi_note_14_pro_4g",
        brand="Xiaomi",
        model="Redmi Note 14 Pro",
        network="4G",
        exclude_terms=["5G"],
    )


def conflict_candidates():
    """Katalogda 128 GB'a bağlı Trendyol sayfası 512 GB görünür; HB adayı geçerlidir.

    HB SKU'su bilerek sahtedir: gerçek katalog büyüdükçe test yeni aday olarak kalır.
    """
    conflicting = DiscoveryCandidate(
        target_key="apple_iphone_15",
        platform="trendyol",
        platform_product_id="762254881",
        url="https://www.trendyol.com/apple/iphone-15-128-gb-mavi-p-762254881",
        brand="Apple",
        model="iPhone 15",
        storage_gb=512,
        color="Mavi",
    )
    valid = conflicting.model_copy(
        update={
            "platform": "hepsiburada",
            "platform_product_id": "HBCV0000TEST01",
            "url": (
                "https://www.hepsiburada.com/"
                "apple-iphone-15-test-128gb-p-HBCV0000TEST01"
            ),
            "storage_gb": 128,
            "color": "Siyah",
        }
    )
    return conflicting, valid


def fixed_adapter(platform, found, networks=None, titles=None):
    """Ağa çıkmayan keşif adaptörü: verilen adayları tam tarama olarak döndürür.

    Sayfa kimliğine göre `networks` "Mobil Bağlantı Hızı" değeri, `titles` başlıktır.
    """

    class Fixed(BaseDiscovery):
        hosts = ["www.example.com"]

        def discover(self):
            decisions = []
            for candidate in found:
                facts = {
                    "source_id": candidate.platform_product_id,
                    "name": (titles or {}).get(
                        candidate.platform_product_id,
                        f"{candidate.brand} {candidate.model} "
                        f"{candidate.storage_gb} GB",
                    ),
                    "brand": candidate.brand,
                    "category": "Cep Telefonu",
                    "color": candidate.color,
                    "condition": "https://schema.org/NewCondition",
                }
                if network := (networks or {}).get(candidate.platform_product_id):
                    facts["network"] = network
                evidence = DiscoveryEvidence(
                    platform=platform,
                    platform_product_id=candidate.platform_product_id,
                    url=candidate.url,
                    captured_at=utc_now(),
                    html_sha256="0" * 64,
                    facts=[
                        DiscoveryFact(
                            field=key,
                            value=value,
                            owner_id=candidate.platform_product_id,
                            source="synthetic_test",
                        )
                        for key, value in facts.items()
                    ],
                )
                decisions.append(decide(evidence, self.target))
            return DiscoveryResult(
                platform=platform,
                target_key=self.target.key,
                candidates=found,
                decisions=decisions,
                complete=True,
            )

    Fixed.platform = platform
    return Fixed
