import { describe, expect, it } from "vitest";

import type { ProductSummaryItem } from "../api/types";
import {
  buildCsv,
  buildSummaryCsv,
  escapeCsvCell,
  SUMMARY_CSV_HEADERS,
  UTF8_BOM,
} from "./csv";

function makeSummaryItem(
  overrides: Partial<ProductSummaryItem> = {},
): ProductSummaryItem {
  return {
    product: {
      product_id: 1,
      product_key: "apple_iphone_16_128",
      brand: "Apple",
      model: "iPhone 16",
      storage_gb: 128,
      active: true,
    },
    state: "offer",
    run_id: 10,
    best_price: 5724900,
    previous_best_price: 5850000,
    price_change_kurus: -125100,
    price_change_pct: -2.14,
    comparable_with_previous: true,
    platform: "trendyol",
    platform_name: "Trendyol",
    seller_name: 'Medya, "Resmi" Mağaza',
    stock_status: "Stokta Var",
    checked_at: "2026-12-03T07:05:09Z",
    planned_pages: 4,
    answered_pages: 4,
    error_pages: 0,
    partial: false,
    is_stale: false,
    low_30d_price: 5600000,
    offer_url: "https://www.trendyol.com/apple/iphone-16-p-1",
    url: "https://www.trendyol.com/apple/iphone-16-p-1",
    ...overrides,
  };
}

describe("CSV yardımcıları", () => {
  it("UTF-8 BOM ekler ve virgül/tırnak içeren hücreleri RFC 4180 uyumlu kaçışlar", () => {
    const output = buildCsv(
      ["ad", "not"],
      [['iPhone, "Pro"', "Satır 1\nSatır 2"]],
    );
    expect(output.startsWith(UTF8_BOM)).toBe(true);
    expect(output).toBe(
      `${UTF8_BOM}ad,not\n"iPhone, ""Pro""","Satır 1\nSatır 2"\n`,
    );
  });

  it("Excel formül enjeksiyonuna karşı metin başlangıcını korur, negatif sayıyı bozmaz", () => {
    expect(escapeCsvCell("=SUM(A1:A5)")).toBe("'=SUM(A1:A5)");
    expect(escapeCsvCell("+cmd|' /C calc'!A0")).toBe("'+cmd|' /C calc'!A0");
    expect(escapeCsvCell("@HYPERLINK")).toBe("'@HYPERLINK");
    expect(escapeCsvCell("-125100")).toBe("-125100");
    expect(escapeCsvCell(-2.14)).toBe("-2.14");
  });

  it("17 sütunlu katalog özetini ve checked_at tabanlı bayatlığı üretir", () => {
    const item = makeSummaryItem();
    const nowFresh = Date.parse("2026-12-03T10:00:00Z");
    const freshCsv = buildSummaryCsv([item], nowFresh);
    const lines = freshCsv.slice(UTF8_BOM.length).trim().split("\n");

    expect(lines[0]).toBe(SUMMARY_CSV_HEADERS.join(","));
    expect(lines[1]).toContain("apple_iphone_16_128");
    expect(lines[1]).toContain("57249.00,5724900,-125100,-2.14,56000.00");
    expect(lines[1]).toContain('"Medya, ""Resmi"" Mağaza"');
    expect(lines[1]).toContain(",Hayır,03.12.2026 10:05:09");

    // 20 saat sonra (API'nin is_stale alanı false olsa bile) bayat işaretlenir.
    const nowStale = Date.parse("2026-12-04T03:30:00Z");
    const staleCsv = buildSummaryCsv([item], nowStale);
    expect(staleCsv).toContain(",Evet,03.12.2026 10:05:09");
  });
});
