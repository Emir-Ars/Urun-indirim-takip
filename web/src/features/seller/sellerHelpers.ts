/**
 * Satıcı paneli (/satici) için TL girişi ayrıştırma, etiket/ton eşlemeleri ve
 * rakip teklif dağılımı (strip plot) grafik seçeneği.
 */

import type { EChartsCoreOption } from "echarts/core";

import type {
  OfferWithOutlierResponse,
  SellerBandResponse,
  SellerConfidenceResponse,
  SellerPricingAdviceQuery,
  SellerPricingAdviceResponse,
  SellerRiskSignalResponse,
  SellerWarningResponse,
} from "../../api/types";
import type { BadgeTone } from "../../components/ui/Badge";
import {
  formatInteger,
  formatMoney,
  PREDICTION_REASONS,
} from "../../lib/format";
import type { Theme } from "../../theme/theme";

// Sunucu fiyat sınırı (le=10**12 kuruş) ile aynıdır.
export const MAX_INPUT_KURUS = 1_000_000_000_000;

export type TlParseResult =
  { ok: true; kurus: number | null } | { ok: false; error: string };

export type PercentParseResult =
  { ok: true; rate: number | null } | { ok: false; error: string };

const INVALID_TL_MESSAGE =
  "Geçerli bir TL tutarı girin (ör. 45000, 45.000 veya 45.000,50).";

function toKurus(wholeDigits: string, fractionDigits: string): number | null {
  const whole = Number.parseInt(wholeDigits, 10);
  const fraction = Number.parseInt(fractionDigits.padEnd(2, "0"), 10);
  const kurus = whole * 100 + fraction;
  return Number.isSafeInteger(kurus) ? kurus : null;
}

/**
 * Türkçe TL metnini kuruş tam sayısına çevirir. Nokta 3 haneli gruplardan
 * önce binlik ayırıcı, 1–2 haneden önce ondalık ayırıcı sayılır; virgül her
 * zaman ondalıktır. Boş giriş null, negatif veya hatalı giriş hata döner.
 */
export function parseTlInputToKurus(raw: string): TlParseResult {
  const text = raw
    .trim()
    .replace(/\s+/g, "")
    .replace(/(tl|₺)$/i, "");
  if (text === "") {
    return { ok: true, kurus: null };
  }
  if (text.startsWith("-") || text.startsWith("−")) {
    return { ok: false, error: "Tutar negatif olamaz." };
  }

  let whole: string;
  let fraction = "";
  let match: RegExpExecArray | null;
  if ((match = /^(\d{1,3}(?:\.\d{3})+|\d+),(\d{1,2})$/.exec(text))) {
    whole = (match[1] ?? "").replace(/\./g, "");
    fraction = match[2] ?? "";
  } else if (/^\d{1,3}(?:\.\d{3})+$/.test(text)) {
    whole = text.replace(/\./g, "");
  } else if ((match = /^(\d+)\.(\d{1,2})$/.exec(text))) {
    whole = match[1] ?? "";
    fraction = match[2] ?? "";
  } else if (/^\d+$/.test(text)) {
    whole = text;
  } else {
    return { ok: false, error: INVALID_TL_MESSAGE };
  }

  const kurus = toKurus(whole, fraction);
  if (kurus == null || kurus > MAX_INPUT_KURUS) {
    return { ok: false, error: "Tutar çok büyük." };
  }
  return { ok: true, kurus };
}

/**
 * Yüzde metnini ("7", "7,5", "%12") 0–1 oranına çevirir; üst sınır yüzde
 * cinsindendir (ör. 50 → en fazla %50).
 */
export function parsePercentInput(
  raw: string,
  maxPercent: number,
): PercentParseResult {
  const text = raw.trim().replace(/\s+/g, "").replace(/^%/, "");
  if (text === "") {
    return { ok: true, rate: null };
  }
  if (text.startsWith("-") || text.startsWith("−")) {
    return { ok: false, error: "Oran negatif olamaz." };
  }
  if (!/^\d+(?:[.,]\d{1,2})?$/.test(text)) {
    return { ok: false, error: "Geçerli bir yüzde girin (ör. 7 veya 7,5)." };
  }
  const percent = Number.parseFloat(text.replace(",", "."));
  if (!Number.isFinite(percent) || percent > maxPercent) {
    return {
      ok: false,
      error: `Oran en fazla %${formatInteger(maxPercent)} olabilir.`,
    };
  }
  // Kayan nokta artığını (ör. 0.07000000000000001) temizler.
  return { ok: true, rate: Math.round(percent * 100) / 10000 };
}

