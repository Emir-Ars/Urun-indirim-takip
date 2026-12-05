import { Download, ExternalLink, Star } from "lucide-react";
import { useMemo } from "react";

import type { ListingResponse } from "../../api/types";
import { Badge, type BadgeTone } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { buildChecksCsv, downloadCsv } from "../../lib/csv";
import {
  EMPTY_VALUE,
  formatIstanbulTime,
  formatMoney,
  formatRating,
  getOutcomeLabel,
} from "../../lib/format";
import { PlatformBadge } from "../overview/ProductBadges";
import {
  describeOfferLink,
  getSafeMarketplaceUrl,
  OFFER_LINK_NOTE,
  sortListingChecks,
} from "./productHelpers";

export interface ListingsTableProps {
  productKey: string;
  checks: readonly ListingResponse[];
  bestListingId: string | null;
}

function outcomeTone(outcome: ListingResponse["outcome"]): BadgeTone {
  if (outcome === "offer") return "success";
  if (outcome === "sold_out") return "warning";
  if (outcome === "error") return "danger";
  return "neutral";
}

function stockTone(stock: ListingResponse["stock_status"]): BadgeTone {
  if (stock === "Stokta Var") return "success";
  if (stock === "Kritik Stok") return "warning";
  if (stock === "Tükendi") return "danger";
  return "neutral";
}

export function ListingsTable({
  productKey,
  checks,
  bestListingId,
}: ListingsTableProps) {
  const ordered = useMemo(() => sortListingChecks(checks), [checks]);

  function handleExportCsv() {
    if (ordered.length === 0) {
      return;
    }
    const content = buildChecksCsv(ordered);
    downloadCsv(`${productKey}_sayfalar.csv`, content);
  }

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold tracking-tight text-ink">
            Takip Edilen Sayfalar ve Satıcılar
          </h2>
          <p className="text-xs text-ink-muted tabular-nums">
            Son turdaki {ordered.length} pazaryeri sayfası (en ucuz teklif en
            üstte)
          </p>
          <p className="text-xs text-ink-muted">
            Satıcı bağlantısı, Kontrol saatinde ölçülen satıcıyı açar.{" "}
            {OFFER_LINK_NOTE}
          </p>
        </div>

        <button
          type="button"
          onClick={handleExportCsv}
          disabled={ordered.length === 0}
          className="inline-flex h-8 items-center gap-1.5 self-start rounded-lg border border-border-subtle bg-surface px-3 text-xs font-medium text-ink transition-colors hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-45 sm:self-auto"
        >
          <Download className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Sayfalar CSV</span>
        </button>
      </div>

      {ordered.length === 0 ? (
        <p className="rounded-xl bg-surface-muted/60 px-4 py-8 text-center text-sm text-ink-muted">
          Bu telefon için kayıtlı sayfa kontrolü bulunmuyor.
        </p>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-border-subtle">
          <table className="w-full min-w-[820px] border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-border-subtle bg-surface-muted/60 text-xs font-semibold text-ink-muted">
                <th className="px-3.5 py-2.5">Platform</th>
                <th className="px-3.5 py-2.5">Sayfa / Renk</th>
                <th className="px-3.5 py-2.5">Sonuç</th>
                <th className="px-3.5 py-2.5 text-right">Fiyat</th>
                <th className="px-3.5 py-2.5">Satıcı & Puan</th>
                <th className="px-3.5 py-2.5">Stok</th>
                <th className="px-3.5 py-2.5">Kontrol (İstanbul)</th>
                <th className="px-3.5 py-2.5">Hata</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {ordered.map((check) => {
                const isBest =
                  bestListingId != null &&
                  check.listing_id === bestListingId &&
                  check.outcome === "offer";
                const linkUrl = getSafeMarketplaceUrl(
                  check.offer_url ?? check.url,
                );

                return (
                  <tr
                    key={check.listing_id}
                    className={`transition-colors hover:bg-surface-muted/50 ${
                      isBest ? "bg-emerald-50/50 dark:bg-emerald-950/20" : ""
                    }`}
                  >
                    <td className="px-3.5 py-3">
                      <div className="flex flex-col items-start gap-1">
                        <PlatformBadge
                          platform={check.platform}
                          platformName={check.platform_name}
                        />
                        {isBest ? (
                          <Badge tone="success">
                            <Star className="h-3 w-3" aria-hidden="true" />
                            <span>En ucuz</span>
                          </Badge>
                        ) : null}
                      </div>
                    </td>

                    <td className="px-3.5 py-3">
                      <div className="space-y-0.5">
                        {linkUrl ? (
                          <a
                            href={linkUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            title={describeOfferLink(check)}
                            className="inline-flex items-center gap-1 font-mono text-xs font-medium text-accent hover:underline"
                          >
                            <span>{check.listing_id}</span>
                            <ExternalLink
                              className="h-3 w-3"
                              aria-hidden="true"
                            />
                          </a>
                        ) : (
                          <span className="font-mono text-xs text-ink">
                            {check.listing_id}
                          </span>
                        )}
                        <div className="text-xs text-ink-muted">
                          {check.color || "Renk belirtilmemiş"}
                          {!check.listing_active ? " · Pasif" : ""}
                        </div>
                      </div>
                    </td>

                    <td className="px-3.5 py-3">
                      <Badge tone={outcomeTone(check.outcome)}>
                        {getOutcomeLabel(check.outcome)}
                      </Badge>
                    </td>

                    <td className="px-3.5 py-3 text-right tabular-nums">
                      <div className="font-semibold text-ink">
                        {formatMoney(check.current_price)}
                      </div>
                      {check.original_price != null &&
                      check.current_price != null &&
                      check.original_price > check.current_price ? (
                        <div className="text-xs text-ink-muted line-through">
                          {formatMoney(check.original_price)}
                        </div>
                      ) : null}
                    </td>

                    <td className="px-3.5 py-3">
                      <div className="text-xs font-medium text-ink">
                        {check.seller_name ?? EMPTY_VALUE}
                      </div>
                      {check.seller_rating != null ? (
                        <div className="mt-0.5 text-[11px] text-ink-muted tabular-nums">
                          Puan:{" "}
                          {formatRating(
                            check.seller_rating,
                            check.seller_rating_scale,
                          )}
                        </div>
                      ) : null}
                    </td>

                    <td className="px-3.5 py-3">
                      {check.stock_status ? (
                        <Badge tone={stockTone(check.stock_status)}>
                          {check.stock_status}
                        </Badge>
                      ) : (
                        <span className="text-xs text-ink-muted">
                          {EMPTY_VALUE}
                        </span>
                      )}
                    </td>

                    <td className="px-3.5 py-3 text-xs text-ink-muted tabular-nums">
                      {formatIstanbulTime(check.checked_at)}
                    </td>

                    <td className="px-3.5 py-3 font-mono text-xs text-ink-muted">
                      {check.error_code ?? EMPTY_VALUE}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
