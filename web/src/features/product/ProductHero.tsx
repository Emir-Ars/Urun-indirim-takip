import {
  Check,
  Clock,
  ExternalLink,
  GitCompareArrows,
  TrendingDown,
  TrendingUp,
} from "lucide-react";

import type { ProductResponse } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  computeRangePosition,
  EMPTY_VALUE,
  formatIstanbulTime,
  formatMoney,
  formatNumber,
  formatPercent,
  formatPriceDelta,
  formatProductName,
  formatReasons,
  getFreshness,
} from "../../lib/format";
import { PlatformBadge, StateBadge } from "../overview/ProductBadges";
import { describeOfferLink, getSafeMarketplaceUrl } from "./productHelpers";

export interface ProductHeroProps {
  data: ProductResponse;
  isInCompare: boolean;
  compareLimitReached: boolean;
  onToggleCompare: () => void;
}

export function ProductHero({
  data,
  isInCompare,
  compareLimitReached,
  onToggleCompare,
}: ProductHeroProps) {
  const {
    product,
    state,
    current,
    best_offer: bestOffer,
    last_successful_offer: lastOffer,
    statistics,
  } = data;

  const title = formatProductName(product);
  const bestPrice = bestOffer?.current_price ?? null;
  const offerUrl = getSafeMarketplaceUrl(bestOffer?.offer_url);
  const checkedAt = bestOffer?.checked_at ?? current?.best_checked_at ?? null;
  const freshness = getFreshness(checkedAt);

  const hasComparableDelta =
    Boolean(current?.comparable_with_previous) &&
    current?.best_price != null &&
    current.previous_best_price != null;
  const deltaDiff =
    hasComparableDelta &&
    current?.best_price != null &&
    current.previous_best_price != null
      ? current.best_price - current.previous_best_price
      : null;

  const rangePos = computeRangePosition(
    bestPrice,
    statistics.low_30d.value,
    statistics.high_in_scope.value,
  );

  const compareDisabled = !isInCompare && compareLimitReached;

  return (
    <Card className="flex flex-col justify-between gap-5">
      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <StateBadge state={state} />
          {bestOffer ? (
            <PlatformBadge
              platform={bestOffer.platform}
              platformName={bestOffer.platform_name}
            />
          ) : null}
          {current?.partial ? (
            <Badge
              tone="warning"
              title="Son turda planlanan tüm sayfalar cevaplanmadı."
            >
              Kısmi kapsam ({current.answered_pages}/{current.planned_pages})
            </Badge>
          ) : current ? (
            <Badge tone="neutral" className="tabular-nums">
              Tam kapsam ({current.answered_pages}/{current.planned_pages})
            </Badge>
          ) : null}
          {freshness ? (
            <Badge
              tone={freshness.isStale ? "warning" : "neutral"}
              title={`Son kontrol (İstanbul): ${formatIstanbulTime(checkedAt)}`}
            >
              <Clock className="h-3 w-3" aria-hidden="true" />
              <span>{freshness.label}</span>
            </Badge>
          ) : null}
        </div>

        <div>
          <p className="text-xs font-medium tracking-wide text-ink-muted uppercase">
            {product.brand} · {product.storage_gb} GB
          </p>
          <h1 className="mt-0.5 text-2xl font-semibold tracking-tight text-ink sm:text-3xl">
            {title}
          </h1>
        </div>

        {bestPrice != null ? (
          <div className="space-y-2">
            <div className="flex flex-wrap items-baseline gap-3">
              <span className="tabular-nums text-3xl font-bold tracking-tight text-ink sm:text-4xl">
                {formatMoney(bestPrice)}
              </span>
              {bestOffer?.original_price != null &&
              bestOffer.original_price > bestPrice ? (
                <span className="tabular-nums text-base text-ink-muted line-through">
                  {formatMoney(bestOffer.original_price)}
                </span>
              ) : null}
            </div>

            {hasComparableDelta &&
            current?.best_price != null &&
            current.previous_best_price != null &&
            deltaDiff != null ? (
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <Badge
                  tone={
                    deltaDiff < 0
                      ? "success"
                      : deltaDiff > 0
                        ? "danger"
                        : "neutral"
                  }
                  className="tabular-nums"
                >
                  {deltaDiff < 0 ? (
                    <TrendingDown className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : deltaDiff > 0 ? (
                    <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : null}
                  <span>
                    {formatPriceDelta(
                      current.best_price,
                      current.previous_best_price,
                    )}
                  </span>
                </Badge>
                <span className="text-ink-muted">
                  Önceki karşılaştırılabilir tura göre
                </span>
              </div>
            ) : (
              <p className="text-xs text-ink-muted">
                Önceki turla aynı kapsamda karşılaştırılabilir fiyat farkı yok.
              </p>
            )}

            {bestOffer ? (
              <p className="text-xs text-ink-muted">
                En ucuz satıcı:{" "}
                <span className="font-medium text-ink">
                  {bestOffer.seller_name ?? "Bilinmiyor"}
                </span>
                {bestOffer.stock_status ? ` · ${bestOffer.stock_status}` : ""}
              </p>
            ) : null}
          </div>
        ) : (
          <div className="space-y-2 rounded-xl border border-border-subtle bg-surface-muted/60 p-4">
            <p className="text-sm font-medium text-ink">
              Bu telefon için son turda aktif teklif bulunamadı.
            </p>
            {lastOffer?.current_price != null ? (
              <p className="text-xs text-ink-muted tabular-nums">
                Son başarılı teklif:{" "}
                <strong className="text-ink">
                  {formatMoney(lastOffer.current_price)}
                </strong>{" "}
                ({lastOffer.platform_name} ·{" "}
                {formatIstanbulTime(lastOffer.checked_at, {
                  includeSeconds: false,
                })}
                )
              </p>
            ) : (
              <p className="text-xs text-ink-muted">
                Henüz kaydedilmiş başarılı teklif bulunmuyor.
              </p>
            )}
          </div>
        )}

        {rangePos &&
        statistics.low_30d.value != null &&
        statistics.high_in_scope.value != null ? (
          <div className="space-y-1.5 rounded-xl border border-border-subtle bg-surface p-3.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-ink">
                30g Dip – Kapsam Zirvesi Konumu
              </span>
              <span className="tabular-nums font-medium text-accent">
                {rangePos.aboveLowPct <= 0.05
                  ? "30g dipte"
                  : `Dibin ${formatPercent(rangePos.aboveLowPct, { signed: true })} üzerinde`}
              </span>
            </div>
            <div className="relative h-2 w-full rounded-full bg-surface-muted">
              <div
                className="h-full rounded-full bg-accent/35"
                style={{ width: `${Math.round(rangePos.ratio * 100)}%` }}
              />
              <span
                aria-hidden="true"
                className="absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-surface-elevated bg-accent shadow-xs"
                style={{ left: `${Math.round(rangePos.ratio * 100)}%` }}
              />
            </div>
            <div className="flex items-center justify-between text-xs text-ink-muted tabular-nums">
              <span>Dip: {formatMoney(statistics.low_30d.value)}</span>
              <span>Zirve: {formatMoney(statistics.high_in_scope.value)}</span>
            </div>
          </div>
        ) : null}

        <div className="grid gap-2.5 sm:grid-cols-3">
          <div className="rounded-xl border border-border-subtle bg-surface p-3">
            <p className="text-xs text-ink-muted">30g Dip</p>
            <p className="mt-1 tabular-nums text-sm font-semibold text-ink">
              {formatMoney(statistics.low_30d.value)}
            </p>
            {statistics.low_30d.value == null &&
            statistics.low_30d.reasons.length > 0 ? (
              <p className="mt-1 text-[11px] text-ink-muted">
                {formatReasons(statistics.low_30d.reasons)}
              </p>
            ) : null}
          </div>

          <div className="rounded-xl border border-border-subtle bg-surface p-3">
            <p className="text-xs text-ink-muted">Kapsam Zirvesi</p>
            <p className="mt-1 tabular-nums text-sm font-semibold text-ink">
              {formatMoney(statistics.high_in_scope.value)}
            </p>
            {statistics.high_in_scope.value == null &&
            statistics.high_in_scope.reasons.length > 0 ? (
              <p className="mt-1 text-[11px] text-ink-muted">
                {formatReasons(statistics.high_in_scope.reasons)}
              </p>
            ) : null}
          </div>

          <div className="rounded-xl border border-border-subtle bg-surface p-3">
            <p className="text-xs text-ink-muted">30g Değişkenlik</p>
            <p className="mt-1 tabular-nums text-sm font-semibold text-ink">
              {statistics.volatility_30d.value != null
                ? `%${formatNumber(statistics.volatility_30d.value, 2)}`
                : EMPTY_VALUE}
            </p>
            {statistics.volatility_30d.value == null &&
            statistics.volatility_30d.reasons.length > 0 ? (
              <p className="mt-1 text-[11px] text-ink-muted">
                {formatReasons(statistics.volatility_30d.reasons)}
              </p>
            ) : null}
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2.5 border-t border-border-subtle pt-4">
        {offerUrl && bestOffer ? (
          <a
            href={offerUrl}
            target="_blank"
            rel="noopener noreferrer"
            title={describeOfferLink(bestOffer)}
            className="inline-flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-white transition-opacity hover:opacity-90"
          >
            <span>Satıcıya Git</span>
            <ExternalLink className="h-4 w-4" aria-hidden="true" />
          </a>
        ) : null}

        <button
          type="button"
          onClick={onToggleCompare}
          disabled={compareDisabled}
          title={
            compareDisabled
              ? "En fazla 4 telefon karşılaştırılabilir."
              : undefined
          }
          className={`inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
            isInCompare
              ? "border-accent bg-accent-soft text-accent"
              : "border-border-subtle bg-surface text-ink hover:bg-surface-muted"
          }`}
        >
          {isInCompare ? (
            <>
              <Check className="h-4 w-4" aria-hidden="true" />
              <span>Karşılaştırmada (Çıkar)</span>
            </>
          ) : (
            <>
              <GitCompareArrows className="h-4 w-4" aria-hidden="true" />
              <span>Karşılaştırmaya Ekle</span>
            </>
          )}
        </button>
      </div>
    </Card>
  );
}