/** 0–1 oranını form alanında gösterilecek yüzde metnine çevirir (0.075 → "7,5"). */
export function formatRateForInput(rate: number): string {
  const percent = Math.round(rate * 10000) / 100;
  return String(percent).replace(".", ",");
}

export type StrategyKey = SellerBandResponse["strategy"];
export type ConfidenceLevel = SellerConfidenceResponse["level"];
export type WarningSeverity = SellerWarningResponse["severity"];
export type WarningCode = SellerWarningResponse["code"];
export type ShadowReason = SellerRiskSignalResponse["reasons"][number];
export type OutlierReason = NonNullable<
  OfferWithOutlierResponse["outlier_reason"]
>;

export const STRATEGY_ORDER: readonly StrategyKey[] = [
  "fast",
  "balanced",
  "margin",
];

export const STRATEGY_LABELS: Readonly<Record<StrategyKey, string>> = {
  fast: "Hızlı Satış",
  balanced: "Dengeli",
  margin: "Marj Koruma",
};

export const STRATEGY_DESCRIPTIONS: Readonly<Record<StrategyKey, string>> = {
  fast: "En ucuz rakibe yakın durur, satışı hızlandırır.",
  balanced: "Piyasa ortası ile risk ve kıtlığı dengeler.",
  margin: "Kıtlık ve oynaklıkta marjı korur, daha yavaş satar.",
};

export const CONFIDENCE_LABELS: Readonly<Record<ConfidenceLevel, string>> = {
  high: "Yüksek güven",
  medium: "Orta güven",
  low: "Düşük güven",
};

export const CONFIDENCE_TONES: Readonly<Record<ConfidenceLevel, BadgeTone>> = {
  high: "success",
  medium: "warning",
  low: "danger",
};

export const SEVERITY_LABELS: Readonly<Record<WarningSeverity, string>> = {
  info: "Bilgi",
  warning: "Uyarı",
  critical: "Kritik",
};

export const SEVERITY_TONES: Readonly<Record<WarningSeverity, BadgeTone>> = {
  info: "info",
  warning: "warning",
  critical: "danger",
};

export const WARNING_LABELS: Readonly<Record<WarningCode, string>> = {
  cost_missing: "Maliyet girilmedi",
  price_war_below_floor: "Fiyat savaşı: rakip tabanın altında",
  target_below_floor: "Hedef fiyat tabanın altında",
  high_drop_risk: "Yüksek düşüş riski",
  single_competitor: "Tek rakip",
  no_active_competitors: "Aktif rakip yok",
  high_scarcity: "Yüksek kıtlık",
  cross_platform_gap: "Platformlar arası fiyat farkı",
  credit_threshold_40k: "40.000 TL kredi/taksit eşiği",
  ten_day_rule_reference: "10 gün kuralı referansı",
  stale_data: "Bayat veri",
};

// Uyarı kodu → önem derecesi; özet listede yalnız kod geldiği için kullanılır.
export const WARNING_CODE_SEVERITY: Readonly<
  Record<WarningCode, WarningSeverity>
> = {
  cost_missing: "info",
  price_war_below_floor: "critical",
  target_below_floor: "critical",
  high_drop_risk: "warning",
  single_competitor: "warning",
  no_active_competitors: "warning",
  high_scarcity: "info",
  cross_platform_gap: "info",
  credit_threshold_40k: "info",
  ten_day_rule_reference: "info",
  stale_data: "warning",
};

const SEVERITY_RANK: Readonly<Record<WarningSeverity, number>> = {
  info: 0,
  warning: 1,
  critical: 2,
};

/** Uyarı kodları arasındaki en ağır önem derecesi; kod yoksa null. */
export function worstSeverity(
  codes: readonly WarningCode[],
): WarningSeverity | null {
  let worst: WarningSeverity | null = null;
  for (const code of codes) {
    const severity = WARNING_CODE_SEVERITY[code];
    if (worst == null || SEVERITY_RANK[severity] > SEVERITY_RANK[worst]) {
      worst = severity;
    }
  }
  return worst;
}

