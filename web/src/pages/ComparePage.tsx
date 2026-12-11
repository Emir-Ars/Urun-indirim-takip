import { AlertTriangle, GitCompareArrows } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router";

import { useCompare, useProducts } from "../api";
import { Card } from "../components/ui/Card";
import { CompareChart } from "../features/compare/CompareChart";
import {
  MIN_COMPARE_ITEMS,
  parseCompareKeysParam,
} from "../features/compare/compareHelpers";
import { CompareSelector } from "../features/compare/CompareSelector";
import { CompareSummarySection } from "../features/compare/CompareSummarySection";
import { ErrorNotice } from "../features/overview/ProductBadges";
import {
  loadCompareItems,
  MAX_COMPARE_ITEMS,
  saveCompareItems,
} from "../lib/compareStorage";
import { formatIstanbulTime, formatProductName } from "../lib/format";

export function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [historyDays, setHistoryDays] = useState(30);

  const rawKeysParam = searchParams.get("keys");
  const parsed = useMemo(
    () => parseCompareKeysParam(rawKeysParam),
    [rawKeysParam],
  );
  const selectedKeys = parsed.keys;

  // Kullanıcı parametresiz /karsilastir açtığında sepetten kayıtlı seçimi yükler.
  useEffect(() => {
    if (rawKeysParam !== null) {
      return;
    }
    const stored = loadCompareItems();
    if (stored.length === 0) {
      return;
    }
    const next = new URLSearchParams(searchParams);
    next.set("keys", stored.map((item) => item.key).join(","));
    setSearchParams(next, { replace: true });
  }, [rawKeysParam, searchParams, setSearchParams]);

  const productsQuery = useProducts();
  const products = useMemo(
    () => productsQuery.data ?? [],
    [productsQuery.data],
  );

  const compareQuery = useCompare({
    keys: selectedKeys,
    history_days: historyDays,
  });

  const syncKeys = (nextKeys: string[]) => {
    const trimmed = nextKeys.slice(0, MAX_COMPARE_ITEMS);
    const nextParams = new URLSearchParams(searchParams);
    if (trimmed.length > 0) {
      nextParams.set("keys", trimmed.join(","));
    } else {
      nextParams.delete("keys");
    }
    setSearchParams(nextParams, { replace: true });

    const productByKey = new Map(
      products.map((product) => [product.product_key, product]),
    );
    saveCompareItems(
      trimmed.map((key) => {
        const product = productByKey.get(key);
        return {
          key,
          label: product ? formatProductName(product) : key,
        };
      }),
    );
  };

  const handleAdd = (productKey: string) => {
    if (
      selectedKeys.includes(productKey) ||
      selectedKeys.length >= MAX_COMPARE_ITEMS
    ) {
      return;
    }
    syncKeys([...selectedKeys, productKey]);
  };

  const handleRemove = (productKey: string) => {
    syncKeys(selectedKeys.filter((key) => key !== productKey));
  };

  const handleClear = () => {
    syncKeys([]);
  };

  const canCompare = selectedKeys.length >= MIN_COMPARE_ITEMS;

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-medium tracking-wide text-accent uppercase">
            Karşılaştırma Stüdyosu
          </p>
          <h1 className="text-3xl font-medium tracking-tight text-ink sm:text-4xl">
            Telefonları Yan Yana Karşılaştır
          </h1>
          <p className="mt-1 text-sm text-ink-muted">
            2 ile 4 telefonu tek tutarlı veritabanı anlık görüntüsüyle fiyat,
            dip/zirve ve zaman serisi üzerinden kıyaslayın.
          </p>
        </div>
        {compareQuery.data && (
          <p className="text-xs text-ink-muted tabular-nums">
            Anlık görüntü:{" "}
            {formatIstanbulTime(compareQuery.data.generated_at, {
              includeSeconds: false,
            })}
          </p>
        )}
      </header>

      {parsed.droppedCount > 0 && (
        <div
          role="status"
          className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-2.5 text-xs text-amber-900 dark:border-amber-900/70 dark:bg-amber-950/40 dark:text-amber-200"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            URL parametresindeki {parsed.droppedCount} geçersiz, tekrarlanan
            veya 4 sınırını aşan kayıt dışarıda bırakıldı.
          </span>
        </div>
      )}

      <CompareSelector
        selectedKeys={selectedKeys}
        products={products}
        isLoadingProducts={productsQuery.isLoading}
        onAdd={(key) => handleAdd(key)}
        onRemove={handleRemove}
        onClear={handleClear}
      />

      {!canCompare && (
        <Card className="flex flex-col items-center justify-center gap-3 py-12 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-surface-muted text-accent">
            <GitCompareArrows className="h-6 w-6" aria-hidden="true" />
          </div>
          <div className="max-w-md space-y-1">
            <h2 className="text-lg font-medium text-ink">
              Karşılaştırma için en az {MIN_COMPARE_ITEMS} telefon seçin
            </h2>
            <p className="text-sm text-ink-muted">
              Yukarıdaki arama kutusundan telefon ekleyebilir ya da ana sayfada
              karşılaştırma kutucuklarını işaretleyip buraya gelebilirsiniz.
            </p>
          </div>
        </Card>
      )}

      {canCompare && compareQuery.isLoading && (
        <div
          aria-label="Karşılaştırma verileri yükleniyor"
          className="space-y-4"
        >
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
            {selectedKeys.map((key) => (
              <div
                key={key}
                className="h-60 animate-pulse rounded-2xl border border-border-subtle bg-surface-elevated"
              />
            ))}
          </div>
          <div className="h-96 animate-pulse rounded-2xl border border-border-subtle bg-surface-elevated" />
        </div>
      )}

      {canCompare && compareQuery.isError && (
        <div className="space-y-3">
          <ErrorNotice
            title="Karşılaştırma verileri alınamadı"
            error={compareQuery.error}
            onRetry={() => {
              void compareQuery.refetch();
            }}
          />
          {compareQuery.error.code === "product_not_found" && (
            <button
              type="button"
              onClick={handleClear}
              className="rounded-lg border border-border-subtle bg-surface-elevated px-3 py-1.5 text-xs font-medium text-ink transition hover:border-accent hover:text-accent"
            >
              Geçersiz seçimi temizle
            </button>
          )}
        </div>
      )}

      {canCompare && compareQuery.data && (
        <>
          <CompareSummarySection items={compareQuery.data.items} />
          <CompareChart
            items={compareQuery.data.items}
            historyDays={historyDays}
            onHistoryDaysChange={setHistoryDays}
            isFetching={compareQuery.isFetching}
          />
        </>
      )}
    </div>
  );
}
