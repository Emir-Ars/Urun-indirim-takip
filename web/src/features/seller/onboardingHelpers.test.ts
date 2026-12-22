import { describe, expect, it } from "vitest";

import type { JobResponse } from "../../api/types";
import { makeJob } from "../../test/sellerFixtures";
import {
  buildOnboardingTarget,
  canCancel,
  draftFromTarget,
  EMPTY_ONBOARDING_DRAFT,
  formatStage,
  formatStorage,
  formatTarget,
  visibleJobs,
  workerLooksStopped,
  type OnboardingDraft,
} from "./onboardingHelpers";

const DRAFT: OnboardingDraft = {
  brand: " Oppo ",
  model: "Reno  12",
  storage: "256",
  network: "5G",
  excludeTerms: "F, Pro,, F ",
};
const NOW = Date.parse("2026-12-22T10:00:00Z");

describe("buildOnboardingTarget", () => {
  it("boşlukları temizler, yinelenen ifadeleri tek yazar", () => {
    expect(buildOnboardingTarget(DRAFT)).toEqual({
      target: {
        brand: "Oppo",
        model: "Reno 12",
        storage_gb: 256,
        network: "5G",
        exclude_terms: ["F", "Pro"],
      },
      errors: {},
    });
  });

  it("boş formda zorunlu üç alanı söyler", () => {
    const { target, errors } = buildOnboardingTarget(EMPTY_ONBOARDING_DRAFT);
    expect(target).toBeNull();
    expect(Object.keys(errors).sort()).toEqual(["brand", "model", "storage"]);
  });

  it.each([
    ["Galaxy A56 256 GB", "Kapasiteyi model adına değil"],
    ["Galaxy A56 1tb", "Kapasiteyi model adına değil"],
    ["Galaxy <A56>", "Yalnız harf, rakam"],
    ["x".repeat(81), "En fazla 80 karakter"],
  ])("model adını sunucudan önce reddeder: %s", (model, message) => {
    const { target, errors } = buildOnboardingTarget({ ...DRAFT, model });
    expect(target).toBeNull();
    expect(errors.model).toContain(message);
  });

  it("Türkçe harfleri ve mağaza adlarındaki işaretleri kabul eder", () => {
    for (const model of ["Şık+ (2026)", "Phone (3a)", "S23+", "12 GBX"]) {
      expect(buildOnboardingTarget({ ...DRAFT, model }).errors).toEqual({});
    }
  });

  it("hariç ifadelerin sayısını ve uzunluğunu sınırlar", () => {
    const many = Array.from({ length: 11 }, (_, i) => `t${i}`).join(",");
    expect(
      buildOnboardingTarget({ ...DRAFT, excludeTerms: many }).errors
        .excludeTerms,
    ).toContain("En fazla 10");
    expect(
      buildOnboardingTarget({ ...DRAFT, excludeTerms: "a".repeat(41) }).errors
        .excludeTerms,
    ).toContain("En fazla 40");
  });

  it("işin hedefinden doldurulan form aynı hedefi üretir", () => {
    const { target } = buildOnboardingTarget(DRAFT);
    if (!target) throw new Error("hedef yok");
    expect(buildOnboardingTarget(draftFromTarget(target)).target).toEqual(
      target,
    );
  });
});

describe("iş görünümü", () => {
  it("kapasite ve hedefi okunur yazar", () => {
    expect(formatStorage(512)).toBe("512 GB");
    expect(formatStorage(2048)).toBe("2 TB");
    expect(
      formatTarget({
        brand: "Oppo",
        model: "Reno 12",
        storage_gb: 1024,
        network: "4G",
      }),
    ).toBe("Oppo Reno 12 1 TB (4G)");
  });

  it("aşamayı Türkçe yazar, bilinmeyeni gizlemez, iptal isteğini öne alır", () => {
    expect(formatStage(makeJob({ stage: "waiting_schedule" }))).toContain(
      "fiyat turunun",
    );
    expect(formatStage(makeJob({ stage: "yeni_asama" }))).toBe("yeni_asama");
    expect(
      formatStage(makeJob({ stage: "discovering", cancel_requested: true })),
    ).toBe("İptal ediliyor");
  });

  it("iptali yalnız kesilebilen adımlarda sunar", () => {
    const running = (stage: string, extra: Partial<JobResponse> = {}) =>
      makeJob({ status: "running", stage, ...extra });
    expect(canCancel(makeJob({}))).toBe(true);
    expect(canCancel(running("discovering"))).toBe(true);
    expect(canCancel(running("discovering", { cancel_requested: true }))).toBe(
      false,
    );
    expect(canCancel(running("saving"))).toBe(false);
    expect(canCancel(running("collecting"))).toBe(false);
    expect(canCancel(makeJob({ status: "succeeded" }))).toBe(false);
  });

  it("süren işlerin tümünü, son 24 saatte bitenlerin üçünü gösterir", () => {
    const done = (id: string, completed_at: string) =>
      makeJob({ id, status: "failed", stage: "failed", completed_at });
    const shown = visibleJobs(
      [
        done("a", "2026-12-22T09:00:00Z"),
        makeJob({ id: "suren", status: "running" }),
        done("b", "2026-12-22T08:00:00Z"),
        done("c", "2026-12-22T07:00:00Z"),
        done("d", "2026-12-22T06:00:00Z"),
        done("eski", "2026-12-21T09:59:00Z"),
        makeJob({ id: "hedefsiz", target: null }),
      ],
      NOW,
    );
    expect(shown.map((job) => job.id)).toEqual(["suren", "a", "b", "c"]);
  });

  it("süreci yalnız alınmayan iş bir dakikayı geçince kapalı sayar", () => {
    const old = makeJob({ created_at: "2026-12-22T09:58:00Z" });
    const fresh = makeJob({ created_at: "2026-12-22T09:59:30Z" });
    expect(workerLooksStopped([old], NOW)).toBe(true);
    expect(workerLooksStopped([fresh], NOW)).toBe(false);
    // Başka iş çalışıyorsa ya da worker işi alıp bekletiyorsa süreç açıktır.
    expect(workerLooksStopped([old, makeJob({ status: "running" })], NOW)).toBe(
      false,
    );
    expect(
      workerLooksStopped([{ ...old, stage: "waiting_schedule" }], NOW),
    ).toBe(false);
  });
});
