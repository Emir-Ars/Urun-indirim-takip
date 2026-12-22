/**
 * Portföy kaydı ile fiyat simülatörü arasındaki dönüşümler.
 */

import type {
  SellerListingResponse,
  SellerListingTerms,
  SellerPricingAdviceQuery,
  SellerTariffResponse,
} from "../../api/types";
import { formatMoney } from "../../lib/format";
import {
  EMPTY_SIMULATOR_DRAFT,
  formatRateForInput,
  SIMULATOR_PLATFORMS,
  type SimulatorDraft,
  type StrategyKey,
} from "./sellerHelpers";

/** Veritabanındaki tutar sütununun üst sınırı (21.474.836,47 TL). */
export const MAX_STORED_KURUS = 2 ** 31 - 1;

function kurusForInput(kurus: number | null): string {
  return kurus == null ? "" : formatMoney(kurus).replace(" TL", "");
}

function rateForInput(rate: number | null): string {
  return rate ? formatRateForInput(rate) : "";
}

/** Kayıtlı değerlerle dolu simülatör taslağı. */
export function draftFromListing(
  listing: SellerListingResponse,
): SimulatorDraft {
  const platform = SIMULATOR_PLATFORMS.find(
    (item) => item.value === listing.platform,
  );
  return {
    ...EMPTY_SIMULATOR_DRAFT,
    platform: platform?.value ?? "",
    cost: kurusForInput(listing.cost_inc_vat_kurus),
    target: kurusForInput(listing.target_price_kurus),
    margin: rateForInput(listing.min_net_margin),
    // %0 komisyon da bilinçli bir seçimdir; boş bırakılsa varsayılana dönerdi.
    commission:
      listing.commission_rate_override == null
        ? ""
        : formatRateForInput(listing.commission_rate_override),
    commissionIncludesVat: listing.commission_includes_vat,
    shipping: kurusForInput(listing.shipping_inc_vat_kurus),
    serviceFee: kurusForInput(listing.service_fee_inc_vat_kurus),
    sameDay: listing.is_same_day_ship,
    returnRisk: rateForInput(listing.return_risk_rate),
    refurbished: listing.is_refurbished,
  };
}

/**
 * Ekrandaki hesabın kaydedilecek hâli. Boş bırakılan alanlar hesapta
 * uygulanan tarifeden alınır; kaydedilen, görünenle aynı olur.
 */
export function buildListingTerms(
  query: SellerPricingAdviceQuery,
  tariff: SellerTariffResponse,
  strategy: StrategyKey,
  targetKurus: number,
): SellerListingTerms {
  return {
    target_price_kurus: targetKurus,
    platform: query.platform ?? null,
    cost_inc_vat_kurus: query.cost_inc_vat_kurus ?? null,
    commission_rate_override: query.commission_rate ?? null,
    commission_includes_vat: tariff.commission_includes_vat,
    shipping_inc_vat_kurus: tariff.shipping_inc_vat_kurus,
    service_fee_inc_vat_kurus: tariff.service_fee_inc_vat_kurus,
    is_same_day_ship: tariff.is_same_day_ship,
    return_risk_rate: tariff.return_risk_rate,
    min_net_margin: tariff.min_net_margin,
    strategy_mode: strategy,
    is_refurbished: query.is_refurbished ?? false,
  };
}

export function sameTerms(
  terms: SellerListingTerms,
  listing: SellerListingResponse,
): boolean {
  return (Object.keys(terms) as Array<keyof SellerListingTerms>).every(
    (name) => terms[name] === listing[name],
  );
}
