import { ArrowLeft, Store } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import { useProduct } from "../api";
import { Card } from "../components/ui/Card";
import { CompareTray } from "../features/overview/CompareTray";
import { ErrorNotice } from "../features/overview/ProductBadges";
import { CimriHistoryChart } from "../features/product/CimriHistoryChart";
import { ListingsTable } from "../features/product/ListingsTable";
import { PlatformComparisonCard } from "../features/product/PlatformComparisonCard";
import { PredictionCard } from "../features/product/PredictionCard";
import { PriceHistoryChart } from "../features/product/PriceHistoryChart";
import { ProductHero } from "../features/product/ProductHero";
import {
  loadCompareItems,
  MAX_COMPARE_ITEMS,
  saveCompareItems,
  toggleCompareItem,
  type CompareTrayItem,
} from "../lib/compareStorage";
import { formatProductName } from "../lib/format";

function ProductDetailSkeleton() {
  return (
    <div aria-label="Telefon detayı yükleniyor" className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="space-y-4 lg:col-span-7">
          <div className="h-5 w-44 animate-pulse rounded bg-surface-muted" />
          <div className="h-9 w-72 animate-pulse rounded bg-surface-muted" />
          <div className="h-12 w-48 animate-pulse rounded bg-surface-muted" />
          <div className="h-20 w-full animate-pulse rounded-xl bg-surface-muted" />
        </Card>
        <Card className="space-y-3 lg:col-span-5">
          <div className="h-5 w-40 animate-pulse rounded bg-surface-muted" />
          <div className="h-28 w-full animate-pulse rounded-xl bg-surface-muted" />
          <div className="h-28 w-full animate-pulse rounded-xl bg-surface-muted" />
        </Card>
      </div>
      <Card className="h-80 animate-pulse bg-surface-muted/40">
        <span className="sr-only">Grafik yükleniyor</span>
      </Card>
    </div>
  );
}

export function ProductDetailPage() {
  const { productKey = "" } = useParams();
  const [historyDays, setHistoryDays] = useState(30);
  const [cimriDays, setCimriDays] = useState(366);
  const [compareItems, setCompareItems] = useState<CompareTrayItem[]>(() =>
    loadCompareItems(),
  );

  const product = useProduct(productKey, {
    history_days: historyDays,
    cimri_days: cimriDays,
  });

  useEffect(() => {
    saveCompareItems(compareItems);
  }, [compareItems]);

  const handleToggleCompare = useCallback(() => {
    if (!product.data) {
      return;
    }
    const label = formatProductName(product.data.product);
    setCompareItems((prev) =>
      toggleCompareItem(prev, product.data.product.product_key, label),
    );
  }, [product.data]);

  const handleRemoveCompare = useCallback((key: string) => {
    setCompareItems((prev) => prev.filter((item) => item.key !== key));
  }, []);

  const handleClearCompare = useCallback(() => {
    setCompareItems([]);
  }, []);

  const isNotFound =
    product.isError &&
    (product.error.status === 404 ||
      product.error.code === "product_not_found");

  const isInCompare = compareItems.some((item) => item.key === productKey);
  const compareLimitReached = compareItems.length >= MAX_COMPARE_ITEMS;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-muted">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 font-medium text-ink-muted transition-colors hover:text-accent"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Genel Bakışa Dön</span>
        </Link>
        {product.data ? (
          <div className="flex items-center gap-3">
            <Link
              to={`/satici/${product.data.product.product_key}`}
              className="inline-flex items-center gap-1.5 font-medium text-ink-muted transition-colors hover:text-accent"
            >
              <Store className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Satıcı Simülatörü</span>
            </Link>
            <span className="font-mono text-[11px]">
              {product.data.product.product_key}
            </span>
          </div>
        ) : null}
      </div>

      {product.isPending ? (
        <ProductDetailSkeleton />
      ) : isNotFound ? (
        <Card className="mx-auto max-w-lg space-y-4 text-center">
          <p className="tabular-nums text-sm font-semibold text-accent">404</p>
          <h1 className="text-3xl font-medium tracking-tight text-ink sm:text-4xl">
            Telefon bulunamadı
          </h1>
          <p className="text-sm text-ink-muted">
            <code className="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-xs text-ink">
              {productKey || "—"}
            </code>{" "}
            anahtarına karşılık gelen etkin bir telefon kaydı bulunamadı.
          </p>
          <div>
            <Link
              to="/"
              className="inline-flex items-center rounded-lg bg-accent px-4 py-2 text-sm font-medium text-accent-ink transition-opacity hover:opacity-90"
            >
              Kataloğa Dön
            </Link>
          </div>
        </Card>
      ) : product.isError ? (
        <ErrorNotice
          title="Telefon detayı yüklenemedi"
          error={product.error}
          onRetry={() => {
            void product.refetch();
          }}
        />
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <ProductHero
                data={product.data}
                isInCompare={isInCompare}
                compareLimitReached={compareLimitReached}
                onToggleCompare={handleToggleCompare}
              />
            </div>
            <div className="lg:col-span-5">
              <PlatformComparisonCard
                checks={product.data.checks}
                overallBestKurus={
                  product.data.best_offer?.current_price ?? null
                }
              />
            </div>
          </div>

          <PriceHistoryChart
            productKey={product.data.product.product_key}
            history={product.data.history}
            statistics={product.data.statistics}
            days={historyDays}
            isFetching={product.isFetching}
            onChangeDays={setHistoryDays}
          />

          <CimriHistoryChart
            productKey={product.data.product.product_key}
            cimriHistory={product.data.cimri_history}
            days={cimriDays}
            isFetching={product.isFetching}
            onChangeDays={setCimriDays}
          />

          <ListingsTable
            productKey={product.data.product.product_key}
            checks={product.data.checks}
            bestListingId={product.data.best_offer?.listing_id ?? null}
          />
        </>
      )}

      {/* Tahmin kartı ürün detayından bağımsız yüklenir; yalnız 404 üründe gizlenir. */}
      <PredictionCard productKey={productKey} enabled={!isNotFound} />

      <CompareTray
        items={compareItems}
        onRemove={handleRemoveCompare}
        onClear={handleClearCompare}
      />
    </div>
  );
}
