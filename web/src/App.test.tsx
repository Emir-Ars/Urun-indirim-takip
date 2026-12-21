import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type {
  DeliveryResponse,
  HealthResponse,
  LivenessResponse,
  OverviewResponse,
  ProductSummaryResponse,
} from "./api/types";
import { AppRoutes } from "./App";
import { makeAdvice, makeOverview } from "./test/sellerFixtures";
import { ThemeProvider } from "./theme/ThemeProvider";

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

function renderRoute(initialEntry: string) {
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
        <MemoryRouter initialEntries={[initialEntry]}>
          <AppRoutes />
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe("AppRoutes ve üst gezinme kabuğu", () => {
  const fetchMock =
    vi.fn<(input: string | URL | Request) => Promise<Response>>();

  beforeEach(() => {
    window.localStorage.clear();
    window.sessionStorage.clear();
    document.documentElement.classList.remove("dark");
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("ana sayfada canlı API ve doğrulanmış teslim rozetini gösterir", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/health") {
        const body = { ready: true } satisfies HealthResponse;
        return Promise.resolve(jsonResponse(body));
      }
      if (url === "/livez") {
        const body = { alive: true } satisfies LivenessResponse;
        return Promise.resolve(jsonResponse(body));
      }
      if (url === "/api/v1/delivery") {
        const body = {
          mode: "delivery",
          verified: true,
          database: "fiyat_takip_delivery",
          captured_at: "2026-12-03T07:05:00Z",
          prepared_at: "2026-12-03T07:10:00Z",
          code_commit: "13bbe79a5b6b2d05367da32a7f2efb00bcecd9ee",
          bundle_sha256_short: "abcdef123456",
          generated_at: "2026-12-03T08:00:00Z",
        } satisfies DeliveryResponse;
        return Promise.resolve(jsonResponse(body));
      }
      if (url === "/api/v1/overview") {
        const body = {
          counts: {
            total: 1,
            offer: 1,
            sold_out: 0,
            unverified: 0,
            no_history: 0,
            stale: 0,
          },
          brands: [{ brand: "Apple", products: 1, offers: 1 }],
          platform_leaders: [
            { platform: "trendyol", platform_name: "Trendyol", products: 1 },
          ],
          top_drops: [],
          near_low: [],
          last_run: null,
          generated_at: "2026-12-03T08:00:00Z",
          currency: "TRY",
        } satisfies OverviewResponse;
        return Promise.resolve(jsonResponse(body));
      }
      if (url.startsWith("/api/v1/products/summary")) {
        const body = {
          items: [],
          total_count: 1,
          filtered_count: 0,
          generated_at: "2026-12-03T08:00:00Z",
          currency: "TRY",
        } satisfies ProductSummaryResponse;
        return Promise.resolve(jsonResponse(body));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderRoute("/");

    expect(
      screen.getByRole("heading", {
        level: 1,
        name: "Piyasa Nabzı ve Katalog",
      }),
    ).toBeInTheDocument();
    expect(await screen.findByText("API Canlı")).toBeInTheDocument();
    expect(
      await screen.findByText("Teslim · 03.12.2026 10:05"),
    ).toBeInTheDocument();
  });

  it("süreç ayakta ama veritabanı hazır değilken Hazırlanıyor durumunu gösterir", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/health") {
        return Promise.resolve(
          jsonResponse(
            { detail: { code: "api_not_ready", message: "DB bekleniyor." } },
            503,
          ),
        );
      }
      if (url === "/livez") {
        const body = { alive: true } satisfies LivenessResponse;
        return Promise.resolve(jsonResponse(body));
      }
      if (url === "/api/v1/delivery") {
        const body = {
          mode: "local",
          verified: false,
          database: null,
          captured_at: null,
          prepared_at: null,
          code_commit: null,
          bundle_sha256_short: null,
          generated_at: "2026-12-03T08:00:00Z",
        } satisfies DeliveryResponse;
        return Promise.resolve(jsonResponse(body));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderRoute("/sistem");

    expect(
      screen.getByRole("heading", {
        level: 1,
        name: "Sistem ve API Sağlığı",
      }),
    ).toBeInTheDocument();
    expect(await screen.findByText("Hazırlanıyor")).toBeInTheDocument();
    expect(await screen.findByText("Yerel Kurulum")).toBeInTheDocument();
  });

  it("telefon detay, karşılaştırma ve 404 rotalarını doğru açar", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url.startsWith("/api/v1/products/apple_iphone_16_128")) {
        return Promise.resolve(
          jsonResponse(
            {
              detail: {
                code: "product_not_found",
                message: "Telefon bulunamadı.",
              },
            },
            404,
          ),
        );
      }
      return Promise.resolve(
        jsonResponse(
          { detail: { code: "api_not_ready", message: "Kapalı." } },
          503,
        ),
      );
    });

    const detail = renderRoute("/telefon/apple_iphone_16_128");
    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Telefon bulunamadı",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("apple_iphone_16_128")).toBeInTheDocument();
    detail.unmount();

    const compare = renderRoute("/karsilastir");
    expect(
      screen.getByRole("heading", {
        level: 1,
        name: "Telefonları Yan Yana Karşılaştır",
      }),
    ).toBeInTheDocument();
    compare.unmount();

    renderRoute("/tanimsiz-yol");
    expect(
      screen.getByRole("heading", { level: 1, name: "Sayfa bulunamadı" }),
    ).toBeInTheDocument();
  });

  it("/satici rotasını açar ve üst gezinmede Satıcı bağlantısını gösterir", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/api/v1/seller/overview") {
        return Promise.resolve(jsonResponse(makeOverview()));
      }
      if (url.endsWith("/pricing-advice")) {
        return Promise.resolve(jsonResponse(makeAdvice()));
      }
      return Promise.resolve(
        jsonResponse(
          { detail: { code: "api_not_ready", message: "Kapalı." } },
          503,
        ),
      );
    });

    const view = renderRoute("/satici");
    expect(
      screen.getByRole("heading", { level: 1, name: "Satıcı Karar Paneli" }),
    ).toBeInTheDocument();
    const desktopNav = screen.getByRole("navigation", { name: "Ana gezinme" });
    const sellerLink = within(desktopNav).getByRole("link", { name: "Satıcı" });
    expect(sellerLink).toHaveAttribute("href", "/satici");
    expect(sellerLink).toHaveAttribute("aria-current", "page");
    expect(
      within(
        screen.getByRole("navigation", { name: "Mobil gezinme" }),
      ).getByRole("link", { name: "Satıcı" }),
    ).toBeInTheDocument();
    view.unmount();

    renderRoute("/satici/apple_iphone_16_128");
    expect(
      await screen.findByRole("heading", {
        level: 2,
        name: "Apple iPhone 16 128 GB",
      }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("article", { name: "Dengeli stratejisi" }),
    ).toBeInTheDocument();
  });
});
