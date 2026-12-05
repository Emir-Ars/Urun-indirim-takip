import { ExternalLink, Scale, Star } from "lucide-react";

import type { ListingResponse } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { formatMoney, formatPercent, formatRating } from "../../lib/format";
import { PlatformBadge } from "../overview/ProductBadges";
import {
  buildPlatformSummaries,
  describeOfferLink,
  getSafeMarketplaceUrl,
} from "./productHelpers";

export interface PlatformComparisonCardProps {
  checks: readonly ListingResponse[];
  overallBestKurus: number | null;
}

export function PlatformComparisonCard({
  checks,
  overallBestKurus,
}: PlatformComparisonCardProps) {
  const summaries = buildPlatformSummaries(checks, overallBestKurus);

  return (
    <Card className="flex flex-col justify-between gap-4">
      <div className="space-y-1">
        <h2 className="flex items-center gap-2 text-base font-semibold tracking-tight text-ink">
          <Scale className="h-4 w-4 text-accent" aria-hidden="true" />
          <span>Platform Karşılaştırması</span>
        </h2>
        <p className="text-xs text-ink-muted">
          Son turda Trendyol ve Hepsiburada&apos;daki en ucuz tekliflerin
          karşılaştırması
        </p>
      </div>

      {summaries.length === 0 ? (
        <p className="rounded-xl bg-surface-muted/60 px-4 py-8 text-center text-sm text-ink-muted">
          Bu telefon için kayıtlı pazaryeri kontrolü bulunmuyor.
        </p>
      ) : (
        <div className="space-y-3">
          {summaries.map((summary) => {
            const best = summary.bestOffer;
            const isCheapest =
              best != null &&
              summary.diffFromOverallKurus != null &&
              summary.diffFromOverallKurus === 0;
            const bestUrl = getSafeMarketplaceUrl(best?.offer_url ?? best?.url);

            return (
              <div
                key={summary.platform}
                className={`rounded-xl border p-4 transition-colors ${
                  isCheapest
                    ? "border-emerald-300/80 bg-emerald-50/40 dark:border-emerald-800/70 dark:bg-emerald-950/20"
                    : "border-border-subtle bg-surface"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <PlatformBadge
                    platform={summary.platform}
                    platformName={summary.platformName}
                  />
                  {isCheapest ? (
                    <Badge tone="success">En ucuz platform</Badge>
                  ) : summary.diffFromOverallKurus != null &&
                    summary.diffFromOverallPct != null ? (
                    <Badge tone="neutral" className="tabular-nums">
                      {formatMoney(summary.diffFromOverallKurus, {
                        signed: true,
                      })}{" "}
                      (
                      {formatPercent(summary.diffFromOverallPct, {
                        signed: true,
                      })}
                      )
                    </Badge>
                  ) : (
                    <Badge tone="warning">Aktif teklif yok</Badge>
                  )}
                </div>

                <div className="mt-3 flex items-baseline justify-between gap-3">
                  <span className="tabular-nums text-2xl font-semibold tracking-tight text-ink">
                    {best ? formatMoney(best.current_price) : "—"}
                  </span>
                  {bestUrl && best ? (
                    <a
                      href={bestUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      title={describeOfferLink(best)}
                      className="inline-flex items-center gap-1 text-xs font-medium text-accent hover:underline"
                    >
                      <span>Teklife git</span>
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                  ) : null}
                </div>

                {best ? (
                  <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-muted">
                    <span>
                      Satıcı:{" "}
                      <strong className="font-medium text-ink">
                        {best.seller_name ?? "Bilinmiyor"}
                      </strong>
                    </span>
                    {best.seller_rating != null ? (
                      <span className="inline-flex items-center gap-1 tabular-nums">
                        <Star
                          className="h-3 w-3 text-amber-500"
                          aria-hidden="true"
                        />
                        {formatRating(
                          best.seller_rating,
                          best.seller_rating_scale,
                        )}
                      </span>
                    ) : null}
                  </div>
                ) : null}

                <p className="mt-2 text-[11px] text-ink-muted tabular-nums">
                  {summary.offerPages} teklif · {summary.soldOutPages} tükendi ·{" "}
                  {summary.errorPages} hata ({summary.totalPages} sayfa)
                </p>
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}