export const SHADOW_REASONS: Readonly<Record<ShadowReason, string>> = {
  shadow_record_missing:
    PREDICTION_REASONS.shadow_record_missing ??
    "Bu telefon için tamamlanmış günlük gölge tahmin kaydı henüz bulunmuyor.",
  history_below_30:
    PREDICTION_REASONS.history_below_30 ??
    "Bu telefonun fiyat geçmişi henüz 30 güne ulaşmadı.",
  recent_missing_over_30_percent:
    PREDICTION_REASONS.recent_missing_over_30_percent ??
    "Son 14 gündeki eksik günlük fiyat oranı %30'dan fazla.",
  family_not_in_training:
    PREDICTION_REASONS.family_not_in_training ??
    "Bu telefon ailesi modelin eğitim verisinde bulunmuyor.",
  shadow_read_error:
    "Gölge tahmin kaydı şu anda okunamadı; fiyat önerisi düşüş sinyali olmadan hesaplandı.",
};

export function formatShadowReasons(reasons: readonly string[]): string {
  return reasons
    .map((reason) => SHADOW_REASONS[reason as ShadowReason] ?? reason)
    .join(" ");
}

export const OUTLIER_REASON_LABELS: Readonly<Record<OutlierReason, string>> = {
  hampel_low: "Hampel/MAD kuralına göre aşağı yönlü aykırı (5+ teklif)",
  ratio_low: "İkinci en ucuza veya 30g dibe göre fazla düşük (2–4 teklif)",
};

export const COMMISSION_MARGIN_ERROR =
  "Bu tarife değerleriyle başabaş hesaplanamıyor: komisyon, %1 stopaj ve hedef net marj toplamı fiyatın %95'ini aşmamalı. Komisyon oranını veya hedef marjı düşürün.";

// --- Rakip teklif dağılımı (strip plot) -----------------------------------

export interface SellerChartPalette {
  text: string;
  grid: string;
  tooltipBg: string;
  tooltipBorder: string;
  tooltipText: string;
  trendyol: string;
  hepsiburada: string;
  otherPlatform: string;
  outlier: string;
  floorCash: string;
  balanced: string;
  target: string;
  low10d: string;
}

/** index.css açık/koyu tema değişkenleriyle aynı renkler. */
export function getSellerChartPalette(theme: Theme): SellerChartPalette {
  const isDark = theme === "dark";
  return {
    text: isDark ? "#a19e95" : "#66625b",
    grid: isDark ? "#2e2d2a" : "#e2ddd3",
    tooltipBg: isDark ? "#1d1d1b" : "#ffffff",
    tooltipBorder: isDark ? "#2e2d2a" : "#e2ddd3",
    tooltipText: isDark ? "#f5f2eb" : "#1c1b19",
    trendyol: isDark ? "#fb923c" : "#ea580c",
    hepsiburada: isDark ? "#38bdf8" : "#0284c7",
    otherPlatform: isDark ? "#a19e95" : "#7f7b72",
    outlier: isDark ? "#7f7b72" : "#a19e95",
    floorCash: isDark ? "#f87171" : "#b42318",
    balanced: isDark ? "#34d399" : "#047857",
    target: isDark ? "#fbbf24" : "#b45309",
    low10d: isDark ? "#c4b5fd" : "#6d28d9",
  };
}

export interface StripOfferMeta {
  platformName: string;
  sellerName: string | null;
  color: string;
  priceKurus: number;
  isOutlier: boolean;
  outlierReason: OutlierReason | null;
}

export interface StripReferenceLine {
  key: "floor_cash" | "balanced" | "target" | "low_10d";
  label: string;
  priceKurus: number;
}

export interface StripOffers {
  /** y ekseni platform satırları (Trendyol, Hepsiburada, diğerleri). */
  categories: string[];
  cleanOffers: StripOfferMeta[];
  outlierOffers: StripOfferMeta[];
}

const PLATFORM_ORDER = ["Trendyol", "Hepsiburada"];

