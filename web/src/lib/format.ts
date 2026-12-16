/**
 * Türkçe para, yüzde, İstanbul zamanı, göreli zaman, tazelik ve durum etiketi
 * yardımcıları. Sayı ve metin biçimleri app/ui/presentation.py ile uyumludur.
 */

import type { Product, SummaryState } from "../api/types";

export const ISTANBUL_TIME_ZONE = "Europe/Istanbul";
export const STALE_AFTER_HOURS = 18;
export const STALE_AFTER_SECONDS = STALE_AFTER_HOURS * 3600;

const MINUS_SIGN = "−";
export const EMPTY_VALUE = "—";

export const STATE_LABELS: Readonly<Record<SummaryState, string>> = {
  offer: "Teklif",
  sold_out: "Tükendi",
  unverified: "Doğrulanamadı",
  no_history: "Tur yok",
};

export const OUTCOME_LABELS: Readonly<
  Record<"offer" | "sold_out" | "error", string>
> = {
  offer: "Teklif",
  sold_out: "Tükendi",
  error: "Okunamadı",
};

export const RUN_STATUS_LABELS: Readonly<
  Record<"completed" | "running" | "interrupted", string>
> = {
  completed: "Tamamlandı",
  running: "Çalışıyor",
  interrupted: "Yarıda kaldı",
};

export const TRIGGER_LABELS: Readonly<Record<"scheduled" | "manual", string>> =
  {
    scheduled: "Zamanlanmış",
    manual: "Elle",
  };

export const REASONS: Readonly<Record<string, string>> = {
  no_history: "Tamamlanmış ürün turu bulunmuyor.",
  incomplete_scope: "Son turda bütün planlanan sayfalar cevaplanmadı.",
  insufficient_period: "Aynı kapsam dönemi henüz 30 güne ulaşmadı.",
  no_prices: "Bu dönemde fiyat gözlemi bulunmuyor.",
  insufficient_transitions: "En az 14 geçerli fiyat geçişi gerekiyor.",
  insufficient_days:
    "Geçerli geçişlerde en az 7 farklı İstanbul günü gerekiyor.",
};

export const PREDICTION_REASONS: Readonly<Record<string, string>> = {
  display_closed:
    "Gösterim için 5 Ocak 2027 kesin değerlendirmesinin koşulları sağlaması ve ayrıca onaylanması gerekir.",
  display_not_approved: "Geçerli bir gösterim onayı bulunmuyor.",
  expected_daily_record_missing:
    "Dünün başlangıç günü için güncel tahmin kaydı henüz yok. Günlük 11:00 çalışması henüz tamamlanmamış olabilir.",
  history_below_30: "Bu telefonun fiyat geçmişi henüz 30 güne ulaşmadı.",
  recent_missing_over_30_percent:
    "Son 14 gündeki eksik günlük fiyat oranı %30'dan fazla.",
  family_not_in_training:
    "Bu telefon ailesi modelin eğitim verisinde bulunmuyor.",
  shadow_record_missing:
    "Bu telefon için tamamlanmış günlük gölge tahmin kaydı henüz bulunmuyor.",
};

export interface SignedFormatOptions {
  signed?: boolean;
}

export interface PercentFormatOptions extends SignedFormatOptions {
  decimals?: number;
}

export interface IstanbulTimeOptions {
  includeSeconds?: boolean;
}

export interface FreshnessInfo {
  ageSeconds: number;
  isStale: boolean;
  label: string;
  relativeLabel: string;
}

export interface RangePosition {
  ratio: number;
  aboveLowPct: number;
}

const ISTANBUL_PARTS_FORMATTER = new Intl.DateTimeFormat("tr-TR", {
  timeZone: ISTANBUL_TIME_ZONE,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hour12: false,
});

const DATE_ONLY_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;

