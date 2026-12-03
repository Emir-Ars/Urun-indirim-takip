/**
 * Excel uyumlu UTF-8 BOM'lu CSV oluşturucu ve tarayıcı indirme yardımcısı.
 * Katalog özeti sütunları app/ui/presentation.py summary_csv ile uyumludur.
 */

import type { ProductSummaryItem } from "../api/types";
import {
  formatIstanbulTime,
  formatProductName,
  getFreshness,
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
