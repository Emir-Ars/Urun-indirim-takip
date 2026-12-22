import { AlertCircle, Check, RefreshCw, Save } from "lucide-react";
import { useId, useState } from "react";

import { useSaveListing } from "../../api";
import type {
  SellerListingResponse,
  SellerPricingAdviceQuery,
  SellerPricingAdviceResponse,
} from "../../api/types";
import { formatMoney } from "../../lib/format";
import {
  buildListingTerms,
  MAX_STORED_KURUS,
  sameTerms,
} from "./portfolioHelpers";
import {
  STRATEGY_LABELS,
  STRATEGY_ORDER,
  type StrategyKey,
} from "./sellerHelpers";

export interface PortfolioSaveBarProps {
  productKey: string;
  /** Portföydeki güncel kayıt; telefon portföyde değilse null. */
  listing: SellerListingResponse | null;
  query: SellerPricingAdviceQuery;
  hasErrors: boolean;
  /** Yalnız `query` için hesaplanmış sonuç; hesap sürerken undefined. */
  advice: SellerPricingAdviceResponse | undefined;
  onReload: () => void;
}

export function PortfolioSaveBar({
  productKey,
  listing,
  query,
  hasErrors,
  advice,
  onReload,
}: PortfolioSaveBarProps) {
  const strategyId = useId();
  // Formun açıldığı sürüm: arka planda yenilenen kaydın sürümü kullanılsaydı
  // başka sekmedeki değişiklik görülmeden ezilirdi.
  const [base, setBase] = useState(listing);
  const [strategy, setStrategy] = useState<StrategyKey>(
    listing?.strategy_mode ?? "balanced",
  );
  const save = useSaveListing();

  const suggested = advice?.bands?.[strategy].recommended_price_kurus ?? null;
  const target = query.target_price_kurus ?? suggested;
  const tooLarge =
    Math.max(target ?? 0, query.cost_inc_vat_kurus ?? 0) > MAX_STORED_KURUS;
  const terms =
    advice && target != null && !hasErrors && !tooLarge
      ? buildListingTerms(query, advice.applied_tariff, strategy, target)
      : null;
  const unchanged = terms != null && base != null && sameTerms(terms, base);
  // Kendi kaydımız sürerken liste forma göre bir an ileride görünür.
  const changedElsewhere =
    (!save.isPending &&
      (listing?.id !== base?.id ||
        (listing != null && base != null && listing.version > base.version))) ||
    save.error?.code === "version_conflict" ||
    save.error?.code === "listing_not_found" ||
    save.error?.code === "listing_exists";

  const note = hasErrors
    ? "Kaydetmek için hatalı alanları düzeltin."
    : tooLarge
      ? `Portföye en fazla ${formatMoney(MAX_STORED_KURUS)} kaydedilebilir.`
      : !advice
        ? "Hesap tamamlanınca kaydedilebilir."
        : target == null
          ? "Bu telefon için öneri yok; kaydetmek için hedef satış fiyatını girin."
          : unchanged
            ? "Kayıtlı değerler gösteriliyor."
            : query.target_price_kurus == null
              ? `Hedef fiyat boş: ${STRATEGY_LABELS[strategy]} önerisi ${formatMoney(target)} hedef olarak kaydedilir.`
              : `Hedef fiyat ${formatMoney(target)} olarak kaydedilir.`;

  return (
    <div className="space-y-3 border-t border-border-subtle pt-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1">
          <label
            htmlFor={strategyId}
            className="text-xs font-medium text-ink-muted"
          >
            Portföy stratejisi
          </label>
          <select
            id={strategyId}
            value={strategy}
            onChange={(event) => {
              setStrategy(event.target.value as StrategyKey);
              save.reset();
            }}
            className="block h-9 w-full rounded-lg border border-border-subtle bg-surface px-3 text-sm text-ink transition-colors focus:border-accent focus:outline-none sm:w-48"
          >
            {STRATEGY_ORDER.map((key) => (
              <option key={key} value={key}>
                {STRATEGY_LABELS[key]}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-col gap-2 sm:items-end">
          <button
            type="button"
            disabled={!terms || unchanged || changedElsewhere || save.isPending}
            onClick={() => {
              if (terms) {
                save.mutate(
                  { productKey, terms, current: base },
                  { onSuccess: setBase },
                );
              }
            }}
            className="inline-flex h-9 items-center justify-center gap-1.5 rounded-lg bg-accent px-4 text-sm font-medium text-accent-ink transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Save className="h-4 w-4" aria-hidden="true" />
            <span>
              {save.isPending
                ? "Kaydediliyor…"
                : base
                  ? "Değişiklikleri Kaydet"
                  : "Portföye Kaydet"}
            </span>
          </button>
          <p className="text-[11px] text-ink-muted tabular-nums">{note}</p>
        </div>
      </div>

      {changedElsewhere ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-warning/10 px-3 py-2 text-xs text-warning-fg"
        >
          <span>
            Bu telefonun portföy kaydı başka bir yerde değişti; üzerine
            yazılmadı.
          </span>
          <button
            type="button"
            onClick={onReload}
            className="inline-flex items-center gap-1.5 rounded-lg border border-warning/30 px-2.5 py-1 font-medium hover:bg-warning/10"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Güncel Kaydı Yükle</span>
          </button>
        </div>
      ) : save.isError ? (
        <p
          role="alert"
          className="flex items-start gap-2 rounded-xl bg-danger/10 px-3 py-2 text-xs text-danger-fg"
        >
          <AlertCircle
            className="mt-0.5 h-3.5 w-3.5 shrink-0"
            aria-hidden="true"
          />
          <span>Kaydedilemedi: {save.error.message}</span>
        </p>
      ) : base && unchanged ? (
        <p
          role="status"
          className="flex items-center gap-1.5 text-xs text-positive-fg"
        >
          <Check className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Portföyde kayıtlı</span>
        </p>
      ) : null}
    </div>
  );
}
