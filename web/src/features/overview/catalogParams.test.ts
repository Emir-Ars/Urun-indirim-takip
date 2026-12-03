import { describe, expect, it } from "vitest";

import {
  countActiveFilters,
  DEFAULT_CATALOG_FILTERS,
  isPriceRangeInvalid,
  parseCatalogParams,
  toSearchParams,
  toSummaryQuery,
} from "./catalogParams";

describe("catalogParams", () => {
  it("URL parametrelerini güvenli ayrıştırır ve geçersiz değerleri eler", () => {
    const parsed = parseCatalogParams(
      new URLSearchParams(
        "q=Pro&brand=Apple&storage_gb=256&state=offer&platform=TRENDYOL&min_price=50000&max_price=90000&sort=price_asc&view=cards",
      ),
    );
    expect(parsed).toEqual({
      q: "Pro",
      brand: "Apple",
      storageGb: 256,
      state: "offer",
      platform: "trendyol",
      minPriceTl: 50000,
      maxPriceTl: 90000,
      sort: "price_asc",
      view: "cards",
    });

    const noisy = parseCatalogParams(
      new URLSearchParams(
        "storage_gb=-5&state=bilinmeyen&platform=amazon&min_price=abc&sort=hizli&view=grid",
      ),
    );
    expect(noisy).toEqual(DEFAULT_CATALOG_FILTERS);
  });

  it("TL fiyat filtrelerini API sorgusunda kuruşa çevirir", () => {
    const filters = {
      ...DEFAULT_CATALOG_FILTERS,
      brand: "Samsung",
      minPriceTl: 40000,
      maxPriceTl: 75000,
      sort: "drop_pct" as const,
    };
    expect(isPriceRangeInvalid(filters)).toBe(false);
    expect(toSummaryQuery(filters)).toEqual({
      brand: "Samsung",
      min_price: 4000000,
      max_price: 7500000,
      sort: "drop_pct",
    });
    expect(countActiveFilters(filters)).toBe(4);
  });

  it("min_price > max_price aralığını geçersiz sayar ve API sorgusundan çıkarır", () => {
    const invalid = {
      ...DEFAULT_CATALOG_FILTERS,
      minPriceTl: 80000,
      maxPriceTl: 50000,
    };
    expect(isPriceRangeInvalid(invalid)).toBe(true);
    expect(toSummaryQuery(invalid)).toEqual({});
  });

  it("varsayılan tablo görünümünü URL'ye yazmaz, yalnız aktif değerleri korur", () => {
    const params = toSearchParams({
      ...DEFAULT_CATALOG_FILTERS,
      brand: "Apple",
      sort: "price_asc",
    });
    expect(params.toString()).toBe("brand=Apple&sort=price_asc");
  });
});