function platformColor(name: string, palette: SellerChartPalette): string {
  if (name === "Trendyol") return palette.trendyol;
  if (name === "Hepsiburada") return palette.hepsiburada;
  return palette.otherPlatform;
}

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/** Seçili telefonun dikey referans çizgilerini (kuruş) toplar. */
export function collectReferenceLines(
  advice: SellerPricingAdviceResponse,
): StripReferenceLine[] {
  const lines: StripReferenceLine[] = [];
  const floorCash = advice.breakeven.floor_cash_kurus;
  if (floorCash != null) {
    lines.push({
      key: "floor_cash",
      label: "Nakit Taban",
      priceKurus: floorCash,
    });
  }
  const balanced = advice.bands?.balanced.recommended_price_kurus;
  if (balanced != null) {
    lines.push({
      key: "balanced",
      label: "Dengeli Öneri",
      priceKurus: balanced,
    });
  }
  const target = advice.breakeven.target_economics?.price_kurus;
  if (target != null) {
    lines.push({ key: "target", label: "Hedef Fiyat", priceKurus: target });
  }
  const lows = advice.market_summary.platform_low_10d;
  if (lows.length > 0) {
    const lowest = lows.reduce((min, item) =>
      item.low_10d_kurus < min.low_10d_kurus ? item : min,
    );
    lines.push({
      key: "low_10d",
      label: `10g Dip (${lowest.platform_name})`,
      priceKurus: lowest.low_10d_kurus,
    });
  }
  return lines;
}

type PricedOffer = OfferWithOutlierResponse & { current_price: number };

/** Fiyatlı teklifleri temiz ve aykırı olarak ayırır, platform satırlarını sıralar. */
export function splitStripOffers(
  advice: SellerPricingAdviceResponse,
): StripOffers {
  const priced = advice.offers.filter(
    (offer): offer is PricedOffer =>
      offer.current_price != null && offer.current_price > 0,
  );

  const names = Array.from(new Set(priced.map((o) => o.platform_name)));
  names.sort((a, b) => {
    const ia = PLATFORM_ORDER.indexOf(a);
    const ib = PLATFORM_ORDER.indexOf(b);
    if (ia !== -1 || ib !== -1) {
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
    }
    return a.localeCompare(b, "tr");
  });

  const toMeta = (offer: PricedOffer): StripOfferMeta => ({
    platformName: offer.platform_name,
    sellerName: offer.seller_name,
    color: offer.color,
    priceKurus: offer.current_price,
    isOutlier: offer.is_outlier,
    outlierReason: offer.outlier_reason,
  });

  return {
    categories: names.length > 0 ? names : [...PLATFORM_ORDER],
    cleanOffers: priced.filter((o) => !o.is_outlier).map(toMeta),
    outlierOffers: priced.filter((o) => o.is_outlier).map(toMeta),
  };
}

/**
 * Fiyatlı rakip teklifleri platform satırlarına nokta olarak dizer; aşağı
 * yönlü aykırı teklifler soluk elmasla ayrı çizilir. Nakit taban, dengeli
 * öneri, hedef fiyat ve 10 günlük dip dikey çizgiyle gösterilir.
 */
