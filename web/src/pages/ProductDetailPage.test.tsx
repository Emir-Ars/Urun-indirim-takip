import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { PredictionResponse, ProductResponse } from "../api/types";
import { ThemeProvider } from "../theme/ThemeProvider";
import { ProductDetailPage } from "./ProductDetailPage";

function requestUrl(input: string | URL | Request): string {
  if (typeof input === "string") {
    return input;
  }
  return input instanceof URL ? input.toString() : input.url;
}

function jsonResponse(
  body: unknown,
  status = 200,
  extraHeaders: Record<string, string> = {},
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...extraHeaders },
  });
}

const SAMPLE_PRODUCT: ProductResponse = {
  product: {
    product_id: 1,
    product_key: "apple_iphone_16_128",
    brand: "Apple",
    model: "iPhone 16",
    storage_gb: 128,
    active: true,
  },
  state: "offer",
  current: {
    run_id: 42,
    product_id: 1,
    run_started_at: "2026-12-03T07:00:00Z",
    run_finished_at: "2026-12-03T07:30:00Z",
    planned_pages: 2,
    answered_pages: 2,
    offer_pages: 2,
    sold_out_pages: 0,
    error_pages: 0,
    best_price: 5724900,
    best_listing_id: "ty-1",
    best_checked_at: "2026-12-03T07:10:00Z",
    last_checked_at: "2026-12-03T07:12:00Z",
    previous_run_id: 41,
    previous_best_price: 5850000,
    hours_since_previous: 12,
    comparable_with_previous: true,
    planned_listing_ids: ["hb-1", "ty-1"],
    partial: false,
    unchecked_pages: 0,
  },
  checks: [
    {
      run_id: 42,
      listing_id: "ty-1",
      product_id: 1,
      platform: "trendyol",
      platform_name: "Trendyol",
      platform_active: true,
      url: "https://www.trendyol.com/apple/iphone-16-p-1",
      offer_url: "https://www.trendyol.com/apple/iphone-16-p-1",
      color: "Siyah",
      listing_active: true,
      checked_at: "2026-12-03T07:10:00Z",
      outcome: "offer",
      current_price: 5724900,
      original_price: 5999900,
      seller_name: "Trendyol Satıcı",
      seller_rating: 9.8,
      seller_rating_scale: 10,
      stock_status: "Stokta Var",
      error_code: null,
    },
    {
      run_id: 42,
      listing_id: "hb-1",
      product_id: 1,
      platform: "hepsiburada",
      platform_name: "Hepsiburada",
      platform_active: true,
      url: "https://www.hepsiburada.com/apple-iphone-16-p-2",
      offer_url: "https://www.hepsiburada.com/apple-iphone-16-p-2",
      color: "Beyaz",
      listing_active: true,
      checked_at: "2026-12-03T07:12:00Z",
      outcome: "offer",
      current_price: 5849900,
      original_price: null,
      seller_name: "HB Satıcı",
      seller_rating: 9.5,
      seller_rating_scale: 10,
      stock_status: "Kritik Stok",
      error_code: null,
    },
  ],
  best_offer: {
    run_id: 42,
    listing_id: "ty-1",
    product_id: 1,
    platform: "trendyol",
    platform_name: "Trendyol",
    platform_active: true,
    url: "https://www.trendyol.com/apple/iphone-16-p-1",
    offer_url: "https://www.trendyol.com/apple/iphone-16-p-1",
    color: "Siyah",
    listing_active: true,
    checked_at: "2026-12-03T07:10:00Z",
    outcome: "offer",
    current_price: 5724900,
    original_price: 5999900,
    seller_name: "Trendyol Satıcı",
    seller_rating: 9.8,
    seller_rating_scale: 10,
    stock_status: "Stokta Var",
    error_code: null,
  },
  last_successful_offer: null,
  history: [
    {
      run_id: 41,
      product_id: 1,
      run_started_at: "2026-12-02T19:00:00Z",
      run_finished_at: "2026-12-02T19:30:00Z",
      planned_pages: 2,
      answered_pages: 2,
      offer_pages: 2,
      sold_out_pages: 0,
      error_pages: 0,
      best_price: 5850000,
      best_listing_id: "ty-1",
      best_checked_at: "2026-12-02T19:10:00Z",
      last_checked_at: "2026-12-02T19:12:00Z",
      previous_run_id: null,
      previous_best_price: null,
      hours_since_previous: null,
      comparable_with_previous: false,
      planned_listing_ids: ["hb-1", "ty-1"],
      partial: false,
      unchecked_pages: 0,
    },
    {
      run_id: 42,
      product_id: 1,
      run_started_at: "2026-12-03T07:00:00Z",
      run_finished_at: "2026-12-03T07:30:00Z",
      planned_pages: 2,
      answered_pages: 2,
      offer_pages: 2,
      sold_out_pages: 0,
      error_pages: 0,
      best_price: 5724900,
      best_listing_id: "ty-1",
      best_checked_at: "2026-12-03T07:10:00Z",
      last_checked_at: "2026-12-03T07:12:00Z",
      previous_run_id: 41,
      previous_best_price: 5850000,
      hours_since_previous: 12,
      comparable_with_previous: true,
      planned_listing_ids: ["hb-1", "ty-1"],
      partial: false,
      unchecked_pages: 0,
    },
  ],
  cimri_history: [
    {
      day: "2026-11-30",
      price_kurus: 5650000,
      source: "cimri",
      source_product_id: "999",
      source_url: "https://www.cimri.com/p-999",
      captured_at: "2026-12-01T07:00:00Z",
    },
  ],
  statistics: {
    source_run_id: 42,
    scope_started_at: "2026-11-01T07:00:00Z",
    scope_ended_at: "2026-12-03T07:30:00Z",
    scope_runs: 60,
    planned_listing_ids: ["hb-1", "ty-1"],
    low_30d: {
      value: 5600000,
      reasons: [],
      period_started_at: "2026-11-03T07:00:00Z",
      period_ended_at: "2026-12-03T07:30:00Z",
      observations: 58,
    },
    high_in_scope: {
      value: 6100000,
      reasons: [],
      period_started_at: "2026-11-01T07:00:00Z",
      period_ended_at: "2026-12-03T07:30:00Z",
      observations: 60,
    },
    volatility_30d: {
      value: 1.85,
      reasons: [],
      period_started_at: "2026-11-03T07:00:00Z",
      period_ended_at: "2026-12-03T07:30:00Z",
      observations: 58,
      transitions: 30,
      days: 28,
    },
  },
  generated_at: "2026-12-03T08:00:00Z",
  currency: "TRY",
  price_age_seconds: 3000,
  is_stale: false,
};

