/**
 * Sistem ve API Sağlık Paneli (/sistem) için saf veri hazırlama yardımcıları.
 */

import type { EndpointMetrics, RunSummaryItem } from "../../api/types";

export interface AggregatedErrorCode {
  code: string;
  count: number;
}

export interface RunsChartData {
  orderedRuns: RunSummaryItem[];
  labels: string[];
  offers: number[];
  soldOuts: number[];
  errors: number[];
  unchecked: number[];
  hasUnchecked: boolean;
}

/**
 * Son toplama turlarındaki hata kodlarını kod bazında toplayıp büyükten küçüğe
 * sıralar.
 */
export function aggregateErrorCodes(
  runs: readonly RunSummaryItem[],
): AggregatedErrorCode[] {
  const counts = new Map<string, number>();
  for (const run of runs) {
    for (const entry of run.error_codes) {
      counts.set(entry.code, (counts.get(entry.code) ?? 0) + entry.count);
    }
  }
  return [...counts.entries()]
    .map(([code, count]) => ({ code, count }))
    .sort((a, b) => b.count - a.count || a.code.localeCompare(b.code));
}

/**
 * Turları eskiden yeniye (run_id artan) sıralayarak ECharts yığınlı çubuk
 * serilerine dönüştürür.
 */
export function buildRunsChartData(
  runs: readonly RunSummaryItem[],
): RunsChartData {
  const orderedRuns = [...runs].sort((a, b) => a.run_id - b.run_id);
  const labels: string[] = [];
  const offers: number[] = [];
  const soldOuts: number[] = [];
  const errors: number[] = [];
  const unchecked: number[] = [];
  let hasUnchecked = false;

  for (const run of orderedRuns) {
    labels.push(`#${run.run_id}`);
    offers.push(run.offer_count);
    soldOuts.push(run.sold_out_count);
    errors.push(run.error_count);
    unchecked.push(run.unchecked_count);
    if (run.unchecked_count > 0) {
      hasUnchecked = true;
    }
  }

  return {
    orderedRuns,
    labels,
    offers,
    soldOuts,
    errors,
    unchecked,
    hasUnchecked,
  };
}

/**
 * Uç metriklerini toplam istek sayısına göre büyükten küçüğe sıralar.
 */
export function sortEndpointsByCount(
  endpoints: readonly EndpointMetrics[],
): EndpointMetrics[] {
  return [...endpoints].sort(
    (a, b) => b.count - a.count || a.route.localeCompare(b.route),
  );
}
