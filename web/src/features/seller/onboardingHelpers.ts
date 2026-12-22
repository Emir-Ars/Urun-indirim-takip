/**
 * "Telefon Ekle" formunun doğrulaması ve iş durumlarının Türkçe karşılıkları.
 */

import { isActiveJob } from "../../api/queries";
import type { JobResponse, OnboardingTarget } from "../../api/types";
import type { BadgeTone } from "../../components/ui/Badge";

export type StorageGb = OnboardingTarget["storage_gb"];

export const STORAGE_OPTIONS: readonly StorageGb[] = [
  16, 32, 64, 128, 256, 512, 1024, 2048,
];

export function formatStorage(gb: number): string {
  return gb >= 1024 ? `${gb / 1024} TB` : `${gb} GB`;
}

export interface OnboardingDraft {
  brand: string;
  model: string;
  storage: string;
  network: "" | "4G" | "5G";
  excludeTerms: string;
}

export type OnboardingField = "brand" | "model" | "storage" | "excludeTerms";

export const EMPTY_ONBOARDING_DRAFT: OnboardingDraft = {
  brand: "",
  model: "",
  storage: "",
  network: "",
  excludeTerms: "",
};

// Sunucu kurallarıyla aynı (app/api/portfolio_schemas.py).
const MAX_BRAND_LENGTH = 40;
const MAX_MODEL_LENGTH = 80;
const MAX_TERM_LENGTH = 40;
const MAX_TERMS = 10;
const PHONE_TEXT = /^[\p{L}\p{N}][\p{L}\p{N} .+\-()/&']*$/u;
const CAPACITY_TEXT = /\d\s*(?:gb|tb)(?![\p{L}\p{N}_])/iu;

function textError(text: string, maxLength: number): string | undefined {
  if (text.length > maxLength) {
    return `En fazla ${maxLength} karakter yazılabilir.`;
  }
  return PHONE_TEXT.test(text)
    ? undefined
    : "Yalnız harf, rakam ve . + - ( ) / & ' kullanılabilir.";
}

export interface OnboardingFormResult {
  target: OnboardingTarget | null;
  errors: Partial<Record<OnboardingField, string>>;
}

export function buildOnboardingTarget(
  draft: OnboardingDraft,
): OnboardingFormResult {
  const errors: OnboardingFormResult["errors"] = {};
  const clean = (text: string) => text.trim().replace(/\s+/g, " ");
  const brand = clean(draft.brand);
  const model = clean(draft.model);
  const terms = Array.from(
    new Set(draft.excludeTerms.split(",").map(clean).filter(Boolean)),
  );

  const brandError = brand
    ? textError(brand, MAX_BRAND_LENGTH)
    : "Markayı yazın.";
  if (brandError) errors.brand = brandError;

  const modelError = !model
    ? "Modeli yazın."
    : CAPACITY_TEXT.test(model)
      ? "Kapasiteyi model adına değil, depolama alanına yazın."
      : textError(model, MAX_MODEL_LENGTH);
  if (modelError) errors.model = modelError;

  const storage = STORAGE_OPTIONS.find((gb) => String(gb) === draft.storage);
  if (!storage) errors.storage = "Depolamayı seçin.";

  const termError =
    terms.length > MAX_TERMS
      ? `En fazla ${MAX_TERMS} ifade yazılabilir.`
      : terms.map((term) => textError(term, MAX_TERM_LENGTH)).find(Boolean);
  if (termError) errors.excludeTerms = termError;

  if (!storage || Object.keys(errors).length > 0) {
    return { target: null, errors };
  }
  return {
    target: {
      brand,
      model,
      storage_gb: storage,
      network: draft.network || null,
      exclude_terms: terms,
    },
    errors,
  };
}

/** Başarısız işi düzeltip yeniden göndermek için formu doldurur. */
export function draftFromTarget(target: OnboardingTarget): OnboardingDraft {
  return {
    brand: target.brand,
    model: target.model,
    storage: String(target.storage_gb),
    network: target.network ?? "",
    excludeTerms: (target.exclude_terms ?? []).join(", "),
  };
}

export function formatTarget(target: OnboardingTarget): string {
  const network = target.network ? ` (${target.network})` : "";
  return `${target.brand} ${target.model} ${formatStorage(target.storage_gb)}${network}`;
}

const STAGE_LABELS: Readonly<Record<string, string>> = {
  queued: "Sırada bekliyor",
  waiting_schedule: "Zamanlanmış fiyat turunun bitmesi bekleniyor",
  waiting_lock: "Süren başka bir taramanın bitmesi bekleniyor",
  retrying: "Birkaç dakika içinde yeniden denenecek",
  interrupted: "Yarıda kaldı; kaldığı yerden sürecek",
  starting: "Başlıyor",
  discovering: "Trendyol ve Hepsiburada'da aranıyor",
  saving: "Bulunan sayfalar kaydediliyor",
  collecting: "Fiyatlar okunuyor",
};

export function formatStage(job: JobResponse): string {
  if (job.cancel_requested) {
    return "İptal ediliyor";
  }
  return STAGE_LABELS[job.stage] ?? job.stage;
}

export const JOB_STATUS_LABELS: Readonly<
  Record<JobResponse["status"], string>
> = {
  queued: "Bekliyor",
  running: "Çalışıyor",
  succeeded: "Eklendi",
  failed: "Eklenemedi",
  cancelled: "İptal edildi",
};

export const JOB_STATUS_TONES: Readonly<
  Record<JobResponse["status"], BadgeTone>
> = {
  queued: "neutral",
  running: "info",
  succeeded: "success",
  failed: "danger",
  cancelled: "neutral",
};

/** Kayıt ve fiyat okuması kesilmez; o adımlarda iptal düğmesi gösterilmez. */
export function canCancel(job: JobResponse): boolean {
  return (
    isActiveJob(job) &&
    !job.cancel_requested &&
    job.stage !== "saving" &&
    job.stage !== "collecting"
  );
}

const FINISHED_VISIBLE_MS = 24 * 3600 * 1000;
const MAX_FINISHED = 3;
const PICKUP_LIMIT_MS = 60 * 1000;

/** Süren işlerin tamamı ve son 24 saatte bitenlerin en yeni üçü. */
export function visibleJobs(
  jobs: readonly JobResponse[],
  now: number,
): JobResponse[] {
  const additions = jobs.filter((job) => job.target != null);
  const finished = additions
    .filter(
      (job) =>
        !isActiveJob(job) &&
        now - Date.parse(job.completed_at ?? job.created_at) <
          FINISHED_VISIBLE_MS,
    )
    .slice(0, MAX_FINISHED);
  return [...additions.filter(isActiveJob), ...finished];
}

/** Kuyruğu izleyen süreç yeni işi saniyeler içinde alır; almadıysa kapalıdır. */
export function workerLooksStopped(
  jobs: readonly JobResponse[],
  now: number,
): boolean {
  return (
    !jobs.some((job) => job.status === "running") &&
    jobs.some(
      (job) =>
        job.status === "queued" &&
        job.stage === "queued" &&
        now - Date.parse(job.created_at) > PICKUP_LIMIT_MS,
    )
  );
}