const CLOSED_PREDICTION: PredictionResponse = {
  state: "closed",
  reasons: ["display_closed"],
  forecast: null,
  generated_at: "2026-12-03T08:00:00Z",
};

function renderDetail(productKey = "apple_iphone_16_128") {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        refetchInterval: false,
        refetchOnWindowFocus: false,
      },
    },
  });

  return render(
    <ThemeProvider initialTheme="light">
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={[`/telefon/${productKey}`]}>
          <Routes>
            <Route
              path="/telefon/:productKey"
              element={<ProductDetailPage />}
            />
            <Route path="/" element={<div>Ana Sayfa</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe("ProductDetailPage (Faz B.3)", () => {
  const fetchMock =
    vi.fn<(input: string | URL | Request) => Promise<Response>>();

  beforeEach(() => {
    window.sessionStorage.clear();
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("hero, platform karşılaştırması, iki grafik, kapalı tahmin ve satıcı tablosunu gösterir", async () => {
    const requestedUrls: string[] = [];
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      requestedUrls.push(url);
      if (url.startsWith("/api/v1/products/apple_iphone_16_128/prediction")) {
        return Promise.resolve(jsonResponse(CLOSED_PREDICTION));
      }
      if (url.startsWith("/api/v1/products/apple_iphone_16_128")) {
        return Promise.resolve(jsonResponse(SAMPLE_PRODUCT));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderDetail();

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Apple iPhone 16 128 GB",
      }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("57.249,00 TL").length).toBeGreaterThanOrEqual(
      1,
    );
    expect(screen.getByText("En ucuz platform")).toBeInTheDocument();
    expect(screen.getByText("Kendi Fiyat Geçmişimiz")).toBeInTheDocument();
    expect(
      screen.getByText("Cimri 1 Yıllık Piyasa Geçmişi"),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/5 Ocak 2027 Kesin Değerlendirme Kapısı/),
    ).toBeInTheDocument();

    const sellerLink = screen.getByRole("link", { name: "Satıcıya Git" });
    expect(sellerLink).toHaveAttribute(
      "href",
      "https://www.trendyol.com/apple/iphone-16-p-1",
    );

    // Kendi geçmiş gün seçicisi değişince API yeni parametreyle çağrılır.
    const ownRangeGroup = screen.getByRole("group", {
      name: "Kendi fiyat geçmişi gün aralığı",
    });
    const btn90 = ownRangeGroup.querySelector("button:nth-child(4)");
    if (!btn90) throw new Error("90g düğmesi bulunamadı");
    fireEvent.click(btn90);
    await screen.findByRole("heading", {
      level: 1,
      name: "Apple iPhone 16 128 GB",
    });
    expect(requestedUrls.some((url) => url.includes("history_days=90"))).toBe(
      true,
    );

    // Karşılaştırmaya Ekle sepeti günceller.
    fireEvent.click(
      screen.getByRole("button", { name: "Karşılaştırmaya Ekle" }),
    );
    expect(
      screen.getByRole("button", { name: "Karşılaştırmada (Çıkar)" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Karşılaştırma (1/4)")).toBeInTheDocument();
  });

  it("tahmin ucu 503 verse bile fiyat ekranı eksiksiz çalışır", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url.startsWith("/api/v1/products/apple_iphone_16_128/prediction")) {
        return Promise.resolve(
          jsonResponse(
            {
              detail: {
                code: "prediction_unavailable",
                message: "Tahmin kaydı doğrulanamıyor.",
              },
            },
            503,
            { "X-Request-ID": "req-pred-503" },
          ),
        );
      }
      if (url.startsWith("/api/v1/products/apple_iphone_16_128")) {
        return Promise.resolve(jsonResponse(SAMPLE_PRODUCT));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderDetail();

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Apple iPhone 16 128 GB",
      }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("Tahmin kaydı şu anda okunamıyor"),
    ).toBeInTheDocument();
    expect(screen.getByText("İstek kimliği: req-pred-503")).toBeInTheDocument();
  });

  it("bulunamayan ürün anahtarında 404 kartını gösterir", async () => {
    fetchMock.mockImplementation(() =>
      Promise.resolve(
        jsonResponse(
          {
            detail: {
              code: "product_not_found",
              message: "Telefon bulunamadı.",
            },
          },
          404,
        ),
      ),
    );

    renderDetail("olmayan_telefon_128");

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Telefon bulunamadı",
      }),
    ).toBeInTheDocument();
  });
});
