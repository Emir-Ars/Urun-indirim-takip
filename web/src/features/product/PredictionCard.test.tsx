import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { createQueryClient } from "../../api/queryClient";
import type {
  PredictionResponse,
  ShadowPreviewResponse,
} from "../../api/types";
import { PredictionCard } from "./PredictionCard";

const PRODUCT_KEY = "apple_iphone_15_128gb";
const PREDICTION_URL = `/api/v1/products/${PRODUCT_KEY}/prediction`;
const SHADOW_URL = `/api/v1/products/${PRODUCT_KEY}/shadow-preview`;
const SHADOW_LABEL = "Gölge Mod · Ön İzleme";
const CLOSED_TITLE = "Gösterim Kapalı · 5 Ocak 2027 Kesin Değerlendirme Kapısı";

const CLOSED_PREDICTION: PredictionResponse = {
  state: "closed",
  reasons: ["display_closed"],
  forecast: null,
  generated_at: "2026-12-16T09:00:00Z",
};

const AVAILABLE_PREDICTION: PredictionResponse = {
  state: "available",
  reasons: [],
  forecast: {
    probability: 0.642,
    model_name: "r2_platt",
    anchor_day: "2027-01-10",
    anchor_at: "2027-01-10T19:00:00Z",
    reference_price_kurus: 5599900,
    target_start: "2027-01-11",
    target_end: "2027-01-17",
    recorded_at: "2027-01-11T08:04:00Z",
    listing_count: 4,
  },
  generated_at: "2027-01-11T09:00:00Z",
};

