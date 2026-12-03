import { Clock, SearchX } from "lucide-react";
import { Link } from "react-router";

import type { ProductSummaryItem } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { MAX_COMPARE_ITEMS } from "../../lib/compareStorage";
import {
  EMPTY_VALUE,
  formatIstanbulTime,
  formatMoney,
  formatProductName,
  getFreshness,
} from "../../lib/format";
import type { CatalogViewMode } from "./catalogParams";
import {
  DeltaBadge,
  NearLowIndicator,
  PlatformBadge,
  StateBadge,
} from "./ProductBadges";

export { MAX_COMPARE_ITEMS };

export interface CatalogViewProps {
  items: readonly ProductSummaryItem[];
  view: CatalogViewMode;
  isPending: boolean;
  selectedKeys: readonly string[];
  onToggleCompare: (productKey: string) => void;
  onResetFilters?: () => void;
}

function FreshnessCell({ item }: { item: ProductSummaryItem }) {
  const freshness = getFreshness(item.checked_at);
  const fullTime = formatIstanbulTime(item.checked_at);

  return (
    <div className="space-y-1 text-xs tabular-nums">
      {freshness ? (
        freshness.isStale ? (
          <Badge tone="warning" title={`Son kontrol: ${fullTime}`}>
            <Clock className="h-3 w-3" aria-hidden="true" />
            <span>{freshness.label}</span>
          </Badge>
        ) : (
          <span className="text-ink-muted" title={`Son kontrol: ${fullTime}`}>
            {freshness.relativeLabel}
          </span>
        )
      ) : (
        <span className="text-ink-muted">{EMPTY_VALUE}</span>
      )}
      <div className="flex items-center gap-1.5 text-ink-muted">
        <span>
          {item.answered_pages}/{item.planned_pages} sayfa
        </span>
        {item.partial ? (
          <span
            className="text-amber-700 dark:text-amber-400"
            title="Son turda planlanan tüm sayfalar cevaplanmadı."
          >
            · Kısmi
          </span>
        ) : null}
      </div>
    </div>
  );
}

function CatalogSkeleton({ view }: { view: CatalogViewMode }) {
  if (view === "cards") {
    return (
      <div
        aria-label="Katalog kartları yükleniyor"
        className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
      >
        {Array.from({ length: 6 }, (_, index) => (
          <Card key={index} className="space-y-3">
            <div className="h-5 w-40 animate-pulse rounded bg-surface-muted" />
            <div className="h-7 w-28 animate-pulse rounded bg-surface-muted" />
            <div className="h-4 w-full animate-pulse rounded bg-surface-muted" />
          </Card>
        ))}
      </div>
    );
  }

  return (
    <Card className="space-y-3">
      {Array.from({ length: 6 }, (_, index) => (
        <div
          key={index}
          className="h-11 w-full animate-pulse rounded-lg bg-surface-muted"
        />
      ))}
    </Card>
  );
}

