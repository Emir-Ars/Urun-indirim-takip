import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router";

import { useOverview, useProductsSummary } from "../api";
import { CatalogFilters } from "../features/overview/CatalogFilters";
import {
  DEFAULT_CATALOG_FILTERS,
  isPriceRangeInvalid,
  parseCatalogParams,
  toSearchParams,
  toSummaryQuery,
  type CatalogFilterState,
} from "../features/overview/catalogParams";
import {
  CatalogView,
  MAX_COMPARE_ITEMS,
} from "../features/overview/CatalogView";
import {
  CompareTray,
  type CompareTrayItem,
} from "../features/overview/CompareTray";
import { DealsShowcase } from "../features/overview/DealsShowcase";
import { KpiStrip } from "../features/overview/KpiStrip";
import { ErrorNotice } from "../features/overview/ProductBadges";
import { buildSummaryCsv, downloadCsv } from "../lib/csv";
import { formatProductName } from "../lib/format";

const COMPARE_STORAGE_KEY = "fiyat-takip-compare-keys";
const PRODUCT_KEY_PATTERN = /^[a-z][a-z0-9_]*$/;

function loadCompareItems(): CompareTrayItem[] {
  try {
    const raw = window.sessionStorage.getItem(COMPARE_STORAGE_KEY);
    if (!raw) {
      return [];
    }
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }
    const valid: CompareTrayItem[] = [];
    const seen = new Set<string>();
    for (const entry of parsed as unknown[]) {
      let key: string | null = null;
      let label: string | null = null;
      if (typeof entry === "string") {
        key = entry;
        label = entry;
      } else if (typeof entry === "object" && entry !== null) {
        const record = entry as Record<string, unknown>;
        if (typeof record.key === "string") {
          key = record.key;
          label = typeof record.label === "string" ? record.label : record.key;
        }
      }
      if (key && PRODUCT_KEY_PATTERN.test(key) && !seen.has(key)) {
        seen.add(key);
        valid.push({ key, label: label ?? key });
      }
      if (valid.length >= MAX_COMPARE_ITEMS) {
        break;
      }
    }
    return valid;
  } catch {
    return [];
  }
}

export function OverviewPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [compareItems, setCompareItems] = useState<CompareTrayItem[]>(() =>
    loadCompareItems(),
  );

  const filters = useMemo(
    () => parseCatalogParams(searchParams),
    [searchParams],
  );
  const priceRangeInvalid = isPriceRangeInvalid(filters);
  const summaryQuery = useMemo(() => toSummaryQuery(filters), [filters]);

  const overview = useOverview();
  const summary = useProductsSummary(summaryQuery, {
    enabled: !priceRangeInvalid,
  });

  useEffect(() => {
    try {
      window.sessionStorage.setItem(
        COMPARE_STORAGE_KEY,
        JSON.stringify(compareItems),
      );
    } catch {
      // Depolama kısıtlıysa yalnızca bellek içi seçim korunur.
    }
  }, [compareItems]);

  const liveLabels = useMemo(() => {
    const labels: Record<string, string> = {};
    for (const item of summary.data?.items ?? []) {
      labels[item.product.product_key] = formatProductName(item.product);
    }
    return labels;
  }, [summary.data?.items]);

  const handlePatchFilters = useCallback(
    (patch: Partial<CatalogFilterState>) => {
      const next: CatalogFilterState = { ...filters, ...patch };
      setSearchParams(toSearchParams(next), { replace: true });
    },
    [filters, setSearchParams],
  );

  const handleResetFilters = useCallback(() => {
    const next: CatalogFilterState = {
      ...DEFAULT_CATALOG_FILTERS,
      view: filters.view,
    };
    setSearchParams(toSearchParams(next), { replace: true });
  }, [filters.view, setSearchParams]);

  const handleToggleCompare = useCallback(
    (productKey: string) => {
      setCompareItems((prev) => {
        if (prev.some((item) => item.key === productKey)) {
          return prev.filter((item) => item.key !== productKey);
        }
        if (prev.length >= MAX_COMPARE_ITEMS) {
          return prev;
        }
        return [
          ...prev,
          { key: productKey, label: liveLabels[productKey] ?? productKey },
        ];
      });
    },
    [liveLabels],
  );

  const handleRemoveCompare = useCallback((productKey: string) => {
    setCompareItems((prev) => prev.filter((item) => item.key !== productKey));
  }, []);

  const handleClearCompare = useCallback(() => {
    setCompareItems([]);
  }, []);

  const handleExportCsv = useCallback(() => {
    const items = summary.data?.items;
    if (!items || items.length === 0) {
      return;
    }
    const content = buildSummaryCsv(items);
    downloadCsv("telefon_katalog_ozeti.csv", content);
  }, [summary.data?.items]);

  const trayItems: CompareTrayItem[] = useMemo(
    () =>
      compareItems.map((item) => ({
        key: item.key,
        label: liveLabels[item.key] ?? item.label,
      })),
    [compareItems, liveLabels],
  );

  const compareKeys = useMemo(
    () => compareItems.map((item) => item.key),
    [compareItems],
  );

  const items = summary.data?.items ?? [];

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight text-ink sm:text-3xl">
          Piyasa Nabzı ve Katalog
        </h1>
        <p className="text-sm text-ink-muted">
          Trendyol ve Hepsiburada&apos;da takip edilen akıllı telefonların
          güncel fiyat özeti, karşılaştırılabilir düşüşler ve 30 günlük dip
          yakınlığı.
        </p>
      </div>

      {overview.isError ? (
        <ErrorNotice
          title="Piyasa özeti yüklenemedi"
          error={overview.error}
          onRetry={() => {
            void overview.refetch();
          }}
        />
      ) : (
        <>
          <KpiStrip overview={overview.data} isPending={overview.isPending} />
          <DealsShowcase
            overview={overview.data}
            isPending={overview.isPending}
          />
        </>
      )}

      <section aria-label="Katalog keşfi" className="space-y-4">
        <CatalogFilters
          filters={filters}
          brands={overview.data?.brands ?? []}
          filteredCount={summary.data?.filtered_count}
          totalCount={summary.data?.total_count}
          isFetching={summary.isFetching && !summary.isPending}
          canExportCsv={items.length > 0 && !priceRangeInvalid}
          onPatchFilters={handlePatchFilters}
          onResetFilters={handleResetFilters}
          onExportCsv={handleExportCsv}
        />

        {summary.isError ? (
          <ErrorNotice
            title="Katalog listesi yüklenemedi"
            error={summary.error}
            onRetry={() => {
              void summary.refetch();
            }}
          />
        ) : (
          <CatalogView
            items={items}
            view={filters.view}
            isPending={!priceRangeInvalid && summary.isPending}
            selectedKeys={compareKeys}
            onToggleCompare={handleToggleCompare}
            onResetFilters={handleResetFilters}
          />
        )}
      </section>

      <CompareTray
        items={trayItems}
        onRemove={handleRemoveCompare}
        onClear={handleClearCompare}
      />
    </div>
  );
}
