import { describe, expect, it } from "vitest";

import type { EndpointMetrics, RunSummaryItem } from "../../api/types";
import {
  aggregateErrorCodes,
  buildRunsChartData,
  sortEndpointsByCount,
} from "./systemHelpers";

function makeRun(overrides: Partial<RunSummaryItem> = {}): RunSummaryItem {
  return {
    run_id: 10,
    trigger: "scheduled",
    status: "completed",
    started_at: "2026-12-03T07:00:00Z",
    finished_at: "2026-12-03T07:31:00Z",
    duration_seconds: 1860,
    planned_count: 100,
    offer_count: 90,
    sold_out_count: 8,
    error_count: 2,
    unchecked_count: 0,
    error_codes: [],
    ...overrides,
  };
}

describe("systemHelpers", () => {
  it("son turlardaki hata kodlarını toplayıp büyükten küçüğe sıralar", () => {
    const runs = [
      makeRun({
        run_id: 12,
        error_codes: [
          { code: "http_404", count: 2 },
          { code: "timeout", count: 1 },
        ],
      }),
      makeRun({
        run_id: 11,
        error_codes: [
          { code: "timeout", count: 3 },
          { code: "blocked", count: 2 },
        ],
      }),
    ];

    expect(aggregateErrorCodes(runs)).toEqual([
      { code: "timeout", count: 4 },
      { code: "blocked", count: 2 },
      { code: "http_404", count: 2 },
    ]);
  });

  it("turları eskiden yeniye sıralayıp yığınlı çubuk verisi oluşturur", () => {
    const runs = [
      makeRun({
        run_id: 20,
        offer_count: 80,
        sold_out_count: 10,
        error_count: 5,
        unchecked_count: 5,
      }),
      makeRun({
        run_id: 19,
        offer_count: 92,
        sold_out_count: 8,
        error_count: 0,
        unchecked_count: 0,
      }),
    ];

    const chart = buildRunsChartData(runs);
    expect(chart.labels).toEqual(["#19", "#20"]);
    expect(chart.offers).toEqual([92, 80]);
    expect(chart.soldOuts).toEqual([8, 10]);
    expect(chart.errors).toEqual([0, 5]);
    expect(chart.unchecked).toEqual([0, 5]);
    expect(chart.hasUnchecked).toBe(true);
  });

  it("uç metriklerini istek sayısına göre büyükten küçüğe sıralar", () => {
    const endpoints: EndpointMetrics[] = [
      {
        route: "/api/v1/status",
        method: "GET",
        count: 5,
        window_count: 5,
        avg_ms: 4.1,
        p95_ms: 8.2,
      },
      {
        route: "/api/v1/overview",
        method: "GET",
        count: 18,
        window_count: 18,
        avg_ms: 11.4,
        p95_ms: 24.0,
      },
    ];

    expect(sortEndpointsByCount(endpoints).map((item) => item.route)).toEqual([
      "/api/v1/overview",
      "/api/v1/status",
    ]);
  });
});
