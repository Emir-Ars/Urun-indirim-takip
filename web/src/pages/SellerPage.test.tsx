import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { SellerPricingAdviceResponse } from "../api/types";
import {
  makeAdvice,
  makeOverview,
  SECOND_PRODUCT,
  SELLER_PRODUCT,
} from "../test/sellerFixtures";
import { ThemeProvider } from "../theme/ThemeProvider";
import { SellerPage } from "./SellerPage";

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

function LocationProbe() {
  const location = useLocation();
  return <p data-testid="location">{location.pathname}</p>;
}

function renderSeller(initialEntry: string) {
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
          <Routes>
            <Route path="satici" element={<SellerPage />} />
            <Route path="satici/:productKey" element={<SellerPage />} />
          </Routes>
          <LocationProbe />
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

const fetchMock = vi.fn<(input: string | URL | Request) => Promise<Response>>();

function adviceCalls(): URL[] {
  return fetchMock.mock.calls
    .map(([input]) => new URL(requestUrl(input), "http://localhost"))
    .filter((url) => url.pathname.endsWith("/pricing-advice"));
}

function adviceFor(url: URL): SellerPricingAdviceResponse | null {
  const params = url.searchParams;
  if (url.pathname.includes(SECOND_PRODUCT.product_key)) {
    return makeAdvice({
      product: SECOND_PRODUCT,
      riskState: "insufficient_data",
      noBands: true,
    });
  }
  if (url.pathname.includes(SELLER_PRODUCT.product_key)) {
    return makeAdvice({
      withCost: params.has("cost_inc_vat_kurus"),
      withTarget: params.has("target_price_kurus"),
      riskState: params.has("is_refurbished") ? "unavailable" : "preview",
    });
  }
  return null;
}

function installDefaultFetch() {
  fetchMock.mockImplementation((input) => {
    const url = new URL(requestUrl(input), "http://localhost");
    if (url.pathname === "/api/v1/seller/overview") {
      return Promise.resolve(jsonResponse(makeOverview()));
    }
    if (url.pathname.endsWith("/pricing-advice")) {
      if (url.searchParams.get("commission_rate") === "0.5") {
        return Promise.resolve(
          jsonResponse(
            {
              detail: {
                code: "invalid_request",
                message: "İstek parametreleri geçersiz.",
              },
            },
            422,
          ),
        );
      }
      const body = adviceFor(url);
      return Promise.resolve(
        body
          ? jsonResponse(body)
          : jsonResponse(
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
    return Promise.resolve(jsonResponse({}, 404));
  });
}

describe("SellerPage (/satici)", () => {
  beforeEach(() => {
    window.localStorage.clear();
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
    installDefaultFetch();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("KPI toplamlarını, ürün listesini gösterir ve ilk öneri hazır ürünü seçer", async () => {
    renderSeller("/satici");

    expect(
      screen.getByRole("heading", { level: 1, name: "Satıcı Karar Paneli" }),
    ).toBeInTheDocument();
    expect(await screen.findByLabelText("Toplam Ürün: 2")).toBeInTheDocument();
    expect(screen.getByLabelText("Öneri Hazır: 1")).toBeInTheDocument();
    expect(screen.getByLabelText("Yüksek Düşüş Riski: 1")).toBeInTheDocument();
    expect(screen.getByLabelText("Yüksek Kıtlık: 1")).toBeInTheDocument();
    expect(screen.getByLabelText("Bayat Veri: 1")).toBeInTheDocument();

    const table = screen.getByRole("table");
    expect(
      within(table).getByRole("link", { name: "Apple iPhone 16 128 GB" }),
    ).toBeInTheDocument();
    expect(
      within(table).getByRole("link", { name: "Samsung Galaxy S25 256 GB" }),
    ).toBeInTheDocument();
    expect(within(table).getByText("6/10 · gölge")).toBeInTheDocument();
    expect(within(table).getByText("Veri yetersiz")).toBeInTheDocument();

    // Öneri hazır olan ilk ürün (iPhone) varsayılan seçilir ve vurgulanır.
    expect(
      await screen.findByRole("heading", {
        level: 2,
        name: "Apple iPhone 16 128 GB",
      }),
    ).toBeInTheDocument();
    const selectedRow = within(table)
      .getByRole("link", { name: "Apple iPhone 16 128 GB" })
      .closest("tr");
    expect(selectedRow).toHaveAttribute("aria-current", "true");
    expect(adviceCalls()[0]?.pathname).toBe(
      "/api/v1/seller/products/apple_iphone_16_128/pricing-advice",
    );

    // Hızlı filtre: yüksek kıtlıkta yalnız Samsung kalır.
    const quickFilter = screen.getByRole("group", { name: "Hızlı filtre" });
    fireEvent.click(
      within(quickFilter).getByRole("button", { name: "Yüksek Kıtlık" }),
    );
    expect(
      within(table).queryByRole("link", { name: "Apple iPhone 16 128 GB" }),
    ).not.toBeInTheDocument();
    fireEvent.click(within(quickFilter).getByRole("button", { name: "Tümü" }));

    fireEvent.click(
      within(table).getByRole("link", { name: "Samsung Galaxy S25 256 GB" }),
    );
    expect(screen.getByTestId("location")).toHaveTextContent(
      "/satici/samsung_galaxy_s25_256",
    );
    expect(
      await screen.findByText(/fiyat bandı üretilemedi/),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Bu telefon için gölge risk verisi yetersiz"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Bu telefonun fiyat geçmişi henüz 30 güne ulaşmadı."),
    ).toBeInTheDocument();
  });

  it("doğrudan açılışta üç bandı, kırılımı, risk, güven ve uyarıları gösterir", async () => {
    renderSeller("/satici/apple_iphone_16_128");

    const balanced = await screen.findByRole("article", {
      name: "Dengeli stratejisi",
    });
    expect(within(balanced).getByText("Önerilen")).toBeInTheDocument();
    expect(within(balanced).getByText("50.499,99 TL")).toBeInTheDocument();
    expect(within(balanced).getByText("3. / 4 rakip")).toBeInTheDocument();
    expect(within(balanced).getByText("Katkı kırılımı")).toBeInTheDocument();
    expect(within(balanced).getByText("Kıtlık primi")).toBeInTheDocument();
    expect(within(balanced).getByText("+250,00 TL")).toBeInTheDocument();
    expect(
      within(balanced).getByText("Kâr ve marj için alış maliyetini girin."),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("article", { name: "Hızlı Satış stratejisi" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("article", { name: "Marj Koruma stratejisi" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/alış maliyeti girilmediği için ekonomik başabaş/),
    ).toBeInTheDocument();

    expect(screen.getByText("Gölge Mod · Ön İzleme")).toBeInTheDocument();
    expect(screen.getByText("3/10")).toBeInTheDocument();
    expect(
      screen.getByRole("img", {
        name: "10 benzer durumun 3 tanesinde düşüş",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("%34,0")).toBeInTheDocument();
    expect(screen.getByText("+21,0 puan")).toBeInTheDocument();
    expect(screen.getByText("21.12.2026 – 27.12.2026")).toBeInTheDocument();

    expect(screen.getByText("Güven Skoru")).toBeInTheDocument();
    expect(screen.getByText("Orta güven")).toBeInTheDocument();
    expect(screen.getByText("Platform çeşitliliği")).toBeInTheDocument();

    expect(screen.getByText("10 gün kuralı referansı")).toBeInTheDocument();
    expect(
      screen.getByText("40.000 TL kredi/taksit eşiği"),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Telefon detayına git" }),
    ).toHaveAttribute("href", "/telefon/apple_iphone_16_128");
  });

  it("simülatör değişiklikleri yeni sorgu üretir; maliyet ve hedefle başabaş görünür", async () => {
    renderSeller("/satici/apple_iphone_16_128");
    await screen.findByRole("article", { name: "Dengeli stratejisi" });

    fireEvent.click(
      within(screen.getByRole("group", { name: "Platform seçimi" })).getByRole(
        "button",
        { name: "Trendyol" },
      ),
    );
    fireEvent.change(screen.getByLabelText("Alış maliyeti (KDV dahil)"), {
      target: { value: "45.000" },
    });
    fireEvent.change(screen.getByLabelText("Hedef satış fiyatı"), {
      target: { value: "52.999,99" },
    });

    await waitFor(() => {
      const last = adviceCalls().at(-1);
      expect(last?.searchParams.get("platform")).toBe("trendyol");
      expect(last?.searchParams.get("cost_inc_vat_kurus")).toBe("4500000");
      expect(last?.searchParams.get("target_price_kurus")).toBe("5299999");
    });

    expect(await screen.findByText("Ekonomik Başabaş")).toBeInTheDocument();
    const breakevenBox = screen
      .getByText("Çift Başabaş")
      .closest("h3")?.parentElement;
    expect(breakevenBox).toBeTruthy();
    const breakeven = within(breakevenBox as HTMLElement);
    expect(breakeven.getByText("47.000,00 TL")).toBeInTheDocument();
    expect(
      breakeven.getByText("Nakit Taban (%1 stopajlı)"),
    ).toBeInTheDocument();
    expect(breakeven.getByText("46.500,00 TL")).toBeInTheDocument();
    expect(screen.getByText("Hedef Fiyat Ekonomisi")).toBeInTheDocument();
    expect(screen.getByText("%1 stopaj")).toBeInTheDocument();
    expect(
      screen.getByText("Fiyat savaşı: rakip tabanın altında"),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: "Gelişmiş Tarife Ayarları" }),
    );
    fireEvent.click(screen.getByLabelText(/Yenilenmiş ürün/));
    await waitFor(() => {
      expect(adviceCalls().at(-1)?.searchParams.get("is_refurbished")).toBe(
        "true",
      );
    });
    expect(
      await screen.findByText("Gölge risk sinyali şu anda gösterilemiyor"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Gölge tahmin kaydı şu anda okunamadı/),
    ).toBeInTheDocument();
    // Gölge kaydı yokken de ön izleme etiketi görünür kalır.
    expect(screen.getByText("Gölge Mod · Ön İzleme")).toBeInTheDocument();
  });

  it("geçersiz girişte ve 422 invalid_request cevabında Türkçe hata gösterir", async () => {
    renderSeller("/satici/apple_iphone_16_128");
    await screen.findByRole("article", { name: "Dengeli stratejisi" });

    fireEvent.change(screen.getByLabelText("Alış maliyeti (KDV dahil)"), {
      target: { value: "-5" },
    });
    expect(screen.getByText("Tutar negatif olamaz.")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Hatalı alanlar düzeltilene kadar son geçerli hesap gösterilir.",
      ),
    ).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Alış maliyeti (KDV dahil)"), {
      target: { value: "" },
    });

    fireEvent.click(
      screen.getByRole("button", { name: "Gelişmiş Tarife Ayarları" }),
    );
    fireEvent.change(screen.getByLabelText("Komisyon oranı"), {
      target: { value: "50" },
    });

    expect(
      await screen.findByText("Girilen değerler kabul edilmedi."),
    ).toBeInTheDocument();
    expect(screen.getByText(/%95'ini aşmamalı/)).toBeInTheDocument();
    // Önceki geçerli sonuç ekranda kalır.
    expect(
      screen.getByRole("article", { name: "Dengeli stratejisi" }),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: "Varsayılana Sıfırla" }),
    );
    await waitFor(() => {
      expect(
        screen.queryByText("Girilen değerler kabul edilmedi."),
      ).not.toBeInTheDocument();
    });
  });

  it("bilinmeyen telefon anahtarında 404 kartını gösterir", async () => {
    renderSeller("/satici/olmayan_telefon");
    expect(
      await screen.findByRole("heading", { name: "Telefon bulunamadı" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Satıcı Paneline Dön" }),
    ).toHaveAttribute("href", "/satici");
  });
});
