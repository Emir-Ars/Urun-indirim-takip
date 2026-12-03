import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type {
  OverviewResponse,
  ProductSummaryItem,
  ProductSummaryResponse,
} from "../api/types";
import { OverviewPage } from "./OverviewPage";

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

function makeItem(
  id: number,
  key: string,
  brand: string,
  model: string,
  storageGb: number,
  bestPrice: number,
  overrides: Partial<ProductSummaryItem> = {},
): ProductSummaryItem {
  return {
    product: {
      product_id: id,
      product_key: key,
      brand,
      model,
      storage_gb: storageGb,
      active: true,
    },
    state: "offer",
    run_id: 42,
    best_price: bestPrice,
    previous_best_price: bestPrice + 100000,
    price_change_kurus: -100000,
    price_change_pct: -2.0,
    comparable_with_previous: true,
    platform: "trendyol",
    platform_name: "Trendyol",
    seller_name: "Yetkili Satıcı",
    stock_status: "Stokta Var",
    checked_at: new Date().toISOString(),
    planned_pages: 4,
    answered_pages: 4,
    error_pages: 0,
    partial: false,
    is_stale: false,
    low_30d_price: bestPrice,
    offer_url: `https://www.trendyol.com/p-${id}`,
    url: `https://www.trendyol.com/p-${id}`,
    ...overrides,
  };
}

const FIRST_ITEM = makeItem(
  1,
  "apple_iphone_16_128",
  "Apple",
  "iPhone 16",
  128,
  5724900,
  {
    price_change_kurus: -200000,
    price_change_pct: -3.4,
    previous_best_price: 5924900,
  },
);

const SAMPLE_ITEMS: ProductSummaryItem[] = [
  FIRST_ITEM,
  makeItem(2, "samsung_s25_256", "Samsung", "Galaxy S25", 256, 4899900, {
    platform: "hepsiburada",
    platform_name: "Hepsiburada",
    low_30d_price: 4700000,
  }),
  makeItem(3, "xiaomi_14t_256", "Xiaomi", "14T", 256, 3299900),
  makeItem(4, "honor_200_256", "Honor", "200", 256, 2499900),
  makeItem(5, "redmi_note_14_128", "Xiaomi", "Redmi Note 14", 128, 1599900),
];

const SAMPLE_OVERVIEW: OverviewResponse = {
  counts: {
    total: 5,
    offer: 5,
    sold_out: 0,
    unverified: 0,
    no_history: 0,
    stale: 0,
  },
  brands: [
    { brand: "Apple", products: 1, offers: 1 },
    { brand: "Samsung", products: 1, offers: 1 },
    { brand: "Xiaomi", products: 2, offers: 2 },
    { brand: "Honor", products: 1, offers: 1 },
  ],
  platform_leaders: [
    { platform: "trendyol", platform_name: "Trendyol", products: 4 },
    { platform: "hepsiburada", platform_name: "Hepsiburada", products: 1 },
  ],
  top_drops: [FIRST_ITEM],
  near_low: [FIRST_ITEM],
  last_run: {
    run_id: 42,
    trigger: "scheduled",
    status: "completed",
    started_at: "2026-12-03T07:00:00Z",
    finished_at: "2026-12-03T07:31:00Z",
    duration_seconds: 1860,
    planned_count: 100,
    offer_count: 85,
    sold_out_count: 12,
    error_count: 3,
    unchecked_count: 0,
    error_codes: [],
  },
  generated_at: "2026-12-03T08:00:00Z",
  currency: "TRY",
};

