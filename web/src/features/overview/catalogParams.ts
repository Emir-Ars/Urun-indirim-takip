/**
 * Ana sayfa katalog filtrelerini URL sorgu parametreleriyle senkronize eder.
 * Kullanıcı ve URL'de fiyatlar TL olarak tutulur; API çağrısında kuruşa çevrilir.
 */

import type {
  ProductsSummaryQuery,
  SummarySort,
  SummaryState,
} from "../../api/types";

export type CatalogViewMode = "table" | "cards";

export interface CatalogFilterState {
  q: string;
  brand: string;
  storageGb: number | null;
  state: SummaryState | "";
  platform: string;
  minPriceTl: number | null;
  maxPriceTl: number | null;
  sort: SummarySort | "";
  view: CatalogViewMode;
}

export const DEFAULT_CATALOG_FILTERS: CatalogFilterState = {
  q: "",
  brand: "",
  storageGb: null,
  state: "",
  platform: "",
  minPriceTl: null,
  maxPriceTl: null,
  sort: "",
  view: "table",
};

export const STORAGE_OPTIONS: readonly number[] = [128, 256, 512, 1024];

export const PLATFORM_OPTIONS: ReadonlyArray<{
  value: string;
  label: string;
}> = [
  { value: "trendyol", label: "Trendyol" },
  { value: "hepsiburada", label: "Hepsiburada" },
];

export const SORT_OPTIONS: ReadonlyArray<{
  value: SummarySort | "";
  label: string;
}> = [
  { value: "", label: "Katalog sırası" },
  { value: "price_asc", label: "En ucuzdan pahalıya" },
  { value: "price_desc", label: "En pahalıdan ucuza" },
  { value: "drop_pct", label: "En çok düşenler" },
  { value: "near_low_30d", label: "30g dibe en yakınlar" },
  { value: "name", label: "Ada göre (A–Z)" },
];

const VALID_STATES = new Set<string>([
  "offer",
  "sold_out",
  "unverified",
  "no_history",
]);

const VALID_SORTS = new Set<string>([
  "price_asc",
  "price_desc",
  "drop_pct",
  "near_low_30d",
  "name",
]);

const VALID_PLATFORMS = new Set<string>(["trendyol", "hepsiburada"]);

function parsePositiveInt(raw: string | null): number | null {
  if (!raw) {
    return null;
  }
  const trimmed = raw.trim();
  if (!/^\d+$/.test(trimmed)) {
    return null;
  }
  const parsed = Number.parseInt(trimmed, 10);
  return Number.isSafeInteger(parsed) && parsed > 0 ? parsed : null;
}

export function parseCatalogParams(
  searchParams: URLSearchParams,
): CatalogFilterState {
  const q = searchParams.get("q")?.trim() ?? "";
  const brand = searchParams.get("brand")?.trim() ?? "";
  const storageGb = parsePositiveInt(searchParams.get("storage_gb"));
  const rawState = searchParams.get("state")?.trim() ?? "";
  const state: SummaryState | "" = VALID_STATES.has(rawState)
    ? (rawState as SummaryState)
    : "";
  const rawPlatform = searchParams.get("platform")?.trim().toLowerCase() ?? "";
  const platform = VALID_PLATFORMS.has(rawPlatform) ? rawPlatform : "";
  const minPriceTl = parsePositiveInt(searchParams.get("min_price"));
  const maxPriceTl = parsePositiveInt(searchParams.get("max_price"));
  const rawSort = searchParams.get("sort")?.trim() ?? "";
  const sort: SummarySort | "" = VALID_SORTS.has(rawSort)
    ? (rawSort as SummarySort)
    : "";
  const rawView = searchParams.get("view")?.trim();
  const view: CatalogViewMode = rawView === "cards" ? "cards" : "table";

  return {
    q,
    brand,
    storageGb,
    state,
    platform,
    minPriceTl,
    maxPriceTl,
    sort,
    view,
  };
}

export function toSearchParams(filters: CatalogFilterState): URLSearchParams {
  const params = new URLSearchParams();
  if (filters.q.trim()) {
    params.set("q", filters.q.trim());
  }
  if (filters.brand.trim()) {
    params.set("brand", filters.brand.trim());
  }
  if (filters.storageGb != null) {
    params.set("storage_gb", String(filters.storageGb));
  }
  if (filters.state) {
    params.set("state", filters.state);
  }
  if (filters.platform) {
    params.set("platform", filters.platform);
  }
  if (filters.minPriceTl != null) {
    params.set("min_price", String(filters.minPriceTl));
  }
  if (filters.maxPriceTl != null) {
    params.set("max_price", String(filters.maxPriceTl));
  }
  if (filters.sort) {
    params.set("sort", filters.sort);
  }
  if (filters.view === "cards") {
    params.set("view", "cards");
  }
  return params;
}

export function isPriceRangeInvalid(filters: CatalogFilterState): boolean {
  return (
    filters.minPriceTl != null &&
    filters.maxPriceTl != null &&
    filters.minPriceTl > filters.maxPriceTl
  );
}

export function toSummaryQuery(
  filters: CatalogFilterState,
): ProductsSummaryQuery {
  const query: ProductsSummaryQuery = {};
  if (filters.q.trim()) {
    query.q = filters.q.trim();
  }
  if (filters.brand.trim()) {
    query.brand = filters.brand.trim();
  }
  if (filters.storageGb != null) {
    query.storage_gb = filters.storageGb;
  }
  if (filters.state) {
    query.state = filters.state;
  }
  if (filters.platform) {
    query.platform = filters.platform;
  }
  if (!isPriceRangeInvalid(filters)) {
    if (filters.minPriceTl != null) {
      query.min_price = filters.minPriceTl * 100;
    }
    if (filters.maxPriceTl != null) {
      query.max_price = filters.maxPriceTl * 100;
    }
  }
  if (filters.sort) {
    query.sort = filters.sort;
  }
  return query;
}

export function countActiveFilters(filters: CatalogFilterState): number {
  let count = 0;
  if (filters.q.trim()) count += 1;
  if (filters.brand.trim()) count += 1;
  if (filters.storageGb != null) count += 1;
  if (filters.state) count += 1;
  if (filters.platform) count += 1;
  if (filters.minPriceTl != null) count += 1;
  if (filters.maxPriceTl != null) count += 1;
  if (filters.sort) count += 1;
  return count;
}
