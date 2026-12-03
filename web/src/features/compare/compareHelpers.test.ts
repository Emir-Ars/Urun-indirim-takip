import { describe, expect, it } from "vitest";

import type { HistoryResponse, ProductResponse } from "../../api/types";
import {
  buildComparisonSeries,
  findCheapestOffer,
  parseCompareKeysParam,
} from "./compareHelpers";

function makeHistory(
  overrides: Partial<HistoryResponse> = {},
): HistoryResponse {
  return {
    run_id: 1,
    product_id: 1,
    run_started_at: "2026-12-01T07:00:00Z",
    run_finished_at: "2026-12-01T07:30:00Z",
    planned_pages: 4,
    answered_pages: 4,
    offer_pages: 4,
    sold_out_pages: 0,
    error_pages: 0,
    best_price: 5000000,
    best_listing_id: "ty-1",
    best_checked_at: "2026-12-01T07:10:00Z",
    last_checked_at: "2026-12-01T07:10:00Z",
    previous_run_id: null,
    previous_best_price: null,
    hours_since_previous: null,
    comparable_with_previous: false,
    planned_listing_ids: ["ty-1", "hb-1"],
    partial: false,
    unchecked_pages: 0,
    ...overrides,
  };
}

function makeProductResponse(
  key: string,
  model: string,
  price: number | null,
  history: HistoryResponse[] = [],
): ProductResponse {
  return {
    product: {
      product_id: 1,
      product_key: key,
      brand: "Apple",
      model,
      storage_gb: 128,
      active: true,
    },
    state: price != null ? "offer" : "sold_out",
    current: history[history.length - 1] ?? null,
    checks: [],
    best_offer:
      price != null
        ? {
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
            current_price: price,
            original_price: null,
            seller_name: "Resmi",
            seller_rating: 9.8,
            seller_rating_scale: 10,
            stock_status: "Stokta Var",
            error_code: null,
          }
        : null,
    last_successful_offer: null,
    history,
    cimri_history: [],
    statistics: {
      source_run_id: 10,
      scope_started_at: null,
      scope_ended_at: null,
      scope_runs: 10,
      planned_listing_ids: ["ty-1"],
      low_30d: {
        value: price,
        reasons: [],
        period_started_at: null,
        period_ended_at: null,
        observations: 10,
      },
      high_in_scope: {
        value: price,
        reasons: [],
        period_started_at: null,
        period_ended_at: null,
        observations: 10,
      },
      volatility_30d: {
        value: 1.5,
        reasons: [],
        period_started_at: null,
        period_ended_at: null,
        observations: 10,
        transitions: 14,
        days: 7,
      },
    },
    generated_at: "2026-12-03T08:00:00Z",
    currency: "TRY",
    price_age_seconds: 120,
    is_stale: false,
  };
}

describe("parseCompareKeysParam", () => {
  it("geçersiz, tekrarlanan ve 4 sınırını aşan anahtarları ayıklar", () => {
    const parsed = parseCompareKeysParam(
      "apple_iphone_16_128,INVALID!,apple_iphone_16_128,samsung_s25_128,xiaomi_15_256,honor_200_256,fazla_5",
    );
    expect(parsed.keys).toEqual([
      "apple_iphone_16_128",
      "samsung_s25_128",
      "xiaomi_15_256",
      "honor_200_256",
    ]);
    expect(parsed.droppedCount).toBe(3);
  });

  it("boş parametre için boş liste döner", () => {
    expect(parseCompareKeysParam(null)).toEqual({ keys: [], droppedCount: 0 });
    expect(parseCompareKeysParam("   ")).toEqual({ keys: [], droppedCount: 0 });
  });
});

describe("findCheapestOffer", () => {
  it("en ucuz teklife sahip telefonu ve eşitlik durumunu bulur", () => {
    const a = makeProductResponse("a_phone", "A", 4500000);
    const b = makeProductResponse("b_phone", "B", 4200000);
    const c = makeProductResponse("c_phone", "C", 4200000);
    const d = makeProductResponse("d_phone", "D", null);

    const result = findCheapestOffer([a, b, c, d]);
    expect(result.cheapestPrice).toBe(4200000);
    expect([...result.cheapestKeys]).toEqual(["b_phone", "c_phone"]);
  });
});

describe("buildComparisonSeries", () => {
  it("Baz=100 modunda ilk tam kapsamlı fiyatı 100 alır ve 18 sa üstü boşlukta çizgiyi keser", () => {
    const history = [
      makeHistory({
        run_id: 1,
        run_started_at: "2026-12-01T07:00:00Z",
        best_checked_at: "2026-12-01T07:10:00Z",
        best_price: 5000000,
      }),
      makeHistory({
        run_id: 2,
        run_started_at: "2026-12-01T19:00:00Z",
        best_checked_at: "2026-12-01T19:10:00Z",
        best_price: 5500000,
      }),
      // 36 saat boşluk → çizgi kesilmeli
      makeHistory({
        run_id: 3,
        run_started_at: "2026-12-03T07:00:00Z",
        best_checked_at: "2026-12-03T07:10:00Z",
        best_price: 4500000,
      }),
    ];
    const snap = makeProductResponse("a_phone", "iPhone 16", 4500000, history);

    const tlSeries = buildComparisonSeries([snap], false);
    expect(tlSeries[0]?.lineData.map((d) => d[1])).toEqual([
      50000,
      55000,
      null,
      45000,
    ]);

    const normSeries = buildComparisonSeries([snap], true);
    expect(normSeries[0]?.basePriceTl).toBe(50000);
    expect(normSeries[0]?.lineData.map((d) => d[1])).toEqual([
      100,
      110,
      null,
      90,
    ]);
  });
});
