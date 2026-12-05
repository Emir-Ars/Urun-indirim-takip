/**
 * Telefon detay sayfası için platform özeti, satıcı tablosu sıralaması,
 * güvenli pazaryeri bağlantısı doğrulaması ve Türkçe arama yardımcıları.
 */

import type { ListingResponse, Product } from "../../api/types";
import { formatIstanbulTime, formatProductName } from "../../lib/format";

const ALLOWED_MARKETPLACE_HOSTS = new Set([
  "www.trendyol.com",
  "www.hepsiburada.com",
]);

export interface PlatformSummary {
  platform: string;
  platformName: string;
  bestOffer: ListingResponse | null;
  offerPages: number;
  soldOutPages: number;
  errorPages: number;
  totalPages: number;
  diffFromOverallKurus: number | null;
  diffFromOverallPct: number | null;
}

/**
 * Yalnız izin verilen pazaryeri HTTPS bağlantılarının dış link olarak
 * açılmasına izin verir.
 */
export function getSafeMarketplaceUrl(
  raw: string | null | undefined,
): string | null {
  if (!raw) {
    return null;
  }
  try {
    const parsed = new URL(raw);
    if (
      parsed.protocol !== "https:" ||
      !ALLOWED_MARKETPLACE_HOSTS.has(parsed.hostname) ||
      parsed.username ||
      parsed.password
    ) {
      return null;
    }
    return parsed.toString();
  } catch {
    return null;
  }
}

export const OFFER_LINK_NOTE =
  "Satıcı teklifini sonradan kaldırdıysa pazaryeri başka satıcı gösterebilir.";

/**
 * Bağlantının neyi açtığını söyler. Satıcıya özel adres ölçüm anındaki
 * satıcıyı hedefler; Hepsiburada satmayan satıcıyı yok sayıp varsayılan
 * satıcıyı açtığı için bu an kullanıcıya gösterilir.
 */
export function describeOfferLink(
  check: Pick<ListingResponse, "offer_url" | "seller_name" | "checked_at">,
): string {
  if (check.offer_url && check.seller_name) {
    const measured = formatIstanbulTime(check.checked_at, {
      includeSeconds: false,
    });
    return `Ölçülen satıcı: ${check.seller_name} · ${measured} (İstanbul). ${OFFER_LINK_NOTE}`;
  }
  return "Pazaryeri ürün sayfası açılır; o anki varsayılan satıcı görünür.";
}

/**
 * Son turdaki sayfa sonuçlarını platform bazında (Trendyol / Hepsiburada) özetler.
 * Sıralama ve hesaplama app/ui/presentation.py platform_summaries ile uyumludur.
 */
export function buildPlatformSummaries(
  checks: readonly ListingResponse[],
  overallBestKurus: number | null,
): PlatformSummary[] {
  const grouped = new Map<string, ListingResponse[]>();
  for (const check of checks) {
    const list = grouped.get(check.platform) ?? [];
    list.push(check);
    grouped.set(check.platform, list);
  }

  const summaries: PlatformSummary[] = [];
  for (const [platform, items] of grouped.entries()) {
    const offers = items
      .filter(
        (item): item is ListingResponse & { current_price: number } =>
          item.outcome === "offer" && item.current_price != null,
      )
      .sort((a, b) => {
        if (a.current_price !== b.current_price) {
          return a.current_price - b.current_price;
        }
        return (a.seller_name ?? "").localeCompare(b.seller_name ?? "", "tr");
      });

    const best = offers[0] ?? null;
    const diffKurus =
      best != null && overallBestKurus != null
        ? best.current_price - overallBestKurus
        : null;
    const diffPct =
      diffKurus != null && overallBestKurus != null && overallBestKurus > 0
        ? (diffKurus / overallBestKurus) * 100
        : null;

    summaries.push({
      platform,
      platformName: items[0]?.platform_name ?? platform,
      bestOffer: best,
      offerPages: offers.length,
      soldOutPages: items.filter((item) => item.outcome === "sold_out").length,
      errorPages: items.filter((item) => item.outcome === "error").length,
      totalPages: items.length,
      diffFromOverallKurus: diffKurus,
      diffFromOverallPct: diffPct,
    });
  }

  summaries.sort((a, b) => {
    const aMissing = a.bestOffer == null ? 1 : 0;
    const bMissing = b.bestOffer == null ? 1 : 0;
    if (aMissing !== bMissing) {
      return aMissing - bMissing;
    }
    const aPrice = a.bestOffer?.current_price ?? 0;
    const bPrice = b.bestOffer?.current_price ?? 0;
    if (aPrice !== bPrice) {
      return aPrice - bPrice;
    }
    return a.platformName.localeCompare(b.platformName, "tr");
  });

  return summaries;
}

const OUTCOME_SORT_ORDER: Readonly<Record<string, number>> = {
  offer: 0,
  sold_out: 1,
  error: 2,
};

/**
 * Sayfalar/satıcılar tablosunu sonuç ve fiyata göre (en ucuz teklif en üstte) sıralar.
 */
export function sortListingChecks(
  checks: readonly ListingResponse[],
): ListingResponse[] {
  return [...checks].sort((a, b) => {
    const orderA = a.outcome ? (OUTCOME_SORT_ORDER[a.outcome] ?? 3) : 3;
    const orderB = b.outcome ? (OUTCOME_SORT_ORDER[b.outcome] ?? 3) : 3;
    if (orderA !== orderB) {
      return orderA - orderB;
    }
    const priceA = a.current_price ?? Number.MAX_SAFE_INTEGER;
    const priceB = b.current_price ?? Number.MAX_SAFE_INTEGER;
    if (priceA !== priceB) {
      return priceA - priceB;
    }
    const platCmp = a.platform_name.localeCompare(b.platform_name, "tr");
    if (platCmp !== 0) {
      return platCmp;
    }
    return a.listing_id.localeCompare(b.listing_id);
  });
}

/**
 * Türkçe I/İ/ı ve aksan duyarsız arama normalizasyonu (Ctrl+K hızlı arama için).
 */
export function normalizeTurkishSearch(text: string): string {
  return text
    .replace(/İ/g, "i")
    .replace(/I/g, "i")
    .replace(/ı/g, "i")
    .toLocaleLowerCase("tr-TR")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim();
}

export function filterProductsByQuery(
  products: readonly Product[],
  query: string,
): Product[] {
  const tokens = normalizeTurkishSearch(query)
    .split(/\s+/)
    .filter((token) => token.length > 0);
  if (tokens.length === 0) {
    return [...products];
  }
  return products.filter((product) => {
    const haystack = normalizeTurkishSearch(
      `${formatProductName(product)} ${product.product_key}`,
    );
    return tokens.every((token) => haystack.includes(token));
  });
}