export function CatalogView({
  items,
  view,
  isPending,
  selectedKeys,
  onToggleCompare,
  onResetFilters,
}: CatalogViewProps) {
  if (isPending) {
    return <CatalogSkeleton view={view} />;
  }

  if (items.length === 0) {
    return (
      <Card className="flex flex-col items-center gap-3 py-12 text-center">
        <SearchX className="h-8 w-8 text-ink-muted" aria-hidden="true" />
        <div className="space-y-1">
          <h3 className="text-base font-semibold text-ink">
            Filtrelere uyan telefon bulunamadı
          </h3>
          <p className="text-sm text-ink-muted">
            Arama terimini genişletebilir veya aktif filtreleri
            temizleyebilirsiniz.
          </p>
        </div>
        {onResetFilters ? (
          <button
            type="button"
            onClick={onResetFilters}
            className="rounded-lg border border-border-subtle bg-surface px-4 py-2 text-xs font-medium text-ink transition-colors hover:bg-surface-muted"
          >
            Filtreleri Temizle
          </button>
        ) : null}
      </Card>
    );
  }

  const selectedSet = new Set(selectedKeys);
  const limitReached = selectedKeys.length >= MAX_COMPARE_ITEMS;

  if (view === "cards") {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((item) => {
          const key = item.product.product_key;
          const name = formatProductName(item.product);
          const isSelected = selectedSet.has(key);
          const disabled = !isSelected && limitReached;

          return (
            <Card
              key={key}
              className={`flex flex-col justify-between gap-4 transition-colors ${
                isSelected ? "border-accent ring-1 ring-accent/30" : ""
              }`}
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <Link
                      to={`/telefon/${encodeURIComponent(key)}`}
                      className="block truncate text-sm font-semibold text-ink hover:text-accent"
                    >
                      {name}
                    </Link>
                    <p className="mt-0.5 truncate text-xs text-ink-muted">
                      {item.seller_name ?? "Satıcı bilgisi yok"}
                      {item.stock_status ? ` · ${item.stock_status}` : ""}
                    </p>
                  </div>
                  <StateBadge state={item.state} />
                </div>

                <div className="flex items-baseline justify-between gap-2">
                  <div className="tabular-nums">
                    <div className="text-xl font-semibold tracking-tight text-ink">
                      {formatMoney(item.best_price)}
                    </div>
                    {item.comparable_with_previous &&
                    item.previous_best_price != null &&
                    item.previous_best_price !== item.best_price ? (
                      <div className="text-xs text-ink-muted line-through">
                        {formatMoney(item.previous_best_price)}
                      </div>
                    ) : null}
                  </div>
                  <div className="flex items-center gap-1.5">
                    <DeltaBadge item={item} />
                    <PlatformBadge
                      platform={item.platform}
                      platformName={item.platform_name}
                    />
                  </div>
                </div>

                <NearLowIndicator
                  bestPrice={item.best_price}
                  low30dPrice={item.low_30d_price}
                />
              </div>

              <div className="flex items-center justify-between gap-2 border-t border-border-subtle pt-3">
                <FreshnessCell item={item} />
                <label
                  className={`inline-flex items-center gap-1.5 text-xs font-medium ${
                    disabled
                      ? "cursor-not-allowed text-ink-muted/60"
                      : "cursor-pointer text-ink"
                  }`}
                  title={
                    disabled
                      ? `En fazla ${MAX_COMPARE_ITEMS} telefon karşılaştırılabilir.`
                      : "Karşılaştırma sepetine ekle"
                  }
                >
                  <input
                    type="checkbox"
                    checked={isSelected}
                    disabled={disabled}
                    onChange={() => onToggleCompare(key)}
                    aria-label={`${name} karşılaştırmaya ekle`}
                    className="h-4 w-4 rounded border-border-subtle accent-accent"
                  />
                  <span>Karşılaştır</span>
                </label>
              </div>
            </Card>
          );
        })}
      </div>
    );
  }

  return (
    <Card className="overflow-hidden p-0">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[820px] border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-border-subtle bg-surface-muted/60 text-xs font-semibold text-ink-muted">
              <th className="w-12 px-4 py-3 text-center">Seç</th>
              <th className="px-4 py-3">Telefon</th>
              <th className="px-4 py-3">Durum</th>
              <th className="px-4 py-3">Platform</th>
              <th className="px-4 py-3 text-right">En Ucuz Fiyat</th>
              <th className="px-4 py-3 text-right">Değişim</th>
              <th className="px-4 py-3">30g Dibe Yakınlık</th>
              <th className="px-4 py-3">Tazelik & Kapsam</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-subtle">
            {items.map((item) => {
              const key = item.product.product_key;
              const name = formatProductName(item.product);
              const isSelected = selectedSet.has(key);
              const disabled = !isSelected && limitReached;

              return (
                <tr
                  key={key}
                  className={`transition-colors hover:bg-surface-muted/50 ${
                    isSelected ? "bg-accent-soft/40" : ""
                  }`}
                >
                  <td className="px-4 py-3 text-center">
                    <input
                      type="checkbox"
                      checked={isSelected}
                      disabled={disabled}
                      onChange={() => onToggleCompare(key)}
                      aria-label={`${name} karşılaştırmaya ekle`}
                      title={
                        disabled
                          ? `En fazla ${MAX_COMPARE_ITEMS} telefon karşılaştırılabilir.`
                          : "Karşılaştırmaya ekle"
                      }
                      className="h-4 w-4 cursor-pointer rounded border-border-subtle accent-accent disabled:cursor-not-allowed"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <Link
                      to={`/telefon/${encodeURIComponent(key)}`}
                      className="font-medium text-ink hover:text-accent"
                    >
                      {name}
                    </Link>
                    <div className="mt-0.5 text-xs text-ink-muted">
                      {item.seller_name ?? EMPTY_VALUE}
                      {item.stock_status ? ` · ${item.stock_status}` : ""}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <StateBadge state={item.state} />
                  </td>
                  <td className="px-4 py-3">
                    <PlatformBadge
                      platform={item.platform}
                      platformName={item.platform_name}
                    />
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums">
                    <div className="font-semibold text-ink">
                      {formatMoney(item.best_price)}
                    </div>
                    {item.comparable_with_previous &&
                    item.previous_best_price != null &&
                    item.previous_best_price !== item.best_price ? (
                      <div className="text-xs text-ink-muted line-through">
                        {formatMoney(item.previous_best_price)}
                      </div>
                    ) : null}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <DeltaBadge item={item} />
                  </td>
                  <td className="px-4 py-3">
                    <NearLowIndicator
                      bestPrice={item.best_price}
                      low30dPrice={item.low_30d_price}
                    />
                  </td>
                  <td className="px-4 py-3">
                    <FreshnessCell item={item} />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
