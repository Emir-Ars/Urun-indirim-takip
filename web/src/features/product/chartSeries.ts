/**
 * Kendi fiyat geçmişimiz ve ayrı Cimri piyasa geçmişi için dürüst grafik
 * serisi oluşturucuları.
 *
 * Kurallar app/ui/presentation.py ile birebir aynıdır:
 * - Kendi geçmişimizde iki nokta yalnız ikisi de tam kapsamlı, aynı
 *   planned_listing_ids kümesine sahip ve best_checked_at farkı (0, 18 sa]
 *   aralığındaysa çizgiyle bağlanır; aksi hâlde çizgi kesilir.
 * - Kısmi kapsam turları ayrı elmas (scatter) işaretçisiyle gösterilir.
 * - Cimri geçmişinde yalnız ardışık takvim günleri (fark = 1 gün) çizgiyle
 *   bağlanır; eksik günler boş bırakılır.
 */

import type { HistoryResponse, MarketResponse } from "../../api/types";

const MAX_CONNECT_GAP_MS = 18 * 3600 * 1000;
const ONE_DAY_MS = 24 * 3600 * 1000;

export type TimeSeriesDatum = [number, number | null];

export interface OwnHistorySeries {
  /** Tam kapsamlı turların çizgi serisi (bağlantı kesintilerinde null içerir). */
  fullLineData: TimeSeriesDatum[];
  /** Kısmi kapsamlı turların elmas işaretçisi serisi. */
  partialPoints: Array<[number, number]>;
  /** Tooltip için zaman damgası → ham tur kaydı eşlemesi. */
  metaByTime: Map<number, HistoryResponse>;
  /** Çizilebilecek en az bir fiyat gözlemi var mı? */
  hasPrices: boolean;
  /** Kısmi kapsamlı tur sayısı. */
  partialCount: number;
}

export interface CimriHistorySeries {
  /** Ardışık günleri bağlayan, eksik günlerde null ile kesilen seri. */
  lineData: TimeSeriesDatum[];
  /** Tooltip için zaman damgası → ham Cimri günü eşlemesi. */
  metaByTime: Map<number, MarketResponse>;
  /** Fiyat içeren gün sayısı. */
  priceCount: number;
  /** Eksik gün (fiyat boş) veya tarih boşluğu var mı? */
  hasGaps: boolean;
}

function sameListingScope(a: readonly string[], b: readonly string[]): boolean {
  if (a.length !== b.length) {
    return false;
  }
  const setA = new Set(a);
  if (setA.size !== new Set(b).size) {
    return false;
  }
  for (const id of b) {
    if (!setA.has(id)) {
      return false;
    }
  }
  return true;
}

export function canConnectHistoryPoints(
  previous: HistoryResponse,
  current: HistoryResponse,
): boolean {
  if (
    previous.best_price == null ||
    current.best_price == null ||
    previous.partial ||
    current.partial ||
    previous.best_checked_at == null ||
    current.best_checked_at == null
  ) {
    return false;
  }
  if (
    !sameListingScope(previous.planned_listing_ids, current.planned_listing_ids)
  ) {
    return false;
  }
  const gapMs =
    Date.parse(current.best_checked_at) - Date.parse(previous.best_checked_at);
  return gapMs > 0 && gapMs <= MAX_CONNECT_GAP_MS;
}

export function buildOwnHistorySeries(
  points: readonly HistoryResponse[],
): OwnHistorySeries {
  const ordered = [...points].sort(
    (a, b) => Date.parse(a.run_started_at) - Date.parse(b.run_started_at),
  );

  const fullLineData: TimeSeriesDatum[] = [];
  const partialPoints: Array<[number, number]> = [];
  const metaByTime = new Map<number, HistoryResponse>();

  let lastFullPoint: HistoryResponse | null = null;
  let lastFullTs: number | null = null;
  let hasPrices = false;

  for (const point of ordered) {
    const ts = Date.parse(point.run_started_at);
    if (!Number.isFinite(ts)) {
      continue;
    }
    metaByTime.set(ts, point);

    if (point.best_price == null) {
      if (lastFullPoint != null && lastFullTs != null) {
        fullLineData.push([ts, null]);
        lastFullPoint = null;
        lastFullTs = null;
      }
      continue;
    }

    hasPrices = true;
    const priceTl = point.best_price / 100;

    if (point.partial) {
      // Kısmi kapsam çizgiyi böler ve ayrı elmas işaretçisiyle gösterilir.
      if (lastFullPoint != null && lastFullTs != null) {
        fullLineData.push([ts, null]);
        lastFullPoint = null;
        lastFullTs = null;
      }
      partialPoints.push([ts, priceTl]);
      continue;
    }

    if (
      lastFullPoint != null &&
      lastFullTs != null &&
      !canConnectHistoryPoints(lastFullPoint, point)
    ) {
      // Aynı kapsam/18 sa koşulu sağlanmadığında sahte çizgi yerine boşluk konur.
      fullLineData.push([lastFullTs + 1, null]);
    }

    fullLineData.push([ts, priceTl]);
    lastFullPoint = point;
    lastFullTs = ts;
  }

  return {
    fullLineData,
    partialPoints,
    metaByTime,
    hasPrices,
    partialCount: partialPoints.length,
  };
}

function parseIsoDayUtcMs(day: string): number {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day.trim());
  if (!match) {
    return Number.NaN;
  }
  const year = Number(match[1]);
  const month = Number(match[2]) - 1;
  const date = Number(match[3]);
  return Date.UTC(year, month, date);
}

export function buildCimriSeries(
  points: readonly MarketResponse[],
): CimriHistorySeries {
  const ordered = [...points].sort((a, b) => a.day.localeCompare(b.day));

  const lineData: TimeSeriesDatum[] = [];
  const metaByTime = new Map<number, MarketResponse>();

  let prevDayMs: number | null = null;
  let prevHadPrice = false;
  let priceCount = 0;
  let hasGaps = false;

  for (const point of ordered) {
    const dayMs = parseIsoDayUtcMs(point.day);
    if (!Number.isFinite(dayMs)) {
      continue;
    }
    metaByTime.set(dayMs, point);

    if (point.price_kurus == null) {
      hasGaps = true;
      if (prevHadPrice) {
        lineData.push([dayMs, null]);
        prevHadPrice = false;
      }
      prevDayMs = dayMs;
      continue;
    }

    priceCount += 1;
    if (prevDayMs != null && prevHadPrice && dayMs - prevDayMs !== ONE_DAY_MS) {
      hasGaps = true;
      lineData.push([prevDayMs + 1, null]);
    }

    lineData.push([dayMs, point.price_kurus / 100]);
    prevDayMs = dayMs;
    prevHadPrice = true;
  }

  return {
    lineData,
    metaByTime,
    priceCount,
    hasGaps,
  };
}
