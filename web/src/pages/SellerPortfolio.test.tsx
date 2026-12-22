import { QueryClientProvider } from "@tanstack/react-query";
import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { createQueryClient } from "../api";
import type {
  JobResponse,
  SellerAlertResponse,
  SellerListingResponse,
} from "../api/types";
import {
  makeAdvice,
  makeJob,
  makeListing,
  makeOverview,
  SELLER_PRODUCT,
} from "../test/sellerFixtures";
import { ThemeProvider } from "../theme/ThemeProvider";
import { SellerPage } from "./SellerPage";

interface Sent {
  method: string;
  path: string;
  headers: Headers;
  body: Record<string, unknown> | null;
}

/** Yazma uçlarını sürüm denetimiyle birlikte taklit eden sunucu. */
class FakeServer {
  listings: SellerListingResponse[] = [];
  alerts: SellerAlertResponse[] = [];
  jobs: JobResponse[] = [];
  sent: Sent[] = [];
  storeDisabled = false;
  failNextJob: "network" | null = null;

  handle = (input: string | URL | Request, init?: RequestInit) => {
    const raw = input instanceof Request ? input.url : input.toString();
    const url = new URL(raw, "http://localhost");
    const method = init?.method ?? "GET";
    if (method !== "GET") {
      this.sent.push({
        method,
        path: url.pathname,
        headers: new Headers(init?.headers),
        body:
          typeof init?.body === "string"
            ? (JSON.parse(init.body) as Record<string, unknown>)
            : null,
      });
    }
    return this.respond(method, url);
  };

  private json(body: unknown, status = 200): Promise<Response> {
    return Promise.resolve(
      new Response(status === 204 ? null : JSON.stringify(body), { status }),
    );
  }

  private error(status: number, code: string): Promise<Response> {
    return this.json({ detail: { code, message: "sunucu metni" } }, status);
  }

  private respond(method: string, url: URL): Promise<Response> {
    const path = url.pathname;
    const last = this.sent.at(-1);
    if (path === "/api/v1/seller/overview") {
      return this.json(makeOverview());
    }
    if (path.endsWith("/pricing-advice")) {
      const params = url.searchParams;
      const advice = makeAdvice({
        withCost: params.has("cost_inc_vat_kurus"),
        withTarget: params.has("target_price_kurus"),
      });
      const shipping = params.get("shipping_inc_vat_kurus");
      const fee = params.get("service_fee_inc_vat_kurus");
      if (shipping) {
        advice.applied_tariff.shipping_inc_vat_kurus = Number(shipping);
      }
      if (fee) advice.applied_tariff.service_fee_inc_vat_kurus = Number(fee);
      return this.json(advice);
    }
    if (this.storeDisabled) {
      return this.error(503, "seller_store_disabled");
    }
    if (path === "/api/v1/seller/listings") {
      if (method === "GET") return this.json({ items: this.listings });
      const created = makeListing({
        ...(last?.body as Partial<SellerListingResponse>),
        id: 11,
      });
      this.listings = [created];
      return this.json(created, 201);
    }
    if (path.startsWith("/api/v1/seller/listings/")) {
      const listing = this.listings.find((item) =>
        path.endsWith(`/${item.id}`),
      );
      if (!listing) return this.error(404, "listing_not_found");
      if (last?.headers.get("If-Match") !== `"${listing.version}"`) {
        return this.error(412, "version_conflict");
      }
      if (method === "DELETE") {
        this.listings = this.listings.filter((item) => item !== listing);
        return this.json(null, 204);
      }
      const updated = {
        ...listing,
        ...last.body,
        version: listing.version + 1,
      };
      this.listings = this.listings.map((item) =>
        item === listing ? updated : item,
      );
      return this.json(updated);
    }
    if (path === "/api/v1/seller/alerts") {
      return this.json({ items: this.alerts });
    }
    if (path.startsWith("/api/v1/seller/alerts/")) {
      const [alert] = this.alerts;
      this.alerts = [];
      return this.json({ ...alert, status: "dismissed" });
    }
    if (path === "/api/v1/jobs") {
      return this.json({ items: this.jobs });
    }
    if (path === "/api/v1/seller/onboarding-jobs") {
      if (this.failNextJob === "network") {
        this.failNextJob = null;
        return Promise.reject(new TypeError("Failed to fetch"));
      }
      const job = makeJob({
        target: last?.body as unknown as JobResponse["target"],
        created_at: new Date().toISOString(),
      });
      this.jobs = [job];
      return this.json({ job, created: true }, 202);
    }
    if (path.endsWith("/cancel")) {
      this.jobs = this.jobs.map((job) => ({
        ...job,
        status: "cancelled",
        stage: "cancelled",
        completed_at: new Date().toISOString(),
      }));
      return this.json(this.jobs[0]);
    }
    return this.error(404, "not_found");
  }
}

