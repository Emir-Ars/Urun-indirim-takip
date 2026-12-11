import { AlertCircle, RefreshCw, TrendingDown, TrendingUp } from "lucide-react";

import type { ApiError } from "../../api";
import type { ProductSummaryItem, SummaryState } from "../../api/types";
import { Badge, type BadgeTone } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  EMPTY_VALUE,
  formatMoney,
  formatPercent,
  STATE_LABELS,
} from "../../lib/format";

const STATE_TONE: Readonly<Record<SummaryState, BadgeTone>> = {
  offer: "success",
  sold_out: "warning",
  unverified: "danger",
  no_history: "neutral",
};

export function StateBadge({ state }: { state: SummaryState }) {
  return <Badge tone={STATE_TONE[state]}>{STATE_LABELS[state]}</Badge>;
}

export function PlatformBadge({
  platform,
  platformName,
}: {
  platform: string | null;
  platformName: string | null;
}) {
  if (!platformName) {
    return <span className="text-xs text-ink-muted">{EMPTY_VALUE}</span>;
  }
  const key = (platform ?? "").toLowerCase();
  const classes =
    key === "trendyol"
      ? "border-ty/22 bg-ty/10 text-ty-fg dark:border-ty/28 dark:bg-ty/14"
      : key === "hepsiburada"
        ? "border-hb/22 bg-hb/10 text-hb-fg dark:border-hb/28 dark:bg-hb/14"
        : "border-ink-muted/22 bg-ink-muted/10 text-ink-muted dark:border-ink-muted/28 dark:bg-ink-muted/14";

  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium ${classes}`}
    >
      {platformName}
    </span>
  );
}

export function DeltaBadge({ item }: { item: ProductSummaryItem }) {
  if (
    !item.comparable_with_previous ||
    item.price_change_kurus == null ||
    item.price_change_pct == null
  ) {
    return (
      <span
        className="text-xs text-ink-muted"
        title="Önceki turla aynı kapsamda karşılaştırılabilir veri bulunmuyor."
      >
        {EMPTY_VALUE}
      </span>
    );
  }

  const kurus = item.price_change_kurus;
  const pct = item.price_change_pct;
  const moneyText = formatMoney(kurus, { signed: true });
  const pctText = formatPercent(pct, { signed: true });

  if (kurus < 0) {
    return (
      <Badge
        tone="success"
        title={`Önceki karşılaştırılabilir tura göre ${moneyText} (${pctText})`}
        className="tabular-nums"
      >
        <TrendingDown className="h-3 w-3" aria-hidden="true" />
        <span>{pctText}</span>
      </Badge>
    );
  }
  if (kurus > 0) {
    return (
      <Badge
        tone="danger"
        title={`Önceki karşılaştırılabilir tura göre ${moneyText} (${pctText})`}
        className="tabular-nums"
      >
        <TrendingUp className="h-3 w-3" aria-hidden="true" />
        <span>{pctText}</span>
      </Badge>
    );
  }
  return (
    <Badge
      tone="neutral"
      title="Önceki karşılaştırılabilir tura göre fiyat değişmedi."
      className="tabular-nums"
    >
      %0,0
    </Badge>
  );
}

export function NearLowIndicator({
  bestPrice,
  low30dPrice,
}: {
  bestPrice: number | null;
  low30dPrice: number | null;
}) {
  if (bestPrice == null || low30dPrice == null || low30dPrice <= 0) {
    return <span className="text-xs text-ink-muted">{EMPTY_VALUE}</span>;
  }

  const abovePct = ((bestPrice - low30dPrice) / low30dPrice) * 100;
  const isAtLow = abovePct <= 0.05;
  // 30g dibe yakınlığı 0..100 arasında görselleştirir (%0 fark = tam yakınlık).
  const closeness = Math.max(
    8,
    Math.min(100, Math.round(100 - Math.max(0, abovePct) * 4)),
  );
  const barTone = isAtLow
    ? "bg-positive"
    : abovePct <= 3
      ? "bg-positive/55"
      : "bg-ink-muted/45";

  return (
    <div
      className="min-w-[120px] space-y-1"
      title={`30g dip: ${formatMoney(low30dPrice)} · Güncel fiyat dibin ${formatPercent(Math.max(0, abovePct), { signed: true })} üzerinde`}
    >
      <div className="flex items-center justify-between gap-2 text-xs tabular-nums">
        <span
          className={
            isAtLow ? "font-semibold text-positive-fg" : "font-medium text-ink"
          }
        >
          {isAtLow
            ? "30g dipte"
            : formatPercent(Math.max(0, abovePct), { signed: true })}
        </span>
        <span className="text-ink-muted">{formatMoney(low30dPrice)}</span>
      </div>
      <div
        aria-hidden="true"
        className="h-1.5 w-full overflow-hidden rounded-full bg-track"
      >
        <div
          className={`h-full rounded-full transition-all ${barTone}`}
          style={{ width: `${closeness}%` }}
        />
      </div>
    </div>
  );
}

export function ErrorNotice({
  title,
  error,
  onRetry,
}: {
  title: string;
  error: ApiError;
  onRetry?: () => void;
}) {
  return (
    <Card className="border-rose-200 bg-rose-50/70 dark:border-rose-900/70 dark:bg-rose-950/30">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <AlertCircle
            className="mt-0.5 h-5 w-5 shrink-0 text-rose-600 dark:text-rose-400"
            aria-hidden="true"
          />
          <div className="space-y-1">
            <h2 className="text-sm font-semibold text-rose-900 dark:text-rose-200">
              {title}
            </h2>
            <p className="text-sm text-rose-800 dark:text-rose-300">
              {error.message}
            </p>
            {error.requestId ? (
              <p className="font-mono text-xs text-rose-700/80 dark:text-rose-400/80">
                İstek kimliği: {error.requestId}
              </p>
            ) : null}
          </div>
        </div>
        {onRetry ? (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-rose-300 bg-white px-3 py-1.5 text-xs font-medium text-rose-800 transition-colors hover:bg-rose-100 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200 dark:hover:bg-rose-900/60"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Tekrar Dene</span>
          </button>
        ) : null}
      </div>
    </Card>
  );
}
