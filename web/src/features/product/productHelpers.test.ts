import { describe, expect, it } from "vitest";

import type { ListingResponse, Product } from "../../api/types";
import {
  buildPlatformSummaries,
  describeOfferLink,
  filterProductsByQuery,
  getSafeMarketplaceUrl,
  OFFER_LINK_NOTE,
  sortListingChecks,
} from "./productHelpers";

function makeListing(
  overrides: Partial<ListingResponse> = {},
): ListingResponse {
  return {
    run_id: 10,
    listing_id: "ty-1",
    product_id: 1,
    platform: "trendyol",
    platform_name: "Trendyol",
    platform_active: true,
    url: "https://www.trendyol.com/apple/iphone-16-p-1",
    offer_url: "https://www.trendyol.com/apple/iphone-16-p-1",
    color: "Siyah",
    listing_active: true,
    checked_at: "2026-12-03T07:05:00Z",
    outcome: "offer",
    current_price: 5700000,
    original_price: 5900000,
    seller_name: "Mağaza A",
    seller_rating: 9.7,
    seller_rating_scale: 10,
    stock_status: "Stokta Var",
    error_code: null,
    ...overrides,
  };
}

describe("describeOfferLink", () => {
  it("satıcıya özel adreste ölçülen satıcıyı ve İstanbul saatini söyler", () => {
    const text = describeOfferLink(
      makeListing({
        seller_name: "CEP FIRSAT",
        checked_at: "2026-12-04T07:01:03Z",
        offer_url:
          "https://www.hepsiburada.com/x-p-HBCV00004X9ZCH?magaza=CEP+FIRSAT",
      }),
    );
    expect(text).toBe(
      `Ölçülen satıcı: CEP FIRSAT · 04.12.2026 10:01 (İstanbul). ${OFFER_LINK_NOTE}`,
    );
  });

  it("satıcı adresi yoksa ürün sayfasının varsayılan satıcıyı açtığını söyler", () => {
    for (const overrides of [
      { offer_url: null },
      { seller_name: null, outcome: "sold_out" as const },
    ]) {
      expect(describeOfferLink(makeListing(overrides))).toBe(
        "Pazaryeri ürün sayfası açılır; o anki varsayılan satıcı görünür.",
      );
    }
  });
});

describe("productHelpers", () => {
  it("yalnız güvenilir Trendyol ve Hepsiburada HTTPS adreslerine izin verir", () => {
    expect(
      getSafeMarketplaceUrl("https://www.trendyol.com/apple/iphone-16-p-1"),
    ).toBe("https://www.trendyol.com/apple/iphone-16-p-1");
    expect(
      getSafeMarketplaceUrl("https://www.hepsiburada.com/iphone-16-p-2"),
    ).toBe("https://www.hepsiburada.com/iphone-16-p-2");
    expect(getSafeMarketplaceUrl("javascript:alert(1)")).toBeNull();
    expect(getSafeMarketplaceUrl("http://www.trendyol.com/p-1")).toBeNull();
    expect(getSafeMarketplaceUrl("https://evil.example.com/p-1")).toBeNull();
  });

  it("platform özetlerini en ucuz teklife göre sıralar ve fark hesaplar", () => {
    const checks: ListingResponse[] = [
      makeListing({
        listing_id: "hb-1",
        platform: "hepsiburada",
        platform_name: "Hepsiburada",
        current_price: 5814000,
        url: "https://www.hepsiburada.com/p-1",
        offer_url: "https://www.hepsiburada.com/p-1",
      }),
      makeListing({ listing_id: "ty-1", current_price: 5700000 }),
      makeListing({
        listing_id: "ty-2",
        outcome: "sold_out",
        current_price: null,
      }),
    ];

    const summaries = buildPlatformSummaries(checks, 5700000);
    expect(summaries).toHaveLength(2);
    expect(summaries[0]?.platform).toBe("trendyol");
    expect(summaries[0]?.diffFromOverallKurus).toBe(0);
    expect(summaries[0]?.soldOutPages).toBe(1);
    expect(summaries[1]?.platform).toBe("hepsiburada");
    expect(summaries[1]?.diffFromOverallKurus).toBe(114000);
    expect(summaries[1]?.diffFromOverallPct).toBeCloseTo(2.0, 2);
  });

  it("sayfa sonuçlarını teklif (ucuz önce) → tükendi → hata sırasıyla sıralar", () => {
    const ordered = sortListingChecks([
      makeListing({ listing_id: "err", outcome: "error", current_price: null }),
      makeListing({
        listing_id: "exp",
        outcome: "offer",
        current_price: 6000000,
      }),
      makeListing({
        listing_id: "so",
        outcome: "sold_out",
        current_price: null,
      }),
      makeListing({
        listing_id: "cheap",
        outcome: "offer",
        current_price: 5500000,
      }),
    ]);

    expect(ordered.map((item) => item.listing_id)).toEqual([
      "cheap",
      "exp",
      "so",
      "err",
    ]);
  });

  it("Türkçe I/İ/ı duyarsız çok kelimeli ürün araması yapar", () => {
    const products: Product[] = [
      {
        product_id: 1,
        product_key: "apple_iphone_16_pro_256",
        brand: "Apple",
        model: "iPhone 16 Pro",
        storage_gb: 256,
        active: true,
      },
      {
        product_id: 2,
        product_key: "xiaomi_redmi_note_14_128",
        brand: "Xiaomi",
        model: "Redmi Note 14",
        storage_gb: 128,
        active: true,
      },
    ];

    expect(filterProductsByQuery(products, "İPHONE 256")).toHaveLength(1);
    expect(filterProductsByQuery(products, "redmı 14")).toHaveLength(1);
    expect(filterProductsByQuery(products, "yokboyle")).toHaveLength(0);
  });
});
