import { Award, Download, ExternalLink } from "lucide-react";
import { Link } from "react-router";

import type { ProductResponse } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { buildComparisonCsv, downloadCsv } from "../../lib/csv";
import {
  EMPTY_VALUE,
  formatMoney,
  formatNumber,
  formatPercent,
  formatProductName,
  formatReasons,
  getFreshness,
} from "../../lib/format";
import { PlatformBadge, StateBadge } from "../overview/ProductBadges";
import { findCheapestOffer } from "./compareHelpers";

export interface CompareSummarySectionProps {
  items: readonly ProductResponse[];
}

export function CompareSummarySection({ items }: CompareSummarySectionProps) {
  const { cheapestPrice, cheapestKeys } = findCheapestOffer(items);

  const handleDownloadCsv = () => {
    const csv = buildComparisonCsv(items);
    downloadCsv("telefon_karsilastirma.csv", csv);
  };

  return (
    <section className="space-y-4" aria-label="Yan yana özet karşılaştırma">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-ink">
            Yan Yana Özet Karşılaştırma
          </h2>
          <p className="text-xs text-ink-muted">
            Güncel en ucuz fiyat, 30 günlük dip, kapsam zirvesi ve değişkenlik
            aynı veritabanı anlık görüntüsünden okunur.
          </p>
        </div>
        <button
          type="button"
          onClick={handleDownloadCsv}
          className="inline-flex items-center gap-1.5 self-start rounded-lg border border-border-subtle bg-surface-elevated px-3 py-1.5 text-xs font-medium text-ink transition hover:border-accent hover:text-accent sm:self-auto"
        >
          <Download className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Karşılaştırma CSV indir</span>
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {items.map((item) => {
          const name = formatProductName(item.product);
          const offer = item.best_offer;
          const isCheapest = cheapestKeys.has(item.product.product_key);
          const offerPrice = offer?.current_price ?? null;
          const diffFromCheapest =
            offerPrice != null && cheapestPrice != null && !isCheapest
              ? offerPrice - cheapestPrice
              : null;
          const diffPct =
            diffFromCheapest != null &&
            cheapestPrice != null &&
            cheapestPrice > 0
              ? (diffFromCheapest / cheapestPrice) * 100
              : null;
          const freshness = getFreshness(offer?.checked_at ?? null);
          const stats = item.statistics;
          const coverage =
            item.current != null
              ? `${item.current.answered_pages}/${item.current.planned_pages}`
              : "0/0";

          return (
            <Card
              key={item.product.product_key}
              className={`flex flex-col justify-between space-y-4 ${
                isCheapest
                  ? "border-emerald-300 ring-1 ring-emerald-200 dark:border-emerald-800 dark:ring-emerald-900/60"
                  : ""
              }`}
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <Link
                    to={`/telefon/${item.product.product_key}`}
                    className="text-sm font-semibold text-ink transition hover:text-accent hover:underline"
                  >
                    {name}
                  </Link>
                  <StateBadge state={item.state} />
                </div>

                {isCheapest && (
                  <Badge tone="success">
                    <Award className="h-3 w-3" aria-hidden="true" />
                    <span>En ucuz seçenek</span>
                  </Badge>
                )}

                <div>
                  <p className="text-2xl font-bold tracking-tight text-ink tabular-nums">
                    {formatMoney(offer?.current_price)}
                  </p>
                  {diffFromCheapest != null && diffPct != null ? (
                    <p className="mt-0.5 text-xs text-ink-muted tabular-nums">
                      En ucuza göre{" "}
                      <span className="font-medium text-ink">
                        {formatMoney(diffFromCheapest, { signed: true })} (
                        {formatPercent(diffPct, { signed: true })})
                      </span>
                    </p>
                  ) : (
                    <p className="mt-0.5 text-xs text-ink-muted">
                      {freshness ? freshness.label : "Güncel teklif yok"}
                    </p>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <PlatformBadge
                    platform={offer?.platform ?? null}
                    platformName={offer?.platform_name ?? null}
                  />
                  {offer?.seller_name && (
                    <span className="truncate text-xs text-ink-muted">
                      {offer.seller_name}
                    </span>
                  )}
                </div>

                <dl className="grid grid-cols-2 gap-x-3 gap-y-2 border-t border-border-subtle pt-3 text-xs">
                  <div>
                    <dt className="text-ink-muted">30g dip</dt>
                    <dd
                      className="font-medium text-ink tabular-nums"
                      title={
                        stats.low_30d.value == null
                          ? formatReasons(stats.low_30d.reasons)
                          : undefined
                      }
                    >
                      {formatMoney(stats.low_30d.value)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Kapsam zirvesi</dt>
                    <dd
                      className="font-medium text-ink tabular-nums"
                      title={
                        stats.high_in_scope.value == null
                          ? formatReasons(stats.high_in_scope.reasons)
                          : undefined
                      }
                    >
                      {formatMoney(stats.high_in_scope.value)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">30g değişkenlik</dt>
                    <dd
                      className="font-medium text-ink tabular-nums"
                      title={
                        stats.volatility_30d.value == null
                          ? formatReasons(stats.volatility_30d.reasons)
                          : `${stats.volatility_30d.transitions} geçiş · ${stats.volatility_30d.days} gün`
                      }
                    >
                      {stats.volatility_30d.value != null
                        ? formatPercent(stats.volatility_30d.value, {
                            decimals: 2,
                          })
                        : EMPTY_VALUE}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Kapsam</dt>
                    <dd className="font-medium text-ink tabular-nums">
                      {coverage}
                      {item.current?.partial ? " (kısmi)" : ""}
                    </dd>
                  </div>
                </dl>
              </div>

              <div className="flex items-center justify-between border-t border-border-subtle pt-3 text-xs">
                <span className="text-ink-muted tabular-nums">
                  {formatNumber(item.history.length, 0)} tur gözlemi
                </span>
                <Link
                  to={`/telefon/${item.product.product_key}`}
                  className="inline-flex items-center gap-1 font-medium text-accent hover:underline"
                >
                  <span>Detaya git</span>
                  <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </Link>
              </div>
            </Card>
          );
        })}
      </div>
    </section>
  );
}