const SHADOW_PREVIEW: ShadowPreviewResponse = {
  state: "preview",
  reasons: [],
  forecast: {
    probability: 0.229,
    model_name: "r2_platt",
    anchor_day: "2026-12-15",
    anchor_at: "2026-12-15T19:00:00Z",
    reference_price_kurus: 5724900,
    target_start: "2026-12-16",
    target_end: "2026-12-22",
    recorded_at: "2026-12-16T08:05:00Z",
    listing_count: 3,
    baseline_probability: 0.102,
    baseline_diff: 0.127,
  },
  generated_at: "2026-12-16T09:00:00Z",
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function stubApi(routes: Record<string, Response>) {
  const fetchMock = vi.fn<(input: string) => Promise<Response>>((url) => {
    const response = routes[url];
    return response
      ? Promise.resolve(response.clone())
      : Promise.reject(new Error(`beklenmeyen istek: ${url}`));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function requestedUrls(fetchMock: ReturnType<typeof stubApi>): string[] {
  return fetchMock.mock.calls.map(([url]) => url);
}

function renderCard() {
  const client = createQueryClient({ retry: false, refetchInterval: false });
  render(
    <QueryClientProvider client={client}>
      <PredictionCard productKey={PRODUCT_KEY} />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PredictionCard", () => {
  it("resmî gösterim açıkken resmî kartı gösterir ve ön izleme istemez", async () => {
    const fetchMock = stubApi({
      [PREDICTION_URL]: jsonResponse(AVAILABLE_PREDICTION),
    });

    renderCard();

    expect(await screen.findByText("%64,2")).toBeInTheDocument();
    expect(screen.getByText("7 Gün İçinde İndirim Olasılığı")).toBeVisible();
    expect(screen.getByText("55.999,00 TL")).toBeInTheDocument();
    expect(screen.queryByText(SHADOW_LABEL)).not.toBeInTheDocument();
    expect(requestedUrls(fetchMock)).toEqual([PREDICTION_URL]);
  });

  it("resmî gösterim kapalıyken gölge modelin son tahminini ön izleme olarak gösterir", async () => {
    const fetchMock = stubApi({
      [PREDICTION_URL]: jsonResponse(CLOSED_PREDICTION),
      [SHADOW_URL]: jsonResponse(SHADOW_PREVIEW),
    });

    renderCard();

    expect(await screen.findByText(SHADOW_LABEL)).toBeInTheDocument();
    expect(
      screen.getByText(
        "Resmî gösterim onayı 5 Ocak 2027 kesin değerlendirmesine kadar kapalıdır; aşağıda dondurulmuş R2 + Platt modelinin kayıtlı son gölge tahmini ön izleme olarak sunulur.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText("7 Gün İçinde En Az %5 Düşüş Olasılığı"),
    ).toBeInTheDocument();
    expect(screen.getByText("%22,9")).toBeInTheDocument();
    expect(
      screen.getByText("Sabit oran R0: %10,2 · Fark: +12,7 puan"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Referans 22:00 Fiyatı (15.12.2026)"),
    ).toBeInTheDocument();
    expect(screen.getByText("57.249,00 TL")).toBeInTheDocument();
    expect(screen.getByText("Kapsam: 3 sayfa")).toBeInTheDocument();
    expect(screen.getByText("16.12.2026 – 22.12.2026")).toBeInTheDocument();
    expect(
      screen.getByText("Model: r2_platt · Kayıt: 16.12.2026 11:05"),
    ).toBeInTheDocument();
    expect(screen.queryByText(CLOSED_TITLE)).not.toBeInTheDocument();
    expect(requestedUrls(fetchMock)).toEqual([PREDICTION_URL, SHADOW_URL]);
  });

  it("ön izleme verisi yetersizse olasılığı gizler ve gerekçeyi gösterir", async () => {
    stubApi({
      [PREDICTION_URL]: jsonResponse(CLOSED_PREDICTION),
      [SHADOW_URL]: jsonResponse({
        state: "insufficient_data",
        reasons: ["family_not_in_training", "history_below_30"],
        forecast: null,
        generated_at: "2026-12-16T09:00:00Z",
      } satisfies ShadowPreviewResponse),
    });

    renderCard();

    expect(
      await screen.findByText("Bu telefon gölge ön izlemeye dahil edilmedi"),
    ).toBeInTheDocument();
    expect(screen.getByText(SHADOW_LABEL)).toBeInTheDocument();
    expect(
      screen.getByText(
        "Bu telefon ailesi modelin eğitim verisinde bulunmuyor. Bu telefonun fiyat geçmişi henüz 30 güne ulaşmadı.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("7 Gün İçinde En Az %5 Düşüş Olasılığı"),
    ).not.toBeInTheDocument();
    expect(screen.queryByText(/%\d/)).not.toBeInTheDocument();
  });

  it.each([
    [
      "kayıt yok (unavailable)",
      jsonResponse({
        state: "unavailable",
        reasons: ["shadow_record_missing"],
        forecast: null,
        generated_at: "2026-12-16T09:00:00Z",
      } satisfies ShadowPreviewResponse),
    ],
    [
      "istek hatası",
      jsonResponse(
        {
          detail: {
            code: "shadow_preview_unavailable",
            message: "Gölge kaydı şu anda doğrulanamıyor.",
          },
        },
        503,
      ),
    ],
  ])(
    "ön izleme alınamazsa (%s) kapalı karta güvenli düşer",
    async (_label, shadowResponse) => {
      const fetchMock = stubApi({
        [PREDICTION_URL]: jsonResponse(CLOSED_PREDICTION),
        [SHADOW_URL]: shadowResponse,
      });

      renderCard();

      await waitFor(() => {
        expect(requestedUrls(fetchMock)).toEqual([PREDICTION_URL, SHADOW_URL]);
      });
      expect(await screen.findByText(CLOSED_TITLE)).toBeInTheDocument();
      expect(
        screen.getByText(/5 Ocak 2027 kesin değerlendirmesinin/),
      ).toBeInTheDocument();
      expect(screen.queryByText(SHADOW_LABEL)).not.toBeInTheDocument();
      expect(
        screen.queryByText("Tahmin kaydı şu anda okunamıyor"),
      ).not.toBeInTheDocument();
      expect(
        screen.queryByLabelText("Gölge ön izleme yükleniyor"),
      ).not.toBeInTheDocument();
    },
  );
});
