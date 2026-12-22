import { BellRing, Pencil, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { useDeleteListing, useDismissAlert } from "../../api";
import type {
  SellerAlertResponse,
  SellerListingResponse,
  SellerOverviewItem,
} from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  formatInteger,
  formatIstanbulTime,
  formatMoney,
  formatPriceDelta,
  formatProductName,
} from "../../lib/format";
import {
  SEVERITY_LABELS,
  SEVERITY_TONES,
  SIMULATOR_PLATFORMS,
  STRATEGY_LABELS,
  type StrategyKey,
} from "./sellerHelpers";
import { alertDetail, alertLabel, sortAlerts } from "./portfolioHelpers";

const BUTTON_CLASS =
  "inline-flex h-8 items-center gap-1.5 rounded-lg border border-border-subtle bg-surface px-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-50";

export interface PortfolioSectionProps {
  listings: readonly SellerListingResponse[];
  alerts: readonly SellerAlertResponse[];
  overviewItems: readonly SellerOverviewItem[];
  selectedKey: string | null;
  /** Düzenlenen telefonun simülatörünü ekrana getirir. */
  onEdit: () => void;
  onDeleted: () => void;
}

function recommendedKurus(
  item: SellerOverviewItem | undefined,
  strategy: StrategyKey,
): number | null {
  if (!item) return null;
  return {
    fast: item.recommended_fast_kurus,
    balanced: item.recommended_balanced_kurus,
    margin: item.recommended_margin_kurus,
  }[strategy];
}

