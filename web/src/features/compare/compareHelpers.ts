/**
 * Karşılaştırma Stüdyosu (/karsilastir) için URL ayrıştırma, en ucuz telefon
 * tespiti ve dürüst süreklilikle TL / Baz=100 çoklu grafik serisi yardımcıları.
 */

import type { HistoryResponse, ProductResponse } from "../../api/types";
import { MAX_COMPARE_ITEMS } from "../../lib/compareStorage";
import { formatProductName } from "../../lib/format";
import {
  buildOwnHistorySeries,
  type TimeSeriesDatum,
} from "../product/chartSeries";

export const MIN_COMPARE_ITEMS = 2;
const PRODUCT_KEY_PATTERN = /^[a-z][a-z0-9_]*$/;

export interface ParsedCompareKeys {
  keys: string[];
  droppedCount: number;
}

export interface ComparisonChartSeries {
  productKey: string;
  name: string;
  lineData: TimeSeriesDatum[];
  metaByTime: Map<number, HistoryResponse>;
  basePriceTl: number | null;
  hasPrices: boolean;
  partialCount: number;
}

/**
 * URL ?keys=a,b,c parametresini temizler; yalnız geçerli, benzersiz ve en fazla
 * 4 ürün anahtarını korur.
 */
export function parseCompareKeysParam(raw: string | null): ParsedCompareKeys {
  if (!raw || raw.trim().length === 0) {
    return { keys: [], droppedCount: 0 };
  }
  const tokens = raw
    .split(",")
    .map((part) => part.trim())
    .filter((part) => part.length > 0);

  const keys: string[] = [];
  const seen = new Set<string>();
  let droppedCount = 0;

  for (const token of tokens) {
    if (
      !PRODUCT_KEY_PATTERN.test(token) ||
      seen.has(token) ||
      keys.length >= MAX_COMPARE_ITEMS
    ) {
      droppedCount += 1;
      continue;
    }
    seen.add(token);
    keys.push(token);
  }

  return { keys, droppedCount };
}

/**
 * Karşılaştırılan telefonlar arasında güncel en ucuz teklife sahip olanların
 * anahtarlarını ve en ucuz fiyatı (kuruş) döndürür.
 */
export function findCheapestOffer(items: readonly ProductResponse[]): {
  cheapestPrice: number | null;
  cheapestKeys: Set<string>;
} {
  let cheapestPrice: number | null = null;
  const cheapestKeys = new Set<string>();

  for (const item of items) {
    const price = item.best_offer?.current_price ?? null;
    if (price == null) {
      continue;
    }
    if (cheapestPrice == null || price < cheapestPrice) {
      cheapestPrice = price;
      cheapestKeys.clear();
      cheapestKeys.add(item.product.product_key);
    } else if (price === cheapestPrice) {
      cheapestKeys.add(item.product.product_key);
    }
  }

  return { cheapestPrice, cheapestKeys };
}

/**
 * Karşılaştırma grafiği için her telefonun dürüst süreklilik kurallarına uygun
 * (tam kapsam + aynı planned_listing_ids + <= 18 sa) zaman serisini hazırlar.
 *
 * normalized=true iken her telefonun seçili penceredeki ilk dolu fiyatı 100
 * kabul edilir (app/ui/presentation.py comparison_chart ile aynı kural).
 */
export function buildComparisonSeries(
  items: readonly ProductResponse[],
  normalized: boolean,
): ComparisonChartSeries[] {
  return items.map((item) => {
    const own = buildOwnHistorySeries(item.history);
    const firstFullDatum = own.fullLineData.find(
      (datum): datum is [number, number] => datum[1] != null && datum[1] > 0,
    );
    const basePriceTl = firstFullDatum ? firstFullDatum[1] : null;

    if (!normalized) {
      return {
        productKey: item.product.product_key,
        name: formatProductName(item.product),
        lineData: own.fullLineData,
        metaByTime: own.metaByTime,
        basePriceTl,
        hasPrices: basePriceTl != null,
        partialCount: own.partialCount,
      };
    }

    if (basePriceTl == null || basePriceTl <= 0) {
      return {
        productKey: item.product.product_key,
        name: formatProductName(item.product),
        lineData: [],
        metaByTime: own.metaByTime,
        basePriceTl: null,
        hasPrices: false,
        partialCount: own.partialCount,
      };
    }

    const normalizedData: TimeSeriesDatum[] = own.fullLineData.map(
      ([ts, value]) => {
        if (value == null) {
          return [ts, null];
        }
        const indexValue = Math.round((value / basePriceTl) * 10_000) / 100;
        return [ts, indexValue];
      },
    );

    return {
      productKey: item.product.product_key,
      name: formatProductName(item.product),
      lineData: normalizedData,
      metaByTime: own.metaByTime,
      basePriceTl,
      hasPrices: true,
      partialCount: own.partialCount,
    };
  });
}