export function buildCompetitorStripOption(
  advice: SellerPricingAdviceResponse,
  palette: SellerChartPalette,
): EChartsCoreOption {
  const { categories, cleanOffers, outlierOffers } = splitStripOffers(advice);
  const references = collectReferenceLines(advice);

  // Seri sırası: her platform için temiz noktalar, ardından aykırılar.
  const seriesMeta: StripOfferMeta[][] = [];
  const series: Array<Record<string, unknown>> = [];

  for (const name of categories) {
    const items = cleanOffers.filter((o) => o.platformName === name);
    if (items.length === 0) continue;
    seriesMeta.push(items);
    series.push({
      name,
      type: "scatter",
      symbol: "circle",
      symbolSize: 12,
      itemStyle: {
        color: platformColor(name, palette),
        borderColor: palette.tooltipBg,
        borderWidth: 1,
      },
      data: items.map((o) => [o.priceKurus / 100, o.platformName]),
    });
  }

  if (outlierOffers.length > 0) {
    seriesMeta.push(outlierOffers);
    series.push({
      name: "Aykırı teklif",
      type: "scatter",
      symbol: "diamond",
      symbolSize: 13,
      itemStyle: {
        color: palette.outlier,
        opacity: 0.55,
        borderColor: palette.floorCash,
        borderWidth: 1,
      },
      data: outlierOffers.map((o) => [o.priceKurus / 100, o.platformName]),
    });
  }

  const referenceColor: Record<StripReferenceLine["key"], string> = {
    floor_cash: palette.floorCash,
    balanced: palette.balanced,
    target: palette.target,
    low_10d: palette.low10d,
  };

  const markLineData = references.map((ref, index) => ({
    name: ref.label,
    xAxis: ref.priceKurus / 100,
    lineStyle: {
      color: referenceColor[ref.key],
      type: ref.key === "balanced" ? "solid" : "dashed",
      width: ref.key === "balanced" ? 2 : 1.5,
    },
    label: {
      formatter: ref.label,
      color: referenceColor[ref.key],
      fontSize: 11,
      position: index % 2 === 0 ? "end" : "insideEndTop",
    },
  }));

  // Referans çizgileri ayrı ve boş bir seride tutulur; teklif yokken de çizilir.
  seriesMeta.push([]);
  series.push({
    name: "Referanslar",
    type: "scatter",
    data: [],
    silent: true,
    markLine:
      markLineData.length > 0
        ? { silent: true, symbol: "none", data: markLineData }
        : undefined,
  });

  // markLine değerleri eksen aralığına girmediği için sınırlar elle hesaplanır.
  const allPrices = [
    ...cleanOffers.map((o) => o.priceKurus),
    ...outlierOffers.map((o) => o.priceKurus),
    ...references.map((r) => r.priceKurus),
  ].map((kurus) => kurus / 100);
  let min = allPrices.length > 0 ? Math.min(...allPrices) : 0;
  let max = allPrices.length > 0 ? Math.max(...allPrices) : 1;
  const pad = Math.max((max - min) * 0.08, max * 0.01, 1);
  min = Math.max(0, Math.floor((min - pad) / 100) * 100);
  max = Math.ceil((max + pad) / 100) * 100;

  return {
    animation: false,
    grid: { top: 40, right: 24, bottom: 36, left: 96 },
    legend: {
      top: 0,
      left: 0,
      data: series
        .map((s) => s.name as string)
        .filter((name) => name !== "Referanslar"),
      textStyle: { color: palette.text, fontSize: 12 },
    },
    tooltip: {
      trigger: "item",
      backgroundColor: palette.tooltipBg,
      borderColor: palette.tooltipBorder,
      textStyle: { color: palette.tooltipText, fontSize: 12 },
      formatter: (params: unknown) => {
        if (typeof params !== "object" || params === null) return "";
        const { seriesIndex, dataIndex } = params as {
          seriesIndex?: number;
          dataIndex?: number;
        };
        const meta =
          seriesIndex != null && dataIndex != null
            ? seriesMeta[seriesIndex]?.[dataIndex]
            : undefined;
        if (!meta) return "";
        const lines = [
          `<strong>${escapeHtml(meta.sellerName ?? "Satıcı bilinmiyor")}</strong>`,
          `${escapeHtml(meta.platformName)} · ${escapeHtml(meta.color)}`,
          `Fiyat: <strong>${formatMoney(meta.priceKurus)}</strong>`,
        ];
        if (meta.isOutlier) {
          lines.push(
            `Aykırı: ${meta.outlierReason ? OUTLIER_REASON_LABELS[meta.outlierReason] : "aşağı yönlü aykırı"}`,
          );
        }
        return lines.join("<br/>");
      },
    },
    xAxis: {
      type: "value",
      min,
      max,
      axisLine: { lineStyle: { color: palette.grid } },
      splitLine: { lineStyle: { color: palette.grid } },
      axisLabel: {
        color: palette.text,
        fontSize: 11,
        formatter: (val: number) => `${formatInteger(Math.round(val))} TL`,
      },
    },
    yAxis: {
      type: "category",
      data: categories,
      axisLine: { lineStyle: { color: palette.grid } },
      axisLabel: { color: palette.text, fontSize: 12 },
    },
    series,
  };
}

// --- Simülatör formu ------------------------------------------------------

export type SimulatorPlatform = "" | "trendyol" | "hepsiburada";

export const SIMULATOR_PLATFORMS: ReadonlyArray<{
  value: SimulatorPlatform;
  label: string;
}> = [
  { value: "", label: "Tümü" },
  { value: "trendyol", label: "Trendyol" },
  { value: "hepsiburada", label: "Hepsiburada" },
];

export interface SimulatorDraft {
  platform: SimulatorPlatform;
  cost: string;
  target: string;
  margin: string;
  commission: string;
  /** null: platform varsayılanı kullanılır, parametre gönderilmez. */
  commissionIncludesVat: boolean | null;
  shipping: string;
  serviceFee: string;
  sameDay: boolean;
  returnRisk: string;
  refurbished: boolean;
}