function AlertList({
  alerts,
  listings,
}: {
  alerts: readonly SellerAlertResponse[];
  listings: readonly SellerListingResponse[];
}) {
  const dismiss = useDismissAlert();
  return (
    <div className="space-y-2">
      <h3 className="flex items-center gap-1.5 text-sm font-medium text-ink">
        <BellRing className="h-4 w-4 text-warning" aria-hidden="true" />
        <span>Açık Uyarılar</span>
      </h3>
      <ul aria-label="Açık uyarılar" className="space-y-1.5">
        {sortAlerts(alerts).map((alert) => {
          const listing = listings.find((item) => item.id === alert.listing_id);
          const name = listing ? formatProductName(listing.product) : null;
          const label = alertLabel(alert);
          const detail = alertDetail(alert);
          return (
            <li
              key={alert.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-surface-muted/60 px-3 py-2 text-sm"
            >
              <span className="flex flex-wrap items-center gap-2">
                <Badge tone={SEVERITY_TONES[alert.severity]}>
                  {SEVERITY_LABELS[alert.severity]}
                </Badge>
                <span className="font-medium text-ink">{label}</span>
                <span className="text-xs text-ink-muted">
                  {name ? `${name} · ` : ""}
                  {formatIstanbulTime(alert.created_at, {
                    includeSeconds: false,
                  })}
                </span>
                {detail ? (
                  <span className="basis-full text-ink">{detail}</span>
                ) : null}
              </span>
              <button
                type="button"
                className={BUTTON_CLASS}
                disabled={dismiss.isPending}
                aria-label={`${name ? `${name}: ` : ""}${label} uyarısını kapat`}
                onClick={() => dismiss.mutate(alert.id)}
              >
                Kapat
              </button>
            </li>
          );
        })}
      </ul>
      {dismiss.isError ? (
        <p role="alert" className="text-xs text-danger-fg">
          Uyarı kapatılamadı: {dismiss.error.message}
        </p>
      ) : null}
    </div>
  );
}

export function PortfolioSection({
  listings,
  alerts,
  overviewItems,
  selectedKey,
  onEdit,
  onDeleted,
}: PortfolioSectionProps) {
  const [confirmingId, setConfirmingId] = useState<number | null>(null);
  const remove = useDeleteListing();

  return (
    <Card className="space-y-4">
      <div>
        <h2 className="text-lg font-medium tracking-tight text-ink">
          Portföyüm
        </h2>
        <p className="mt-0.5 text-xs text-ink-muted tabular-nums">
          {formatInteger(listings.length)} telefon · Güncel öneri varsayılan
          tarifeyle hesaplanır; kendi maliyetinizle görmek için telefonu
          düzenleyin.
        </p>
      </div>

      {alerts.length > 0 ? (
        <AlertList alerts={alerts} listings={listings} />
      ) : null}

      {listings.length === 0 ? (
        <p className="rounded-xl bg-surface-muted/60 px-4 py-6 text-center text-sm text-ink-muted">
          Portföyünüzde henüz telefon yok. Aşağıdan bir telefon seçin,
          simülatörde maliyetinizi girip “Portföye Kaydet”e basın.
        </p>
      ) : (
        <div className="max-h-[24rem] overflow-auto">
          <table
            aria-label="Portföyümdeki telefonlar"
            className="w-full min-w-[860px] text-left text-sm"
          >
            <thead className="sticky top-0 z-10 bg-surface text-xs text-ink-muted">
              <tr className="border-b border-border-subtle">
                <th scope="col" className="py-2 pr-3 font-medium">
                  Telefon
                </th>
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  Alış Maliyeti
                </th>
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  Hedef Fiyat
                </th>
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  En Ucuz Temiz Rakip
                </th>
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  Strateji · Güncel Öneri
                </th>
                <th scope="col" className="py-2 pl-3 text-right font-medium">
                  İşlemler
                </th>
              </tr>
            </thead>
            <tbody>
              {listings.map((listing) => {
                const key = listing.product.product_key;
                const name = formatProductName(listing.product);
                const item = overviewItems.find(
                  (entry) => entry.product.product_key === key,
                );
                const competitor = item?.market_min_kurus ?? null;
                const isSelected = key === selectedKey;
                const platform = SIMULATOR_PLATFORMS.find(
                  (entry) => entry.value && entry.value === listing.platform,
                );
                return (
                  <tr
                    key={listing.id}
                    aria-current={isSelected ? "true" : undefined}
                    className={`border-b border-border-subtle/70 ${isSelected ? "bg-accent-soft/70" : ""}`}
                  >
                    <td
                      className={`py-2.5 pr-3 ${isSelected ? "border-l-2 border-accent pl-2" : ""}`}
                    >
                      <span className="font-medium text-ink">{name}</span>
                      <span className="block text-[11px] text-ink-muted">
                        {platform?.label ?? "Tüm platformlar"}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums">
                      {formatMoney(listing.cost_inc_vat_kurus)}
                    </td>
                    <td className="px-3 py-2.5 text-right font-semibold text-ink tabular-nums">
                      {formatMoney(listing.target_price_kurus)}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums">
                      {formatMoney(competitor)}
                      {competitor != null ? (
                        <span className="block text-[11px] text-ink-muted">
                          Hedef farkı{" "}
                          {formatPriceDelta(
                            listing.target_price_kurus,
                            competitor,
                          )}
                        </span>
                      ) : null}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums">
                      {formatMoney(
                        recommendedKurus(item, listing.strategy_mode),
                      )}
                      <span className="block text-[11px] text-ink-muted">
                        {STRATEGY_LABELS[listing.strategy_mode]}
                      </span>
                    </td>
                    <td className="py-2.5 pl-3 text-right">
                      {confirmingId === listing.id ? (
                        <span className="inline-flex items-center gap-2">
                          <span className="text-xs text-ink-muted">
                            Portföyden çıkarılsın mı?
                          </span>
                          <button
                            type="button"
                            disabled={remove.isPending}
                            onClick={() =>
                              remove.mutate(listing, {
                                onSuccess: onDeleted,
                                onSettled: () => setConfirmingId(null),
                              })
                            }
                            className="inline-flex h-8 items-center rounded-lg bg-danger px-2.5 text-xs font-medium text-white transition-opacity hover:opacity-90 disabled:opacity-50 dark:text-slate-950"
                          >
                            Evet, Çıkar
                          </button>
                          <button
                            type="button"
                            className={BUTTON_CLASS}
                            onClick={() => setConfirmingId(null)}
                          >
                            Vazgeç
                          </button>
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-2">
                          <Link
                            to={`/satici/${key}`}
                            onClick={onEdit}
                            aria-label={`${name} kaydını düzenle`}
                            className={BUTTON_CLASS}
                          >
                            <Pencil
                              className="h-3.5 w-3.5"
                              aria-hidden="true"
                            />
                            <span>Düzenle</span>
                          </Link>
                          <button
                            type="button"
                            aria-label={`${name} kaydını sil`}
                            className={BUTTON_CLASS}
                            onClick={() => {
                              remove.reset();
                              setConfirmingId(listing.id);
                            }}
                          >
                            <Trash2
                              className="h-3.5 w-3.5"
                              aria-hidden="true"
                            />
                            <span>Sil</span>
                          </button>
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {remove.isError ? (
        <p role="alert" className="text-xs text-danger-fg">
          Kayıt silinemedi: {remove.error.message} Liste yenilendi; yeniden
          deneyebilirsiniz.
        </p>
      ) : null}
    </Card>
  );
}