function renderOverview(initialEntry = "/") {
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
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialEntry]}>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/karsilastir" element={<div>Karşılaştır Hedefi</div>} />
          <Route
            path="/telefon/:productKey"
            element={<div>Detay Hedefi</div>}
          />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("OverviewPage (Faz B.2)", () => {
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

  it("KPI şeridini, fırsat vitrinini ve katalog tablosunu gösterir", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/api/v1/overview") {
        return Promise.resolve(jsonResponse(SAMPLE_OVERVIEW));
      }
      if (url.startsWith("/api/v1/products/summary")) {
        const body = {
          items: SAMPLE_ITEMS,
          total_count: SAMPLE_ITEMS.length,
          filtered_count: SAMPLE_ITEMS.length,
          generated_at: "2026-12-03T08:00:00Z",
          currency: "TRY",
        } satisfies ProductSummaryResponse;
        return Promise.resolve(jsonResponse(body));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderOverview("/");

    expect(await screen.findByText("5 teklifli")).toBeInTheDocument();
    expect(screen.getByText("#42")).toBeInTheDocument();
    expect(screen.getByText("En Çok Düşenler")).toBeInTheDocument();
    expect(screen.getByText("30 Günlük Dibe En Yakınlar")).toBeInTheDocument();
    expect(
      await screen.findByText("5 / 5 telefon gösteriliyor"),
    ).toBeInTheDocument();
    expect(screen.getAllByText("57.249,00 TL").length).toBeGreaterThanOrEqual(
      1,
    );
    expect(screen.getByText("Samsung Galaxy S25 256 GB")).toBeInTheDocument();
  });

  it("URL query parametrelerini API sorgusuna (TL → kuruş) çevirir ve kart görünümüne geçer", async () => {
    const requestedUrls: string[] = [];
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      requestedUrls.push(url);
      if (url === "/api/v1/overview") {
        return Promise.resolve(jsonResponse(SAMPLE_OVERVIEW));
      }
      if (url.startsWith("/api/v1/products/summary")) {
        const body = {
          items: [FIRST_ITEM],
          total_count: 5,
          filtered_count: 1,
          generated_at: "2026-12-03T08:00:00Z",
          currency: "TRY",
        } satisfies ProductSummaryResponse;
        return Promise.resolve(jsonResponse(body));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderOverview("/?brand=Apple&min_price=50000&sort=price_asc");

    expect(
      await screen.findByText("1 / 5 telefon gösteriliyor"),
    ).toBeInTheDocument();
    expect(requestedUrls).toContain(
      "/api/v1/products/summary?brand=Apple&min_price=5000000&sort=price_asc",
    );

    fireEvent.click(screen.getByRole("button", { name: "Kartlar" }));
    expect(screen.getByRole("button", { name: "Kartlar" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("karşılaştırma sepetinde 2–4 ürün sınırını uygular ve /karsilastir bağlantısını üretir", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/api/v1/overview") {
        return Promise.resolve(jsonResponse(SAMPLE_OVERVIEW));
      }
      if (url.startsWith("/api/v1/products/summary")) {
        const body = {
          items: SAMPLE_ITEMS,
          total_count: SAMPLE_ITEMS.length,
          filtered_count: SAMPLE_ITEMS.length,
          generated_at: "2026-12-03T08:00:00Z",
          currency: "TRY",
        } satisfies ProductSummaryResponse;
        return Promise.resolve(jsonResponse(body));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderOverview("/");

    const table = await screen.findByRole("table");
    const checkboxes = within(table).getAllByRole("checkbox");
    expect(checkboxes).toHaveLength(5);

    const [cb0, cb1, cb2, cb3, cb4] = checkboxes;
    if (!cb0 || !cb1 || !cb2 || !cb3 || !cb4) {
      throw new Error("Beklenen 5 seçim kutusu bulunamadı.");
    }

    fireEvent.click(cb0);
    expect(screen.getByText("En az 2 telefon seçin")).toBeInTheDocument();

    fireEvent.click(cb1);
    const compareLink = screen.getByRole("link", {
      name: "Karşılaştır (2/4)",
    });
    expect(compareLink).toHaveAttribute(
      "href",
      "/karsilastir?keys=apple_iphone_16_128,samsung_s25_256",
    );

    fireEvent.click(cb2);
    fireEvent.click(cb3);
    expect(cb4).toBeDisabled();
  });

  it("geçersiz fiyat aralığında uyarı gösterir ve hatalı API çağrısı yapmaz", async () => {
    const requestedUrls: string[] = [];
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      requestedUrls.push(url);
      if (url === "/api/v1/overview") {
        return Promise.resolve(jsonResponse(SAMPLE_OVERVIEW));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderOverview("/?min_price=90000&max_price=50000");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "En az fiyat, en çok fiyattan büyük olamaz",
    );
    expect(
      requestedUrls.some((url) => url.startsWith("/api/v1/products/summary")),
    ).toBe(false);
  });

  it("API hatasında Türkçe mesaj ve X-Request-ID gösterir", async () => {
    fetchMock.mockImplementation(() =>
      Promise.resolve(
        jsonResponse(
          {
            detail: {
              code: "api_not_ready",
              message: "Veritabanı hazır değil.",
            },
          },
          503,
          { "X-Request-ID": "req-b2-test" },
        ),
      ),
    );

    renderOverview("/");

    expect(
      await screen.findByText("Piyasa özeti yüklenemedi"),
    ).toBeInTheDocument();
    expect(
      screen.getAllByText("İstek kimliği: req-b2-test").length,
    ).toBeGreaterThanOrEqual(1);
  });
});
