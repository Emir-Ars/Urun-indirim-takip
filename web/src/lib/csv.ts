/**
 * Excel uyumlu UTF-8 BOM'lu CSV oluşturucu ve tarayıcı indirme yardımcısı.
 * Katalog, geçmiş, Cimri ve sayfa sütunları app/ui/presentation.py ile uyumludur.
 */

import type {
  HistoryResponse,
  ListingResponse,
  MarketResponse,
  ProductResponse,
  ProductSummaryItem,
} from "../api/types";
import {
  formatIstanbulTime,
  formatProductName,
  formatRating,
  getFreshness,
  getOutcomeLabel,
  STATE_LABELS,
} from "./format";

export const UTF8_BOM = "\uFEFF";

const FORMULA_PREFIX = /^[=+\-@\t\r]/;
const NUMERIC_LITERAL = /^-?\d+(?:\.\d+)?$/;

export type CsvCellValue = string | number | boolean | null | undefined;

export function escapeCsvCell(value: CsvCellValue): string {
  if (value === null || value === undefined) {
    return "";
  }
  let text = String(value);
  if (
    typeof value === "string" &&
    FORMULA_PREFIX.test(text) &&
    !NUMERIC_LITERAL.test(text)
  ) {
    // Excel'in dış metni formül olarak çalıştırmasını engeller.
    text = `'${text}`;
  }
  if (/[",\r\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

export function buildCsv(
  headers: readonly string[],
  rows: ReadonlyArray<readonly CsvCellValue[]>,
): string {
  const lines = [
    headers.map(escapeCsvCell).join(","),
    ...rows.map((row) => row.map(escapeCsvCell).join(",")),
  ];
  return `${UTF8_BOM}${lines.join("\n")}\n`;
}

export const SUMMARY_CSV_HEADERS = [
  "product_key",
  "telefon",
  "marka",
  "depolama_gb",
  "durum",
  "fiyat_tl",
  "fiyat_kurus",
  "degisim_kurus",
  "degisim_yuzde",
  "dip_30g_tl",
  "platform",
  "satici",
  "stok",
  "cevaplanan",
  "planlanan",
  "bayat",
  "son_kontrol_istanbul",
] as const;

export const HISTORY_CSV_HEADERS = [
  "tur_id",
  "tur_baslangic_istanbul",
  "en_ucuz_fiyat_tl",
  "en_ucuz_fiyat_kurus",
  "cevaplanan_sayfa",
  "planlanan_sayfa",
  "kapsam",
  "onceki_fiyat_kurus",
  "karsilastirilabilir",
] as const;

export const MARKET_CSV_HEADERS = [
  "gun",
  "fiyat_tl",
  "fiyat_kurus",
  "kaynak",
  "kaynak_urun_id",
] as const;

export const CHECKS_CSV_HEADERS = [
  "platform",
  "listing_id",
  "renk",
  "sonuc",
  "fiyat_tl",
  "eski_fiyat_tl",
  "satici",
  "satici_puani",
  "stok",
  "kontrol_istanbul",
  "hata_kodu",
  "teklif_adresi",
  "urun_adresi",
] as const;

export const COMPARISON_CSV_HEADERS = [
  "product_key",
  "telefon",
  "durum",
  "en_ucuz_tl",
  "platform",
  "dip_30g_tl",
  "zirve_tl",
  "degiskenlik",
] as const;

export function buildSummaryCsv(
  items: readonly ProductSummaryItem[],
  now: Date | number = Date.now(),
): string {
  const rows: CsvCellValue[][] = items.map((item) => {
    const freshness = getFreshness(item.checked_at, now);
    const isStale = freshness ? freshness.isStale : Boolean(item.is_stale);
    return [
      item.product.product_key,
      formatProductName(item.product),
      item.product.brand,
      item.product.storage_gb,
      STATE_LABELS[item.state],
      item.best_price != null ? (item.best_price / 100).toFixed(2) : "",
      item.best_price ?? "",
      item.price_change_kurus ?? "",
      item.price_change_pct != null ? item.price_change_pct.toFixed(2) : "",
      item.low_30d_price != null ? (item.low_30d_price / 100).toFixed(2) : "",
      item.platform_name ?? "",
      item.seller_name ?? "",
      item.stock_status ?? "",
      item.answered_pages,
      item.planned_pages,
      isStale ? "Evet" : "Hayır",
      item.checked_at != null ? formatIstanbulTime(item.checked_at) : "",
    ];
  });
  return buildCsv(SUMMARY_CSV_HEADERS, rows);
}

export function buildHistoryCsv(points: readonly HistoryResponse[]): string {
  const rows: CsvCellValue[][] = points.map((point) => [
    point.run_id,
    formatIstanbulTime(point.run_started_at),
    point.best_price != null ? (point.best_price / 100).toFixed(2) : "",
    point.best_price ?? "",
    point.answered_pages,
    point.planned_pages,
    point.partial ? "Kısmi kapsam" : "Tam kapsam",
    point.previous_best_price ?? "",
    point.comparable_with_previous ? "Evet" : "Hayır",
  ]);
  return buildCsv(HISTORY_CSV_HEADERS, rows);
}

export function buildMarketCsv(points: readonly MarketResponse[]): string {
  const rows: CsvCellValue[][] = points.map((point) => [
    point.day,
    point.price_kurus != null ? (point.price_kurus / 100).toFixed(2) : "",
    point.price_kurus ?? "",
    point.source,
    point.source_product_id,
  ]);
  return buildCsv(MARKET_CSV_HEADERS, rows);
}

export function buildChecksCsv(checks: readonly ListingResponse[]): string {
  const rows: CsvCellValue[][] = checks.map((check) => [
    check.platform_name,
    check.listing_id,
    check.color,
    getOutcomeLabel(check.outcome),
    check.current_price != null ? (check.current_price / 100).toFixed(2) : "",
    check.original_price != null ? (check.original_price / 100).toFixed(2) : "",
    check.seller_name ?? "",
    check.seller_rating != null
      ? formatRating(check.seller_rating, check.seller_rating_scale)
      : "",
    check.stock_status ?? "",
    check.checked_at != null ? formatIstanbulTime(check.checked_at) : "",
    check.error_code ?? "",
    check.offer_url ?? "",
    check.url,
  ]);
  return buildCsv(CHECKS_CSV_HEADERS, rows);
}

export function buildComparisonCsv(
  snapshots: readonly ProductResponse[],
): string {
  const rows: CsvCellValue[][] = snapshots.map((snap) => [
    snap.product.product_key,
    formatProductName(snap.product),
    STATE_LABELS[snap.state],
    snap.best_offer?.current_price != null
      ? (snap.best_offer.current_price / 100).toFixed(2)
      : "",
    snap.best_offer?.platform_name ?? "",
    snap.statistics.low_30d.value != null
      ? (snap.statistics.low_30d.value / 100).toFixed(2)
      : "",
    snap.statistics.high_in_scope.value != null
      ? (snap.statistics.high_in_scope.value / 100).toFixed(2)
      : "",
    snap.statistics.volatility_30d.value != null
      ? snap.statistics.volatility_30d.value.toFixed(2)
      : "",
  ]);
  return buildCsv(COMPARISON_CSV_HEADERS, rows);
}

export function downloadCsv(filename: string, csvContent: string): void {
  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