function addThousandsSeparator(integerPart: string): string {
  return integerPart.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

function parseDateValue(value: string | Date | null | undefined): Date | null {
  if (value == null) {
    return null;
  }
  const date = value instanceof Date ? value : new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

function toTimestampMs(now: Date | number): number {
  return now instanceof Date ? now.getTime() : now;
}

function getIstanbulParts(date: Date): Record<string, string> {
  const parts: Record<string, string> = {};
  for (const part of ISTANBUL_PARTS_FORMATTER.formatToParts(date)) {
    if (part.type !== "literal") {
      parts[part.type] = part.value;
    }
  }
  // Bazı ICU sürümleri gece yarısını "24" olarak dönebilir; "00" olarak düzeltilir.
  if (parts.hour === "24") {
    parts.hour = "00";
  }
  return parts;
}

export function getOutcomeLabel(
  outcome: "offer" | "sold_out" | "error" | null | undefined,
): string {
  if (outcome == null) {
    return "Kontrol edilmedi";
  }
  return OUTCOME_LABELS[outcome];
}

export function formatReasons(reasons: readonly string[]): string {
  return reasons.map((reason) => REASONS[reason] ?? reason).join(" ");
}

export function formatPredictionReasons(reasons: readonly string[]): string {
  return reasons
    .map((reason) => PREDICTION_REASONS[reason] ?? reason)
    .join(" ");
}

export function formatProductName(
  product: Pick<Product, "brand" | "model" | "storage_gb">,
): string {
  return `${product.brand} ${product.model} ${product.storage_gb} GB`;
}

/**
 * Kuruş tam sayısını Streamlit ile aynı biçimde ("57.249,00 TL") döndürür.
 */
export function formatMoney(
  kurus: number | null | undefined,
  options?: SignedFormatOptions,
): string {
  if (kurus == null || !Number.isFinite(kurus)) {
    return EMPTY_VALUE;
  }
  const rounded = Math.round(kurus);
  const abs = Math.abs(rounded);
  const whole = Math.trunc(abs / 100);
  const fraction = abs % 100;
  const sign =
    rounded < 0 ? MINUS_SIGN : options?.signed && rounded > 0 ? "+" : "";
  return `${sign}${addThousandsSeparator(String(whole))},${String(fraction).padStart(2, "0")} TL`;
}

export function formatPercent(
  value: number | null | undefined,
  options?: PercentFormatOptions,
): string {
  if (value == null || !Number.isFinite(value)) {
    return EMPTY_VALUE;
  }
  const decimals = options?.decimals ?? 1;
  const absFixed = Math.abs(value).toFixed(decimals);
  const isZero = Number(absFixed) === 0;
  const sign = isZero
    ? ""
    : value < 0
      ? MINUS_SIGN
      : options?.signed && value > 0
        ? "+"
        : "";
  return `${sign}%${absFixed.replace(".", ",")}`;
}

export function formatProbability(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return EMPTY_VALUE;
  }
  return formatPercent(value * 100, { decimals: 1 });
}

/**
 * 0–1 aralığındaki iki olasılığın farkını yüzde puan olarak biçimler
 * (ör. 0.127 → "+12,7 puan", -0.037 → "−3,7 puan").
 */
export function formatProbabilityPoints(
  value: number | null | undefined,
): string {
  if (value == null || !Number.isFinite(value)) {
    return EMPTY_VALUE;
  }
  const points = value * 100;
  const absFixed = Math.abs(points).toFixed(1);
  const isZero = Number(absFixed) === 0;
  const sign = isZero ? "" : points < 0 ? MINUS_SIGN : "+";
  return `${sign}${absFixed.replace(".", ",")} puan`;
}

export function formatPriceDelta(
  current: number | null | undefined,
  previous: number | null | undefined,
): string {
  if (
    current == null ||
    previous == null ||
    !Number.isFinite(current) ||
    !Number.isFinite(previous)
  ) {
    return EMPTY_VALUE;
  }
  const difference = current - previous;
  const money = formatMoney(difference, { signed: true });
  if (difference === 0 || previous <= 0) {
    return money;
  }
  const percent = (difference / previous) * 100;
  return `${money} (${formatPercent(percent, { signed: true })})`;
}

export function formatNumber(
  value: number | null | undefined,
  decimals = 2,
): string {
  if (value == null || !Number.isFinite(value)) {
    return EMPTY_VALUE;
  }
  const absFixed = Math.abs(value).toFixed(decimals);
  const isZero = Number(absFixed) === 0;
  const sign = !isZero && value < 0 ? MINUS_SIGN : "";
  const [integerPart = "0", fractionPart] = absFixed.split(".");
  const grouped = addThousandsSeparator(integerPart);
  return fractionPart
    ? `${sign}${grouped},${fractionPart}`
    : `${sign}${grouped}`;
}

export function formatInteger(value: number | null | undefined): string {
  return formatNumber(value, 0);
}

export function formatRating(
  rating: number | null | undefined,
  scale?: number | null,
): string {
  if (rating == null || !Number.isFinite(rating)) {
    return "Bilinmiyor";
  }
  const formatted = formatNumber(rating, 2);
  if (scale != null && Number.isFinite(scale)) {
    return `${formatted} / ${formatNumber(scale, 2)}`;
  }
  return formatted;
}

export function formatIstanbulTime(
  value: string | Date | null | undefined,
  options?: IstanbulTimeOptions,
): string {
  const date = parseDateValue(value);
  if (!date) {
    return EMPTY_VALUE;
  }
  const parts = getIstanbulParts(date);
  const base = `${parts.day}.${parts.month}.${parts.year} ${parts.hour}:${parts.minute}`;
  return options?.includeSeconds === false ? base : `${base}:${parts.second}`;
}

export function formatIstanbulDate(
  value: string | Date | null | undefined,
): string {
  if (typeof value === "string") {
    const match = DATE_ONLY_PATTERN.exec(value.trim());
    if (match) {
      return `${match[3]}.${match[2]}.${match[1]}`;
    }
  }
  const date = parseDateValue(value);
  if (!date) {
    return EMPTY_VALUE;
  }
  const parts = getIstanbulParts(date);
  return `${parts.day}.${parts.month}.${parts.year}`;
}

export function formatRelativeTime(
  value: string | Date | null | undefined,
  now: Date | number = Date.now(),
): string {
  const date = parseDateValue(value);
  if (!date) {
    return EMPTY_VALUE;
  }
  const nowMs = toTimestampMs(now);
  const diffSeconds = Math.floor((nowMs - date.getTime()) / 1000);
  if (diffSeconds < 60) {
    return "Az önce";
  }
  if (diffSeconds < 3600) {
    return `${Math.floor(diffSeconds / 60)} dakika önce`;
  }
  if (diffSeconds < 86400) {
    return `${Math.floor(diffSeconds / 3600)} saat önce`;
  }
  if (diffSeconds < 86400 * 30) {
    return `${Math.floor(diffSeconds / 86400)} gün önce`;
  }
  return formatIstanbulDate(date);
}

/**
 * 304 Not Modified cevabında tarayıcı önceki gövdeyi yeniden kullandığı için
 * fiyat yaşı price_age_seconds alanından değil, checked_at ile istemci saatinden
 * hesaplanır. 18 saatten eski fiyatlar bayat sayılır.
 */
export function getFreshness(
  checkedAt: string | Date | null | undefined,
  now: Date | number = Date.now(),
): FreshnessInfo | null {
  const date = parseDateValue(checkedAt);
  if (!date) {
    return null;
  }
  const nowMs = toTimestampMs(now);
  const ageSeconds = Math.max(0, Math.floor((nowMs - date.getTime()) / 1000));
  const isStale = ageSeconds > STALE_AFTER_SECONDS;
  const relativeLabel = formatRelativeTime(date, nowMs);
  return {
    ageSeconds,
    isStale,
    relativeLabel,
    label: isStale ? `Bayat (${relativeLabel})` : `Güncel (${relativeLabel})`,
  };
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null || !Number.isFinite(seconds) || seconds < 0) {
    return EMPTY_VALUE;
  }
  const total = Math.round(seconds);
  if (total < 60) {
    return `${total} sn`;
  }
  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  if (days > 0) {
    return hours > 0 ? `${days} gün ${hours} sa` : `${days} gün`;
  }
  if (hours > 0) {
    return minutes > 0 ? `${hours} sa ${minutes} dk` : `${hours} sa`;
  }
  return secs > 0 ? `${minutes} dk ${secs} sn` : `${minutes} dk`;
}

export function formatMilliseconds(ms: number | null | undefined): string {
  if (ms == null || !Number.isFinite(ms) || ms < 0) {
    return EMPTY_VALUE;
  }
  return `${formatNumber(ms, ms >= 100 ? 0 : 1)} ms`;
}

/**
 * Güncel fiyatın [dip, zirve] aralığındaki 0..1 konumunu ve dipten % farkını
 * hesaplar. Geçersiz veya sabit aralıkta null döner.
 */
export function computeRangePosition(
  current: number | null | undefined,
  low: number | null | undefined,
  high: number | null | undefined,
): RangePosition | null {
  if (
    current == null ||
    low == null ||
    high == null ||
    !Number.isFinite(current) ||
    !Number.isFinite(low) ||
    !Number.isFinite(high) ||
    low <= 0 ||
    high <= low
  ) {
    return null;
  }
  const ratio = Math.min(1, Math.max(0, (current - low) / (high - low)));
  const aboveLowPct = ((current - low) / low) * 100;
  return { ratio, aboveLowPct };
}