let server: FakeServer;

function renderSeller(path = `/satici/${SELLER_PRODUCT.product_key}`) {
  const queryClient = createQueryClient();
  const view = render(
    <ThemeProvider initialTheme="light">
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="satici" element={<SellerPage />} />
            <Route path="satici/:productKey" element={<SellerPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
  return { ...view, queryClient };
}

const field = (name: string | RegExp) =>
  screen.getByRole<HTMLInputElement>("textbox", { name });

async function enabledButton(name: string) {
  const button = await screen.findByRole("button", { name });
  await waitFor(() => expect(button).toBeEnabled());
  return button;
}

describe("Satıcı portföyü ve telefon ekleme", () => {
  beforeEach(() => {
    window.localStorage.clear();
    Element.prototype.scrollIntoView = vi.fn();
    server = new FakeServer();
    vi.stubGlobal("fetch", vi.fn(server.handle));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("boş hedefte seçilen stratejinin önerisini kaydeder ve tabloya ekler", async () => {
    renderSeller();
    expect(
      await screen.findByText(/Portföyünüzde henüz telefon yok/),
    ).toBeInTheDocument();
    const costField = await screen.findByRole("textbox", {
      name: /Alış maliyeti/,
    });
    fireEvent.change(costField, { target: { value: "45.000" } });
    // Yeni maliyetin hesabı gelmeden eski sonuç kaydedilemez.
    expect(
      screen.getByRole("button", { name: "Portföye Kaydet" }),
    ).toBeDisabled();
    fireEvent.change(
      screen.getByRole("combobox", { name: "Portföy stratejisi" }),
      { target: { value: "fast" } },
    );
    const suggested = makeAdvice().bands?.fast.recommended_price_kurus;
    fireEvent.click(await enabledButton("Portföye Kaydet"));

    const table = await screen.findByRole("table", {
      name: "Portföyümdeki telefonlar",
    });
    expect(within(table).getByText("45.000,00 TL")).toBeInTheDocument();
    expect(server.sent).toHaveLength(1);
    expect(server.sent[0]).toMatchObject({
      method: "POST",
      body: {
        product_key: SELLER_PRODUCT.product_key,
        target_price_kurus: suggested,
        cost_inc_vat_kurus: 4_500_000,
        shipping_inc_vat_kurus: 9834,
        strategy_mode: "fast",
      },
    });
    // Kayıttan sonra form kendi kaydını yabancı değişiklik sanmaz.
    expect(
      await screen.findByRole("button", { name: "Değişiklikleri Kaydet" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("kayıtlı telefonu değerleriyle açar, yalnız değişince günceller", async () => {
    server.listings = [
      makeListing({ version: 4, cost_inc_vat_kurus: 4_400_000 }),
    ];
    renderSeller();
    await waitFor(() => expect(field(/Alış maliyeti/).value).toBe("44.000,00"));
    expect(await screen.findByText("Portföyde kayıtlı")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Değişiklikleri Kaydet" }),
    ).toBeDisabled();

    fireEvent.change(field(/Hedef satış fiyatı/), {
      target: { value: "52.000" },
    });
    fireEvent.click(await enabledButton("Değişiklikleri Kaydet"));
    expect(await screen.findByText("Portföyde kayıtlı")).toBeInTheDocument();
    const [sent] = server.sent;
    expect(sent).toMatchObject({
      method: "PATCH",
      body: { target_price_kurus: 5_200_000 },
    });
    expect(sent?.headers.get("If-Match")).toBe('"4"');
    expect(sent?.body).not.toHaveProperty("product_key");

    fireEvent.change(field(/Alış maliyeti/), { target: { value: "1" } });
    fireEvent.click(
      screen.getByRole("button", { name: "Kayıtlı Değerlere Dön" }),
    );
    expect(field(/Hedef satış fiyatı/).value).toBe("52.000,00");
    expect(field(/Alış maliyeti/).value).toBe("44.000,00");
  });

  it("başka sekmede değişen kaydın üzerine yazmaz, güncelini yükler", async () => {
    server.listings = [makeListing()];
    renderSeller();
    await screen.findByText("Portföyde kayıtlı");
    server.listings = [
      makeListing({ version: 2, target_price_kurus: 4_900_000 }),
    ];
    fireEvent.change(field(/Hedef satış fiyatı/), {
      target: { value: "52.000" },
    });
    fireEvent.click(await enabledButton("Değişiklikleri Kaydet"));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "üzerine yazılmadı",
    );
    expect(server.listings[0]?.target_price_kurus).toBe(4_900_000);
    expect(field(/Hedef satış fiyatı/).value).toBe("52.000");
    fireEvent.click(screen.getByRole("button", { name: "Güncel Kaydı Yükle" }));
    await waitFor(() =>
      expect(field(/Hedef satış fiyatı/).value).toBe("49.000,00"),
    );
    expect(await screen.findByText("Portföyde kayıtlı")).toBeInTheDocument();
  });

  it("arka plan yenilemesi yazılan değerleri silmez, değişikliği haber verir", async () => {
    const { queryClient } = renderSeller();
    await screen.findByText(/henüz telefon yok/);
    fireEvent.change(
      await screen.findByRole("textbox", { name: /Alış maliyeti/ }),
      { target: { value: "45.000" } },
    );
    server.listings = [makeListing()];
    await queryClient.invalidateQueries();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "başka bir yerde değişti",
    );
    expect(field(/Alış maliyeti/).value).toBe("45.000");
    expect(
      screen.getByRole("button", { name: "Portföye Kaydet" }),
    ).toBeDisabled();
  });

  it("silmeyi onayla yapar ve formu yeni kayıt hâline getirir", async () => {
    server.listings = [makeListing({ version: 3 })];
    renderSeller();
    await screen.findByText("Portföyde kayıtlı");
    const remove = () =>
      screen.getByRole("button", {
        name: "Apple iPhone 16 128 GB kaydını sil",
      });
    fireEvent.click(remove());
    fireEvent.click(screen.getByRole("button", { name: "Vazgeç" }));
    expect(server.sent).toHaveLength(0);

    fireEvent.click(remove());
    fireEvent.click(screen.getByRole("button", { name: "Evet, Çıkar" }));
    expect(await screen.findByText(/henüz telefon yok/)).toBeInTheDocument();
    expect(server.sent[0]?.headers.get("If-Match")).toBe('"3"');
    expect(
      await screen.findByRole("button", { name: "Portföye Kaydet" }),
    ).toBeInTheDocument();
    expect(field(/Hedef satış fiyatı/).value).toBe("");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("açık uyarıyı gösterir ve kapatır", async () => {
    server.listings = [makeListing()];
    server.alerts = [
      {
        id: 5,
        listing_id: 1,
        product_key: SELLER_PRODUCT.product_key,
        alert_type: "competitor_below_target",
        severity: "warning",
        payload: {
          competitor_kurus: 5_320_000,
          target_kurus: 5_553_200,
          page: "ty-1",
        },
        status: "open",
        created_at: "2026-12-22T09:00:00Z",
        resolved_at: null,
      },
    ];
    renderSeller();
    const list = await screen.findByRole("list", { name: "Açık uyarılar" });
    expect(list).toHaveTextContent("Apple iPhone 16 128 GB");
    expect(list).toHaveTextContent(
      "En ucuz rakip 53.200,00 TL, hedefinizin %4,2 altında.",
    );
    fireEvent.click(
      within(list).getByRole("button", {
        name: "Apple iPhone 16 128 GB: Rakip hedefinizin altında uyarısını kapat",
      }),
    );
    await waitFor(() =>
      expect(
        screen.queryByRole("list", { name: "Açık uyarılar" }),
      ).not.toBeInTheDocument(),
    );
    expect(server.sent[0]).toMatchObject({
      method: "PATCH",
      path: "/api/v1/seller/alerts/5",
      body: { status: "dismissed" },
    });
  });

  it("telefon ekler; yinelenen gönderimde aynı anahtarı kullanır, iptal eder", async () => {
    renderSeller();
    const opener = await screen.findByRole("button", { name: "Telefon Ekle" });
    opener.focus();
    fireEvent.click(opener);
    const dialog = screen.getByRole("dialog", { name: "Telefon Ekle" });
    const submit = within(dialog).getByRole("button", {
      name: "Aramayı Başlat",
    });
    expect(screen.getByRole("combobox", { name: "Marka" })).toHaveFocus();
    fireEvent.click(submit);
    expect(within(dialog).getByText("Markayı yazın.")).toBeInTheDocument();
    expect(server.sent).toHaveLength(0);

    fireEvent.change(within(dialog).getByRole("combobox", { name: "Marka" }), {
      target: { value: "Oppo" },
    });
    fireEvent.change(field("Model"), { target: { value: "Reno 12" } });
    fireEvent.change(screen.getByRole("combobox", { name: "Depolama" }), {
      target: { value: "256" },
    });
    server.failNextJob = "network";
    fireEvent.click(submit);
    expect(await within(dialog).findByRole("alert")).toBeInTheDocument();
    fireEvent.click(submit);
    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
    const keys = server.sent.map((item) => item.headers.get("Idempotency-Key"));
    expect(keys).toHaveLength(2);
    expect(keys[0]).toMatch(/^[A-Za-z0-9_-]{8,128}$/);
    expect(keys[1]).toBe(keys[0]);
    expect(server.sent[1]?.body).toEqual({
      brand: "Oppo",
      model: "Reno 12",
      storage_gb: 256,
      network: null,
      exclude_terms: [],
    });
    expect(opener).toHaveFocus();

    const jobs = await screen.findByRole("list", {
      name: "Telefon ekleme işleri",
    });
    expect(within(jobs).getByRole("progressbar")).toHaveAttribute(
      "aria-valuenow",
      "0",
    );
    fireEvent.click(within(jobs).getByRole("button", { name: /iptal et/ }));
    expect(await within(jobs).findByText("İptal edildi")).toBeInTheDocument();

    fireEvent.click(within(jobs).getByRole("button", { name: /yeniden dene/ }));
    expect(field("Model").value).toBe("Reno 12");
    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("iş bitince genel bakışı yeniler ve telefonu açar", async () => {
    server.jobs = [makeJob({ status: "running", stage: "collecting" })];
    const { queryClient } = renderSeller("/satici");
    await screen.findByText("Fiyatlar okunuyor");
    const overviewReads = () =>
      vi
        .mocked(fetch)
        .mock.calls.filter(([input]) => input === "/api/v1/seller/overview")
        .length;
    const before = overviewReads();
    server.jobs = [
      makeJob({
        status: "succeeded",
        stage: "succeeded",
        completed_at: new Date().toISOString(),
        result: {
          product_key: "oppo_reno_12_256",
          offers: 5,
          sold_out: 1,
          errors: 0,
        },
      } as Partial<JobResponse>),
    ];
    await queryClient.invalidateQueries({ queryKey: ["api", "jobs"] });
    expect(
      await screen.findByRole("link", { name: "Telefonu Aç" }),
    ).toHaveAttribute("href", "/satici/oppo_reno_12_256");
    await waitFor(() => expect(overviewReads()).toBe(before + 1));
  });

  it("satıcı kayıtları kapalıyken paneli yazma düğmeleri olmadan gösterir", async () => {
    server.storeDisabled = true;
    renderSeller();
    expect(await screen.findByText(/bu kurulumda kapalı/)).toBeInTheDocument();
    expect(field(/Alış maliyeti/)).toBeInTheDocument();
    for (const name of ["Telefon Ekle", "Portföye Kaydet"]) {
      expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
    }
    const paths = vi.mocked(fetch).mock.calls.map(([input]) => input);
    expect(paths).not.toContain("/api/v1/jobs");
    expect(paths).not.toContain("/api/v1/seller/alerts");
  });
});