export type SimulatorField =
  | "cost"
  | "target"
  | "margin"
  | "commission"
  | "shipping"
  | "serviceFee"
  | "returnRisk";

export const EMPTY_SIMULATOR_DRAFT: SimulatorDraft = {
  platform: "",
  cost: "",
  target: "",
  margin: "",
  commission: "",
  commissionIncludesVat: null,
  shipping: "",
  serviceFee: "",
  sameDay: false,
  returnRisk: "",
  refurbished: false,
};

// Sunucu sınırlarıyla aynı: komisyon ve marj ≤ %50, iade riski ≤ %30,
// kargo ve hizmet bedeli ≤ 100.000 TL.
const MAX_COMMISSION_PERCENT = 50;
const MAX_MARGIN_PERCENT = 50;
const MAX_RETURN_RISK_PERCENT = 30;
const MAX_FEE_KURUS = 10_000_000;

export interface SimulatorQueryResult {
  query: SellerPricingAdviceQuery;
  errors: Partial<Record<SimulatorField, string>>;
}

/**
 * Form taslağını pricing-advice sorgusuna çevirir; boş alanlar gönderilmez ve
 * sunucu varsayılanı kullanılır. Hatalı alanlar `errors` içinde döner.
 */
export function buildSimulatorQuery(
  draft: SimulatorDraft,
): SimulatorQueryResult {
  const query: SellerPricingAdviceQuery = {};
  const errors: Partial<Record<SimulatorField, string>> = {};

  if (draft.platform) {
    query.platform = draft.platform;
  }

  const price = (field: "cost" | "target", raw: string) => {
    const parsed = parseTlInputToKurus(raw);
    if (!parsed.ok) {
      errors[field] = parsed.error;
      return undefined;
    }
    if (parsed.kurus === 0) {
      errors[field] = "Tutar sıfırdan büyük olmalı.";
      return undefined;
    }
    return parsed.kurus ?? undefined;
  };
  const fee = (field: "shipping" | "serviceFee", raw: string) => {
    const parsed = parseTlInputToKurus(raw);
    if (!parsed.ok) {
      errors[field] = parsed.error;
      return undefined;
    }
    if (parsed.kurus != null && parsed.kurus > MAX_FEE_KURUS) {
      errors[field] = "Tutar en fazla 100.000 TL olabilir.";
      return undefined;
    }
    return parsed.kurus ?? undefined;
  };
  const rate = (field: SimulatorField, raw: string, max: number) => {
    const parsed = parsePercentInput(raw, max);
    if (!parsed.ok) {
      errors[field] = parsed.error;
      return undefined;
    }
    return parsed.rate ?? undefined;
  };

  const cost = price("cost", draft.cost);
  if (cost !== undefined) query.cost_inc_vat_kurus = cost;
  const target = price("target", draft.target);
  if (target !== undefined) query.target_price_kurus = target;
  const margin = rate("margin", draft.margin, MAX_MARGIN_PERCENT);
  if (margin !== undefined) query.min_net_margin = margin;
  const commission = rate(
    "commission",
    draft.commission,
    MAX_COMMISSION_PERCENT,
  );
  if (commission !== undefined) query.commission_rate = commission;
  if (draft.commissionIncludesVat != null) {
    query.commission_includes_vat = draft.commissionIncludesVat;
  }
  const shipping = fee("shipping", draft.shipping);
  if (shipping !== undefined) query.shipping_inc_vat_kurus = shipping;
  const serviceFee = fee("serviceFee", draft.serviceFee);
  if (serviceFee !== undefined) query.service_fee_inc_vat_kurus = serviceFee;
  if (draft.sameDay) query.is_same_day_ship = true;
  const returnRisk = rate(
    "returnRisk",
    draft.returnRisk,
    MAX_RETURN_RISK_PERCENT,
  );
  if (returnRisk !== undefined) query.return_risk_rate = returnRisk;
  if (draft.refurbished) query.is_refurbished = true;

  return { query, errors };
}

/** Sorgu nesnelerini anahtar sırasından bağımsız karşılaştırır. */
export function sameSellerQuery(
  a: SellerPricingAdviceQuery,
  b: SellerPricingAdviceQuery,
): boolean {
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  for (const key of keys) {
    if (
      a[key as keyof SellerPricingAdviceQuery] !==
      b[key as keyof SellerPricingAdviceQuery]
    ) {
      return false;
    }
  }
  return true;
}
