import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type {
  CompareResponse,
  ProductResponse,
  ProductsResponse,
} from "../api/types";
import { saveCompareItems } from "../lib/compareStorage";
import { ThemeProvider } from "../theme/ThemeProvider";
import { ComparePage } from "./ComparePage";

function requestUrl(input: string | URL | Request): string {
  if (typeof input === "string") {
    return input;
  }
  return input instanceof URL ? input.toString() : input.url;
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function makeProductResponse(
  key: string,
  brand: string,
  model: string,
  price: number,
  platformName: string,
): ProductResponse {
  return {
    product: {
      product_id: key === "apple_iphone_16_128" ? 1 : 2,
      product_key: key,
      brand,
      model,
      storage_gb: 128,
      active: true,
    },
    state: "offer",
    current: {
      run_id: 10,
      product_id: 1,
      run_started_at: "2026-12-03T07:00:00Z",
      run_finished_at: "2026-12-03T07:30:00Z",
      planned_pages: 4,
      answered_pages: 4,
      offer_pages: 4,
      sold_out_pages: 0,
      error_pages: 0,
      best_price: price,
      best_listing_id: "l-1",
      best_checked_at: "2026-12-03T07:10:00Z",
      last_checked_at: "2026-12-03T07:10:00Z",
      previous_run_id: null,
      previous_best_price: null,
      hours_since_previous: null,
      comparable_with_previous: false,
      planned_listing_ids: ["l-1"],
      partial: false,
      unchecked_pages: 0,
    },
    checks: [],
    best_offer: {
      run_id: 10,
      listing_id: "l-1",
      product_id: 1,
      platform: platformName.toLowerCase(),
      platform_name: platformName,
      platform_active: true,
      url: "https://www.trendyol.com/p-1",
      offer_url: "https://www.trendyol.com/p-1",
      color: "Siyah",
      listing_active: true,
      checked_at: "2026-12-03T07:10:00Z",
      outcome: "offer",
      current_price: price,
      original_price: null,
      seller_name: "Resmi Mağaza",
      seller_rating: 9.8,
      seller_rating_scale: 10,
      stock_status: "Stokta Var",
      error_code: null,
    },
    last_successful_offer: null,
    history: [
      {
        run_id: 9,
        product_id: 1,
        run_started_at: "2026-12-02T19:00:00Z",
        run_finished_at: "2026-12-02T19:30:00Z",
        planned_pages: 4,
        answered_pages: 4,
        offer_pages: 4,
        sold_out_pages: 0,
        error_pages: 0,
        best_price: price + 100000,
        best_listing_id: "l-1",
        best_checked_at: "2026-12-02T19:10:00Z",
        last_checked_at: "2026-12-02T19:10:00Z",
        previous_run_id: null,
        previous_best_price: null,
        hours_since_previous: null,
        comparable_with_previous: false,
        planned_listing_ids: ["l-1"],
        partial: false,
        unchecked_pages: 0,
      },
      {
        run_id: 10,
        product_id: 1,
        run_started_at: "2026-12-03T07:00:00Z",
        run_finished_at: "2026-12-03T07:30:00Z",
        planned_pages: 4,
        answered_pages: 4,
        offer_pages: 4,
        sold_out_pages: 0,
        error_pages: 0,
        best_price: price,
        best_listing_id: "l-1",
        best_checked_at: "2026-12-03T07:10:00Z",
        last_checked_at: "2026-12-03T07:10:00Z",
        previous_run_id: 9,
        previous_best_price: price + 100000,
        hours_since_previous: 12,
        comparable_with_previous: true,
        planned_listing_ids: ["l-1"],
        partial: false,
        unchecked_pages: 0,
      },
    ],
    cimri_history: [],
    statistics: {
      source_run_id: 10,
      scope_started_at: null,
      scope_ended_at: null,
      scope_runs: 10,
      planned_listing_ids: ["l-1"],
      low_30d: {
        value: price,
        reasons: [],
        period_started_at: null,
        period_ended_at: null,
        observations: 10,
      },
      high_in_scope: {
        value: price + 200000,
        reasons: [],
        period_started_at: null,
        period_ended_at: null,
        observations: 10,
      },
      volatility_30d: {
        value: 1.8,
        reasons: [],
        period_started_at: null,
        period_ended_at: null,
        observations: 10,
        transitions: 14,
        days: 7,
      },
    },
    generated_at: "2026-12-03T08:00:00Z",
    currency: "TRY",
    price_age_seconds: 120,
    is_stale: false,
  };
}

const CATALOG: ProductsResponse = [
  {
    product_id: 1,
    product_key: "apple_iphone_16_128",
    brand: "Apple",
    model: "iPhone 16",
    storage_gb: 128,
    active: true,
  },
  {
    product_id: 2,
    product_key: "samsung_galaxy_s25_128",
    brand: "Samsung",
    model: "Galaxy S25",
    storage_gb: 128,
    active: true,
  },
];

function renderCompare(initialEntry: string) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, refetchInterval: false },
    },
  });
  return render(
    <ThemeProvider initialTheme="light">
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route path="/karsilastir" element={<ComparePage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe("ComparePage", () => {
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

  it("URL'den 2 telefonu tek /api/v1/compare isteğiyle yükler ve Baz=100 geçişini çalıştırır", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/api/v1/products") {
        return Promise.resolve(jsonResponse(CATALOG));
      }
      if (url.startsWith("/api/v1/compare?")) {
        const body: CompareResponse = {
          items: [
            makeProductResponse(
              "apple_iphone_16_128",
              "Apple",
              "iPhone 16",
              5724900,
              "Trendyol",
            ),
            makeProductResponse(
              "samsung_galaxy_s25_128",
              "Samsung",
              "Galaxy S25",
              4999900,
              "Hepsiburada",
            ),
          ],
          generated_at: "2026-12-03T08:00:00Z",
          currency: "TRY",
        };
        return Promise.resolve(jsonResponse(body));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderCompare(
      "/karsilastir?keys=apple_iphone_16_128,samsung_galaxy_s25_128",
    );

    expect(
      await screen.findByText("Yan Yana Özet Karşılaştırma"),
    ).toBeInTheDocument();
    expect(screen.getByText("En ucuz seçenek")).toBeInTheDocument();
    expect(screen.getAllByText("49.999,00 TL").length).toBeGreaterThanOrEqual(
      1,
    );
    expect(screen.getAllByText("57.249,00 TL").length).toBeGreaterThanOrEqual(
      1,
    );

    const normButton = screen.getByRole("button", {
      name: "Baz=100 (Normalize)",
    });
    fireEvent.click(normButton);
    expect(normButton).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("img", {
        name: "Baz 100 normalize çoklu fiyat karşılaştırma grafiği",
      }),
    ).toBeInTheDocument();
  });

  it("parametresiz açıldığında sepetteki 2 telefonu otomatik yükler", async () => {
    saveCompareItems([
      { key: "apple_iphone_16_128", label: "Apple iPhone 16 128 GB" },
      { key: "samsung_galaxy_s25_128", label: "Samsung Galaxy S25 128 GB" },
    ]);

    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/api/v1/products") {
        return Promise.resolve(jsonResponse(CATALOG));
      }
      if (url.startsWith("/api/v1/compare?")) {
        const body: CompareResponse = {
          items: [
            makeProductResponse(
              "apple_iphone_16_128",
              "Apple",
              "iPhone 16",
              5724900,
              "Trendyol",
            ),
            makeProductResponse(
              "samsung_galaxy_s25_128",
              "Samsung",
              "Galaxy S25",
              4999900,
              "Hepsiburada",
            ),
          ],
          generated_at: "2026-12-03T08:00:00Z",
          currency: "TRY",
        };
        return Promise.resolve(jsonResponse(body));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderCompare("/karsilastir");

    expect(
      await screen.findByText("Yan Yana Özet Karşılaştırma"),
    ).toBeInTheDocument();
  });

  it("2'den az telefon seçiliyken /api/v1/compare isteği atmaz ve yönlendirme gösterir", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/api/v1/products") {
        return Promise.resolve(jsonResponse(CATALOG));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderCompare("/karsilastir?keys=apple_iphone_16_128");

    expect(
      await screen.findByText("Karşılaştırma için en az 2 telefon seçin"),
    ).toBeInTheDocument();
    const compareCalls = fetchMock.mock.calls.filter(([input]) =>
      requestUrl(input).startsWith("/api/v1/compare"),
    );
    expect(compareCalls).toHaveLength(0);
  });
});
