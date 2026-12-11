import {
  Download,
  LayoutGrid,
  LayoutList,
  RotateCcw,
  Search,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";

import type { BrandCount, SummarySort, SummaryState } from "../../api/types";
import { Card } from "../../components/ui/Card";
import { formatInteger, STATE_LABELS } from "../../lib/format";
import {
  countActiveFilters,
  isPriceRangeInvalid,
  PLATFORM_OPTIONS,
  SORT_OPTIONS,
  STORAGE_OPTIONS,
  type CatalogFilterState,
  type CatalogViewMode,
} from "./catalogParams";

export interface CatalogFiltersProps {
  filters: CatalogFilterState;
  brands: readonly BrandCount[];
  filteredCount: number | undefined;
  totalCount: number | undefined;
  isFetching: boolean;
  canExportCsv: boolean;
  onPatchFilters: (patch: Partial<CatalogFilterState>) => void;
  onResetFilters: () => void;
  onExportCsv: () => void;
}

const INPUT_CLASS =
  "h-9 w-full rounded-lg border border-border-subtle bg-surface px-3 text-sm text-ink placeholder:text-ink-muted/70 transition-colors focus:border-accent focus:outline-none";

function parseTlInput(raw: string): number | null {
  const digits = raw.replace(/\D/g, "");
  if (!digits) {
    return null;
  }
  const value = Number.parseInt(digits, 10);
  return Number.isSafeInteger(value) && value > 0 ? value : null;
}

export function CatalogFilters({
  filters,
  brands,
  filteredCount,
  totalCount,
  isFetching,
  canExportCsv,
  onPatchFilters,
  onResetFilters,
  onExportCsv,
}: CatalogFiltersProps) {
  const [draftSearch, setDraftSearch] = useState<{
    base: string;
    value: string;
  }>(() => ({
    base: filters.q,
    value: filters.q,
  }));
  const searchInput =
    draftSearch.base === filters.q ? draftSearch.value : filters.q;

  useEffect(() => {
    if (searchInput.trim() === filters.q) {
      return;
    }
    const timer = window.setTimeout(() => {
      onPatchFilters({ q: searchInput.trim() });
    }, 250);
    return () => window.clearTimeout(timer);
  }, [searchInput, filters.q, onPatchFilters]);

  const activeCount = countActiveFilters(filters);
  const priceRangeInvalid = isPriceRangeInvalid(filters);

  const brandNames = brands.map((item) => item.brand);
  if (filters.brand && !brandNames.includes(filters.brand)) {
    brandNames.unshift(filters.brand);
  }

  function handleViewChange(view: CatalogViewMode) {
    onPatchFilters({ view });
  }

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-0.5">
          <h2 className="text-lg font-medium tracking-tight text-ink">
            Telefon Kataloğu
          </h2>
          <p className="text-xs text-ink-muted tabular-nums">
            {filteredCount != null && totalCount != null
              ? `${formatInteger(filteredCount)} / ${formatInteger(totalCount)} telefon gösteriliyor`
              : "Katalog özeti yükleniyor…"}
            {isFetching ? " · Güncelleniyor…" : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label="Görünüm biçimi"
            className="inline-flex rounded-lg border border-border-subtle bg-surface p-0.5"
          >
            <button
              type="button"
              onClick={() => handleViewChange("table")}
              aria-pressed={filters.view === "table"}
              className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                filters.view === "table"
                  ? "bg-surface-elevated text-ink shadow-xs"
                  : "text-ink-muted hover:text-ink"
              }`}
            >
              <LayoutList className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Tablo</span>
            </button>
            <button
              type="button"
              onClick={() => handleViewChange("cards")}
              aria-pressed={filters.view === "cards"}
              className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                filters.view === "cards"
                  ? "bg-surface-elevated text-ink shadow-xs"
                  : "text-ink-muted hover:text-ink"
              }`}
            >
              <LayoutGrid className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Kartlar</span>
            </button>
          </div>

          {activeCount > 0 ? (
            <button
              type="button"
              onClick={() => {
                setDraftSearch({ base: "", value: "" });
                onResetFilters();
              }}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border-subtle bg-surface px-2.5 text-xs font-medium text-ink-muted transition-colors hover:bg-surface-muted hover:text-ink"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Temizle ({activeCount})</span>
            </button>
          ) : null}

          <button
            type="button"
            onClick={onExportCsv}
            disabled={!canExportCsv}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-accent px-3 text-xs font-medium text-accent-ink transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-45"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            <span>CSV İndir</span>
          </button>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="sm:col-span-2">
          <label
            htmlFor="catalog-search"
            className="mb-1 block text-xs font-medium text-ink-muted"
          >
            Model veya marka ara
          </label>
          <div className="relative">
            <Search
              className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-ink-muted"
              aria-hidden="true"
            />
            <input
              id="catalog-search"
              type="search"
              value={searchInput}
              onChange={(event) =>
                setDraftSearch({ base: filters.q, value: event.target.value })
              }
              placeholder="Örn. iPhone 16 Pro, S25, Redmi..."
              className={`${INPUT_CLASS} pr-8 pl-9`}
            />
            {searchInput ? (
              <button
                type="button"
                aria-label="Aramayı temizle"
                onClick={() => {
                  setDraftSearch({ base: "", value: "" });
                  onPatchFilters({ q: "" });
                }}
                className="absolute top-1/2 right-2 -translate-y-1/2 rounded p-1 text-ink-muted hover:text-ink"
              >
                <X className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            ) : null}
          </div>
        </div>

        <div>
          <label
            htmlFor="catalog-brand"
            className="mb-1 block text-xs font-medium text-ink-muted"
          >
            Marka
          </label>
          <select
            id="catalog-brand"
            value={filters.brand}
            onChange={(event) => onPatchFilters({ brand: event.target.value })}
            className={INPUT_CLASS}
          >
            <option value="">Tüm markalar</option>
            {brandNames.map((brand) => (
              <option key={brand} value={brand}>
                {brand}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="catalog-sort"
            className="mb-1 block text-xs font-medium text-ink-muted"
          >
            Sıralama
          </label>
          <select
            id="catalog-sort"
            value={filters.sort}
            onChange={(event) =>
              onPatchFilters({ sort: event.target.value as SummarySort | "" })
            }
            className={INPUT_CLASS}
          >
            {SORT_OPTIONS.map((option) => (
              <option key={option.value || "default"} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div>
          <label
            htmlFor="catalog-storage"
            className="mb-1 block text-xs font-medium text-ink-muted"
          >
            Depolama
          </label>
          <select
            id="catalog-storage"
            value={filters.storageGb ?? ""}
            onChange={(event) => {
              const value = event.target.value;
              onPatchFilters({
                storageGb: value ? Number.parseInt(value, 10) : null,
              });
            }}
            className={INPUT_CLASS}
          >
            <option value="">Tümü</option>
            {STORAGE_OPTIONS.map((gb) => (
              <option key={gb} value={gb}>
                {gb} GB
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="catalog-state"
            className="mb-1 block text-xs font-medium text-ink-muted"
          >
            Durum
          </label>
          <select
            id="catalog-state"
            value={filters.state}
            onChange={(event) =>
              onPatchFilters({
                state: event.target.value as SummaryState | "",
              })
            }
            className={INPUT_CLASS}
          >
            <option value="">Tüm durumlar</option>
            {(Object.keys(STATE_LABELS) as SummaryState[]).map((key) => (
              <option key={key} value={key}>
                {STATE_LABELS[key]}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="catalog-platform"
            className="mb-1 block text-xs font-medium text-ink-muted"
          >
            En ucuz platform
          </label>
          <select
            id="catalog-platform"
            value={filters.platform}
            onChange={(event) =>
              onPatchFilters({ platform: event.target.value })
            }
            className={INPUT_CLASS}
          >
            <option value="">Tüm platformlar</option>
            {PLATFORM_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="catalog-min-price"
            className="mb-1 block text-xs font-medium text-ink-muted"
          >
            En az fiyat (TL)
          </label>
          <input
            id="catalog-min-price"
            type="text"
            inputMode="numeric"
            value={filters.minPriceTl ?? ""}
            onChange={(event) =>
              onPatchFilters({ minPriceTl: parseTlInput(event.target.value) })
            }
            placeholder="Örn. 30000"
            aria-invalid={priceRangeInvalid}
            className={`${INPUT_CLASS} tabular-nums ${priceRangeInvalid ? "border-rose-500" : ""}`}
          />
        </div>

        <div>
          <label
            htmlFor="catalog-max-price"
            className="mb-1 block text-xs font-medium text-ink-muted"
          >
            En çok fiyat (TL)
          </label>
          <input
            id="catalog-max-price"
            type="text"
            inputMode="numeric"
            value={filters.maxPriceTl ?? ""}
            onChange={(event) =>
              onPatchFilters({ maxPriceTl: parseTlInput(event.target.value) })
            }
            placeholder="Örn. 90000"
            aria-invalid={priceRangeInvalid}
            className={`${INPUT_CLASS} tabular-nums ${priceRangeInvalid ? "border-rose-500" : ""}`}
          />
        </div>
      </div>

      {priceRangeInvalid ? (
        <p
          role="alert"
          className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300"
        >
          En az fiyat, en çok fiyattan büyük olamaz. Listeyi yenilemek için
          fiyat aralığını düzeltin.
        </p>
      ) : null}
    </Card>
  );
}
