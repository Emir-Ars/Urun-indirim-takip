import { describe, expect, it } from "vitest";

import type { HistoryResponse, MarketResponse } from "../../api/types";
import {
  buildCimriSeries,
  buildOwnHistorySeries,
  canConnectHistoryPoints,
} from "./chartSeries";

function makeHistoryPoint(
  runId: number,
  startedAt: string,
  bestPrice: number | null,
  overrides: Partial<HistoryResponse> = {},
): HistoryResponse {
  return {
    run_id: runId,
    product_id: 1,
    run_started_at: startedAt,
    run_finished_at: startedAt,
    planned_pages: 2,
    answered_pages: 2,
    offer_pages: bestPrice != null ? 2 : 0,
    sold_out_pages: 0,
    error_pages: 0,
    best_price: bestPrice,
    best_listing_id: bestPrice != null ? "ty-1" : null,
    best_checked_at: bestPrice != null ? startedAt : null,
    last_checked_at: startedAt,
    previous_run_id: null,
    previous_best_price: null,
    hours_since_previous: null,
    comparable_with_previous: false,
    planned_listing_ids: ["hb-1", "ty-1"],
    partial: false,
    unchecked_pages: 0,
    ...overrides,
  };
}

function makeMarketPoint(
  day: string,
  priceKurus: number | null,
): MarketResponse {
  return {
    day,
    price_kurus: priceKurus,
    source: "cimri",
    source_product_id: "12345",
    source_url: "https://www.cimri.com/cep-telefonlari/p-12345",
    captured_at: "2026-12-03T07:00:00Z",
  };
}

describe("buildOwnHistorySeries", () => {
  it("aynı kapsamlı ve ≤18 saat aralıklı tam turları kesintisiz bağlar", () => {
    const p1 = makeHistoryPoint(1, "2026-12-01T07:00:00Z", 5800000);
    const p2 = makeHistoryPoint(2, "2026-12-01T19:00:00Z", 5750000);

    expect(canConnectHistoryPoints(p1, p2)).toBe(true);
    const series = buildOwnHistorySeries([p1, p2]);
    expect(series.hasPrices).toBe(true);
    expect(series.partialCount).toBe(0);
    expect(series.fullLineData).toHaveLength(2);
    expect(series.fullLineData.every(([, val]) => val !== null)).toBe(true);
  });

  it("18 saatten uzun boşlukta ve kapsam değişiminde çizgiyi null ile keser", () => {
    const p1 = makeHistoryPoint(1, "2026-12-01T07:00:00Z", 5800000);
    // 24 saat sonra (>18 sa) → kesinti
    const p2 = makeHistoryPoint(2, "2026-12-02T07:00:00Z", 5750000);
    // 12 saat sonra ama farklı planned_listing_ids → kesinti
    const p3 = makeHistoryPoint(3, "2026-12-02T19:00:00Z", 5700000, {
      planned_listing_ids: ["hb-1", "ty-1", "ty-2"],
      planned_pages: 3,
      answered_pages: 3,
    });

    expect(canConnectHistoryPoints(p1, p2)).toBe(false);
    expect(canConnectHistoryPoints(p2, p3)).toBe(false);

    const series = buildOwnHistorySeries([p1, p2, p3]);
    const nullBreaks = series.fullLineData.filter(([, val]) => val === null);
    expect(nullBreaks).toHaveLength(2);
  });

  it("kısmi kapsam turlarını elmas (partialPoints) serisine ayırır ve çizgiyi böler", () => {
    const p1 = makeHistoryPoint(1, "2026-12-01T07:00:00Z", 5800000);
    const p2 = makeHistoryPoint(2, "2026-12-01T19:00:00Z", 5690000, {
      partial: true,
      answered_pages: 1,
      error_pages: 1,
    });
    const p3 = makeHistoryPoint(3, "2026-12-02T07:00:00Z", 5720000);

    const series = buildOwnHistorySeries([p1, p2, p3]);
    expect(series.partialCount).toBe(1);
    expect(series.partialPoints[0]?.[1]).toBe(56900);
    expect(series.fullLineData.some(([, val]) => val === null)).toBe(true);
  });
});

describe("buildCimriSeries", () => {
  it("ardışık günleri bağlar, eksik gün boşluğunda null kesici ekler", () => {
    const series = buildCimriSeries([
      makeMarketPoint("2026-11-01", 5500000),
      makeMarketPoint("2026-11-02", 5480000),
      // 3 Kasım eksik → boşluk
      makeMarketPoint("2026-11-04", 5450000),
      makeMarketPoint("2026-11-05", null),
      makeMarketPoint("2026-11-06", 5400000),
    ]);

    expect(series.priceCount).toBe(4);
    expect(series.hasGaps).toBe(true);
    const nullBreaks = series.lineData.filter(([, val]) => val === null);
    expect(nullBreaks).toHaveLength(2);
  });
});
