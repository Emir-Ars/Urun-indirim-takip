import { describe, expect, it } from "vitest";

import type {
  HistoryResponse,
  ListingResponse,
  MarketResponse,
  ProductResponse,
  ProductSummaryItem,
} from "../api/types";
import {
  buildChecksCsv,
  buildComparisonCsv,
  buildCsv,
  buildHistoryCsv,
  buildMarketCsv,
  buildSummaryCsv,
  CHECKS_CSV_HEADERS,
  COMPARISON_CSV_HEADERS,
  escapeCsvCell,
  HISTORY_CSV_HEADERS,
  MARKET_CSV_HEADERS,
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

  it("geçmiş, Cimri ve sayfalar CSV çıktısını Streamlit başlıklarıyla üretir", () => {
    const historyPoint: HistoryResponse = {
      run_id: 5,
      product_id: 1,
      run_started_at: "2026-12-03T07:00:00Z",
      run_finished_at: "2026-12-03T07:30:00Z",
      planned_pages: 4,
      answered_pages: 4,
      offer_pages: 3,
      sold_out_pages: 1,
      error_pages: 0,
      best_price: 5724900,
      best_listing_id: "ty-1",
      best_checked_at: "2026-12-03T07:05:00Z",
      last_checked_at: "2026-12-03T07:05:00Z",
      previous_run_id: 4,
      previous_best_price: 5800000,
      hours_since_previous: 12,
      comparable_with_previous: true,
      planned_listing_ids: ["ty-1"],
      partial: false,
      unchecked_pages: 0,
    };
    const historyCsv = buildHistoryCsv([historyPoint]);
    expect(historyCsv.slice(UTF8_BOM.length).split("\n")[0]).toBe(
      HISTORY_CSV_HEADERS.join(","),
    );
    expect(historyCsv).toContain("5,03.12.2026 10:00:00,57249.00,5724900");

    const marketPoint: MarketResponse = {
      day: "2026-11-15",
      price_kurus: 5400000,
      source: "cimri",
      source_product_id: "999",
      source_url: "https://www.cimri.com/p-999",
      captured_at: "2026-12-01T07:00:00Z",
    };
    const marketCsv = buildMarketCsv([marketPoint]);
    expect(marketCsv.slice(UTF8_BOM.length).split("\n")[0]).toBe(
      MARKET_CSV_HEADERS.join(","),
    );
    expect(marketCsv).toContain("2026-11-15,54000.00,5400000,cimri,999");

    const check: ListingResponse = {
      run_id: 5,
      listing_id: "ty-1",
      product_id: 1,
      platform: "trendyol",
      platform_name: "Trendyol",
      platform_active: true,
      url: "https://www.trendyol.com/p-1",
      offer_url: "https://www.trendyol.com/p-1",
      color: "Siyah",
      listing_active: true,
      checked_at: "2026-12-03T07:05:00Z",
      outcome: "offer",
      current_price: 5724900,
      original_price: 5900000,
      seller_name: "Yetkili",
      seller_rating: 9.8,
      seller_rating_scale: 10,
      stock_status: "Stokta Var",
      error_code: null,
    };
    const checksCsv = buildChecksCsv([check]);
    expect(checksCsv.slice(UTF8_BOM.length).split("\n")[0]).toBe(
      CHECKS_CSV_HEADERS.join(","),
    );
    expect(checksCsv).toContain("Trendyol,ty-1,Siyah,Teklif,57249.00,59000.00");
  });

  it("karşılaştırma CSV çıktısını Streamlit başlıklarıyla üretir", () => {
    const snap: ProductResponse = {
      product: {
        product_id: 1,
        product_key: "apple_iphone_16_128",
        brand: "Apple",
        model: "iPhone 16",
        storage_gb: 128,
        active: true,
      },
      state: "offer",
      current: null,
      checks: [],
      best_offer: {
        run_id: 10,
        listing_id: "ty-1",
        product_id: 1,
        platform: "trendyol",
        platform_name: "Trendyol",
        platform_active: true,
        url: "https://www.trendyol.com/p-1",
        offer_url: "https://www.trendyol.com/p-1",
        color: "Siyah",
        listing_active: true,
        checked_at: "2026-12-03T07:05:00Z",
        outcome: "offer",
        current_price: 5724900,
        original_price: null,
        seller_name: "Resmi",
        seller_rating: 9.8,
        seller_rating_scale: 10,
        stock_status: "Stokta Var",
        error_code: null,
      },
      last_successful_offer: null,
      history: [],
      cimri_history: [],
      statistics: {
        source_run_id: 10,
        scope_started_at: null,
        scope_ended_at: null,
        scope_runs: 10,
        planned_listing_ids: ["ty-1"],
        low_30d: {
          value: 5600000,
          reasons: [],
          period_started_at: null,
          period_ended_at: null,
          observations: 10,
        },
        high_in_scope: {
          value: 5900000,
          reasons: [],
          period_started_at: null,
          period_ended_at: null,
          observations: 10,
        },
        volatility_30d: {
          value: 2.45,
          reasons: [],
          period_started_at: null,
          period_ended_at: null,
          observations: 10,
          transitions: 15,
          days: 10,
        },
      },
      generated_at: "2026-12-03T08:00:00Z",
      currency: "TRY",
      price_age_seconds: 120,
      is_stale: false,
    };

    const csv = buildComparisonCsv([snap]);
    const lines = csv.slice(UTF8_BOM.length).trim().split("\n");
    expect(lines[0]).toBe(COMPARISON_CSV_HEADERS.join(","));
    expect(lines[1]).toBe(
      "apple_iphone_16_128,Apple iPhone 16 128 GB,Teklif,57249.00,Trendyol,56000.00,59000.00,2.45",
    );
  });
});
