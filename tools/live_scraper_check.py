"""Katalogdaki canlı scraper sonuçlarını hiçbir yere yazmadan ekrana basar."""

import argparse
import json
import sys

from app.collection.service import format_try, plan_listings
from app.console import utf8_output
from app.contracts import Catalog
from app.scrape_lock import ScrapeBusy, scrape_lock
from app.scraper.factory import create_scraper
from app.scraper.http import FetchError
from app.settings import Settings


def with_price_display(values: dict) -> dict:
    result = dict(values)
    for field in ("current_price", "original_price"):
        value = result.get(field)
        # JSON'da fiyatsız alan null kalır (turun ekran çıktısındaki "-" değil).
        result[f"{field}_display"] = None if value is None else format_try(value)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "prefix", nargs="?", default="", help="Yalnızca bu product_key ön eki"
    )
    parser.add_argument("--listing-id", help="Etkin bir sayfanın tam kimliği")
    parser.add_argument("--list", action="store_true", help="Siteye gitmeden listele")
    args = parser.parse_args(argv)
    utf8_output()
    try:
        if args.list:
            return check(args.prefix, args.listing_id, list_only=True)
        # Fiyat turu veya başka bir tarama sürerken siteye gidilmesin.
        with scrape_lock():
            return check(args.prefix, args.listing_id)
    except ScrapeBusy as exc:
        # Diğer tarama komutlarıyla aynı kod: hata değil, sıra meselesi.
        print(f"Başlatılmadı: {exc}", file=sys.stderr)
        return 3
    except (OSError, ValueError) as exc:
        print(f"Katalog veya ayarlar okunamadı: {exc}", file=sys.stderr)
        return 1


def check(prefix: str, listing_id=None, *, list_only=False) -> int:
    settings = Settings()
    catalog = Catalog.model_validate_json(
        settings.catalog_path.read_text(encoding="utf-8-sig")
    )
    platforms = {platform.key: platform for platform in catalog.platforms}
    listings = plan_listings(catalog, prefix)
    if listing_id is not None:
        listings = [item for item in listings if item.listing_id == listing_id]
    if not listings:
        print("Eşleşen etkin sayfa bulunamadı.", file=sys.stderr)
        return 2
    if list_only:
        for item in listings:
            print(f"{item.listing_id}\t{item.product_id}\t{item.url}")
        return 0
    runtime = settings.runtime()
    observations = []
    platform_results = []
    errors = []

    # Fiyat turuyla aynı sayfa seçimi: etkin sayfa + ürün + platform, ön ek.
    for listing in listings:
        platform = platforms[listing.platform]
        scraper = None
        try:
            scraper = create_scraper(platform.key, platform.hosts, runtime)
            observation = scraper.fetch(listing)
            observations.append(observation)
            offers = sorted(
                getattr(scraper, "_last_offers", []),
                key=lambda offer: (
                    offer.get("current_price") is None,
                    offer.get("current_price") or 0,
                    offer.get("seller_name") or "",
                ),
            )
            platform_results.append(
                {
                    "platform": platform.name,
                    "product_id": listing.product_id,
                    "listing_id": listing.listing_id,
                    "production_result": with_price_display(
                        observation.model_dump(mode="json")
                    ),
                    "offer_count": len(offers),
                    "all_offers": [with_price_display(offer) for offer in offers],
                }
            )
        except (FetchError, ValueError) as exc:
            errors.append({"listing_id": listing.listing_id, "error": str(exc)})
        finally:
            if scraper is not None:
                scraper.close()

    winners = {}
    for item in observations:
        if item.current_price is None:
            continue
        previous = winners.get(item.product_id)
        if previous is None or item.current_price < previous.current_price:
            winners[item.product_id] = item
    result = {
        "checked_listings": len(observations),
        "money_unit": "kurus",
        "platform_results": platform_results,
        "errors": errors,
        "best_offers_by_product": {
            str(product_id): with_price_display(item.model_dump(mode="json"))
            for product_id, item in winners.items()
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
