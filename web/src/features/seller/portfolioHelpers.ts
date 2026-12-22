/**
 * Portföy kaydı ile fiyat simülatörü arasındaki dönüşümler.
 */

import type {
  SellerAlertResponse,
  SellerListingResponse,
  SellerListingTerms,
  SellerPricingAdviceQuery,
  SellerTariffResponse,
} from "../../api/types";
import { formatMoney, formatPercent } from "../../lib/format";
import {
  EMPTY_SIMULATOR_DRAFT,
  formatRateForInput,
  SIMULATOR_PLATFORMS,
  WARNING_LABELS,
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

const ALERT_LABELS: Readonly<Record<string, string>> = {
  ...WARNING_LABELS,
  competitor_below_target: "Rakip hedefinizin altında",
};

export function alertLabel(alert: SellerAlertResponse): string {
  return ALERT_LABELS[alert.alert_type] ?? alert.alert_type;
}

const SEVERITY_ORDER = { critical: 0, warning: 1, info: 2 } as const;

/** Önemli uyarı önce; aynı önemdekiler sunucunun sırasını (en yeni) korur. */
export function sortAlerts(
  alerts: readonly SellerAlertResponse[],
): SellerAlertResponse[] {
  return [...alerts].sort(
    (a, b) => SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity],
  );
}

/** Uyarının tutarlı açıklaması; içeriği eksik veya tanınmayan uyarıda null. */
export function alertDetail(alert: SellerAlertResponse): string | null {
  const read = (name: string): number | null => {
    const value = alert.payload[name];
    return typeof value === "number" && Number.isFinite(value) ? value : null;
  };
  const competitor = read("competitor_kurus");
  const target = read("target_kurus");
  const floor = read("floor_kurus");
  const scarcity = read("scarcity_ratio");
  switch (alert.alert_type) {
    case "competitor_below_target":
      return competitor != null && target
        ? `En ucuz rakip ${formatMoney(competitor)}, hedefinizin ${formatPercent((100 * (target - competitor)) / target)} altında.`
        : null;
    case "price_war_below_floor":
      return competitor != null && floor != null
        ? `En ucuz rakip ${formatMoney(competitor)}, nakit tabanınız ${formatMoney(floor)}.`
        : null;
    case "target_below_floor":
      return target != null && floor != null
        ? `Hedefiniz ${formatMoney(target)}, nakit tabanınız ${formatMoney(floor)}.`
        : null;
    case "high_scarcity":
      return scarcity != null
        ? `Kıtlık oranı ${formatPercent(100 * scarcity, { decimals: 0 })}: rakip sayfaların çoğu tükendi veya kritik stokta.`
        : null;
    default:
      return null;
  }
}

export function sameTerms(
  terms: SellerListingTerms,
  listing: SellerListingResponse,
): boolean {
  return (Object.keys(terms) as Array<keyof SellerListingTerms>).every(
    (name) => terms[name] === listing[name],
  );
}
