import { ArrowRight, Flame, Sparkles } from "lucide-react";
import { Link } from "react-router";

import type { OverviewResponse, ProductSummaryItem } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  formatMoney,
  formatPercent,
  formatProductName,
} from "../../lib/format";
import { PlatformBadge } from "./ProductBadges";

export interface DealsShowcaseProps {
  overview: OverviewResponse | undefined;
  isPending: boolean;
}

function DealRow({
  item,
  mode,
}: {
  item: ProductSummaryItem;
  mode: "drop" | "near_low";
}) {
  const name = formatProductName(item.product);
  const aboveLowPct =
    item.best_price != null &&
    item.low_30d_price != null &&
    item.low_30d_price > 0
      ? Math.max(
          0,
          ((item.best_price - item.low_30d_price) / item.low_30d_price) * 100,
        )
      : null;

  return (
    <li>
      <Link
        to={`/telefon/${encodeURIComponent(item.product.product_key)}`}
        className="group flex items-center justify-between gap-3 rounded-xl border border-transparent px-3 py-2.5 transition-colors hover:border-border-subtle hover:bg-surface-muted dark:border-border-subtle dark:bg-surface-muted dark:hover:border-ink-muted/40"
      >
        <div className="min-w-0 space-y-1">
          <div className="flex items-center gap-2">
            <span className="truncate text-sm font-medium text-ink group-hover:text-accent">
              {name}
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-1.5 text-xs text-ink-muted">
            <PlatformBadge
              platform={item.platform}
              platformName={item.platform_name}
            />
            {mode === "drop" && item.previous_best_price != null ? (
              <span className="tabular-nums line-through">
                {formatMoney(item.previous_best_price)}
              </span>
            ) : null}
            {mode === "near_low" && item.low_30d_price != null ? (
              <span className="tabular-nums">
                30g dip: {formatMoney(item.low_30d_price)}
              </span>
            ) : null}
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2.5">
          <div className="text-right tabular-nums">
            <div className="text-sm font-semibold text-ink">
              {formatMoney(item.best_price)}
            </div>
            {mode === "drop" && item.price_change_pct != null ? (
              <Badge tone="success" className="mt-0.5 tabular-nums">
                {formatPercent(item.price_change_pct, { signed: true })}
              </Badge>
            ) : null}
            {mode === "near_low" && aboveLowPct != null ? (
              <Badge
                tone={aboveLowPct <= 0.05 ? "success" : "info"}
                className="mt-0.5 tabular-nums"
              >
                {aboveLowPct <= 0.05
                  ? "30g dipte"
                  : formatPercent(aboveLowPct, { signed: true })}
              </Badge>
            ) : null}
          </div>
          <ArrowRight
            className="h-4 w-4 text-ink-muted transition-transform group-hover:translate-x-0.5 group-hover:text-accent"
            aria-hidden="true"
          />
        </div>
      </Link>
    </li>
  );
}

function DealsSkeleton() {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {[0, 1].map((col) => (
        <Card key={col} className="space-y-3">
          <div className="h-5 w-44 animate-pulse rounded bg-surface-muted" />
          <div className="space-y-2">
            {Array.from({ length: 3 }, (_, row) => (
              <div
                key={row}
                className="h-12 w-full animate-pulse rounded-xl bg-surface-muted"
              />
            ))}
          </div>
        </Card>
      ))}
    </div>
  );
}

export function DealsShowcase({ overview, isPending }: DealsShowcaseProps) {
  if (isPending || !overview) {
    return <DealsSkeleton />;
  }

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
              <Flame className="h-4 w-4 text-positive" aria-hidden="true" />
              <span>En Çok Düşenler</span>
            </h2>
            <p className="mt-0.5 text-xs text-ink-muted">
              Önceki karşılaştırılabilir tura göre en büyük yüzde düşüşler
            </p>
          </div>
          <Badge tone="neutral" className="tabular-nums">
            İlk {overview.top_drops.length}
          </Badge>
        </div>

        {overview.top_drops.length > 0 ? (
          <ul className="divide-y divide-border-subtle/70 dark:space-y-2 dark:divide-y-0">
            {overview.top_drops.map((item) => (
              <DealRow key={item.product.product_key} item={item} mode="drop" />
            ))}
          </ul>
        ) : (
          <p className="rounded-xl bg-surface-muted/60 px-4 py-6 text-center text-sm text-ink-muted">
            Son karşılaştırılabilir turda fiyatı düşen telefon bulunmuyor.
          </p>
        )}
      </Card>

      <Card className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
              <Sparkles className="h-4 w-4 text-accent" aria-hidden="true" />
              <span>30 Günlük Dibe En Yakınlar</span>
            </h2>
            <p className="mt-0.5 text-xs text-ink-muted">
              Tam kapsamlı 30 günlük dip fiyatına oransal olarak en yakın
              teklifler
            </p>
          </div>
          <Badge tone="neutral" className="tabular-nums">
            İlk {overview.near_low.length}
          </Badge>
        </div>

        {overview.near_low.length > 0 ? (
          <ul className="divide-y divide-border-subtle/70 dark:space-y-2 dark:divide-y-0">
            {overview.near_low.map((item) => (
              <DealRow
                key={item.product.product_key}
                item={item}
                mode="near_low"
              />
            ))}
          </ul>
        ) : (
          <p className="rounded-xl bg-surface-muted/60 px-4 py-6 text-center text-sm text-ink-muted">
            30 günlük dip verisi oluşan aktif teklif henüz yok.
          </p>
        )}
      </Card>
    </div>
  );
}
