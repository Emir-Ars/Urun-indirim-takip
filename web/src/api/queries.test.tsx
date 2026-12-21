import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "./client";
import { getSellerOverview, getSellerPricingAdvice } from "./endpoints";
import {
  useCompare,
  useDelivery,
  useOverview,
  usePrediction,
  useProduct,
  useSellerPricingAdvice,
} from "./queries";
import { createQueryClient, shouldRetryApiError } from "./queryClient";
import type {
  DeliveryResponse,
  OverviewResponse,
  ProductResponse,
  SellerPricingAdviceQuery,
} from "./types";
import { makeAdvice, makeOverview } from "../test/sellerFixtures";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("shouldRetryApiError", () => {
  it("4xx, iptal ve tahmin doğrulanamama hatalarında tekrar denemez", () => {
    expect(
      shouldRetryApiError(
        0,
        new ApiError("product_not_found", "yok", { status: 404 }),
      ),
    ).toBe(false);
    expect(
      shouldRetryApiError(
        0,
        new ApiError("invalid_request", "geçersiz", { status: 422 }),
      ),
    ).toBe(false);
    expect(shouldRetryApiError(0, new ApiError("aborted", "iptal"))).toBe(
      false,
    );
    expect(
      shouldRetryApiError(
        0,
        new ApiError("prediction_unavailable", "kapalı", { status: 503 }),
      ),
    ).toBe(false);
  });

  it("geçici ağ veya 503 veritabanı hatasında en fazla bir kez dener", () => {
    const transient = new ApiError("database_unavailable", "geçici", {
      status: 503,
    });
    expect(shouldRetryApiError(0, transient)).toBe(true);
    expect(shouldRetryApiError(1, transient)).toBe(false);
    expect(shouldRetryApiError(0, new ApiError("network_error", "ağ"))).toBe(
      true,
    );
  });
});

describe("TanStack Query hook'ları", () => {
  it("useOverview verisini QueryClientProvider içinde yükler", async () => {
    const overviewPayload = {
      counts: {
        total: 60,
        offer: 58,
        sold_out: 1,
        unverified: 1,
        no_history: 0,
        stale: 0,
      },
      brands: [],
      platform_leaders: [],
      top_drops: [],
      near_low: [],
      last_run: null,
      generated_at: "2026-12-03T07:00:00Z",
      currency: "TRY",
    } satisfies OverviewResponse;
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(overviewPayload));
    vi.stubGlobal("fetch", fetchMock);

    function OverviewProbe() {
      const { data, isPending } = useOverview();
      if (isPending) {
        return <p>Yükleniyor</p>;
      }
      return <p>Toplam: {data?.counts.total}</p>;
    }

    const client = createQueryClient({ retry: false, refetchInterval: false });
    render(
      <QueryClientProvider client={client}>
        <OverviewProbe />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Toplam: 60")).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/overview");
  });

  it("tahmin 503 dönse bile ürün detayı bağımsız yüklenir", async () => {
    const fetchMock = vi.fn((url: string) => {
      if (url.endsWith("/prediction")) {
        return Promise.resolve(
          jsonResponse(
            {
              detail: {
                code: "prediction_unavailable",
                message: "Tahmin kaydı şu anda doğrulanamıyor.",
              },
            },
            503,
          ),
        );
      }
      const productPayload = {
        product: {
          product_id: 1,
          product_key: "apple_iphone_15_128gb",
          brand: "Apple",
          model: "iPhone 15",
          storage_gb: 128,
          active: true,
        },
        state: "no_history",
        current: null,
        checks: [],
        best_offer: null,
        last_successful_offer: null,
        history: [],
        cimri_history: [],
        statistics: {
          source_run_id: null,
          scope_started_at: null,
          scope_ended_at: null,
          scope_runs: 0,
          planned_listing_ids: [],
          low_30d: {
            value: null,
            reasons: ["no_history"],
            period_started_at: null,
            period_ended_at: null,
            observations: 0,
          },
          high_in_scope: {
            value: null,
            reasons: ["no_history"],
            period_started_at: null,
            period_ended_at: null,
            observations: 0,
          },
          volatility_30d: {
            value: null,
            reasons: ["no_history"],
            period_started_at: null,
            period_ended_at: null,
            observations: 0,
            transitions: 0,
            days: 0,
          },
        },
        generated_at: "2026-12-03T07:00:00Z",
        currency: "TRY",
        price_age_seconds: null,
        is_stale: null,
      } satisfies ProductResponse;
      return Promise.resolve(jsonResponse(productPayload));
    });
    vi.stubGlobal("fetch", fetchMock);

    function DetailProbe() {
      const product = useProduct("apple_iphone_15_128gb");
      const prediction = usePrediction("apple_iphone_15_128gb");
      return (
        <div>
          <p>{product.data?.product.model ?? "bekliyor"}</p>
          <p>{prediction.error?.code ?? "hata_yok"}</p>
        </div>
      );
    }

    const client = createQueryClient({ refetchInterval: false });
    render(
      <QueryClientProvider client={client}>
        <DetailProbe />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("iPhone 15")).toBeInTheDocument();
      expect(screen.getByText("prediction_unavailable")).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("useCompare iki üründen az seçim varken istek atmaz", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    function CompareProbe() {
      const { fetchStatus } = useCompare({ keys: ["apple_iphone_15_128gb"] });
      return <p>{fetchStatus}</p>;
    }

    const client = createQueryClient({ retry: false, refetchInterval: false });
    render(
      <QueryClientProvider client={client}>
        <CompareProbe />
      </QueryClientProvider>,
    );

    expect(screen.getByText("idle")).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("404 hatasında varsayılan istemci tekrar deneme yapmaz", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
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
    vi.stubGlobal("fetch", fetchMock);

    function MissingProbe() {
      const { error } = useProduct("olmayan_telefon");
      return <p>{error?.message ?? "bekliyor"}</p>;
    }

    const client = createQueryClient({ refetchInterval: false });
    render(
      <QueryClientProvider client={client}>
        <MissingProbe />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Telefon bulunamadı.")).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("useDelivery veriyi okur ve yerel/teslim modunu döndürür", async () => {
    const deliveryPayload = {
      mode: "local",
      verified: false,
      database: null,
      captured_at: null,
      prepared_at: null,
      code_commit: null,
      bundle_sha256_short: null,
      generated_at: "2026-12-03T07:00:00Z",
    } satisfies DeliveryResponse;
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(deliveryPayload));
    vi.stubGlobal("fetch", fetchMock);

    function DeliveryProbe() {
      const { data } = useDelivery();
      return <p>{data ? `Mod: ${data.mode}` : "bekliyor"}</p>;
    }

    const client = createQueryClient({ retry: false, refetchInterval: false });
    render(
      <QueryClientProvider client={client}>
        <DeliveryProbe />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Mod: local")).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});

describe("Satıcı uçları", () => {
  it("getSellerOverview salt okunur satıcı özetini ister", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(makeOverview()));
    vi.stubGlobal("fetch", fetchMock);

    const data = await getSellerOverview();
    expect(data.totals.total_products).toBe(2);
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/seller/overview");
  });

  it("getSellerPricingAdvice tanımlı parametreleri, boolean dahil, sorguya ekler", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(makeAdvice()));
    vi.stubGlobal("fetch", fetchMock);

    await getSellerPricingAdvice("apple_iphone_16_128", {
      platform: " trendyol ",
      target_price_kurus: 5_299_999,
      cost_inc_vat_kurus: 4_500_000,
      shipping_inc_vat_kurus: 0,
      service_fee_inc_vat_kurus: null,
      commission_rate: 0.09,
      commission_includes_vat: false,
      is_same_day_ship: true,
      return_risk_rate: 0.02,
      min_net_margin: 0.05,
      is_refurbished: false,
    });

    const url = new URL(
      String(fetchMock.mock.calls[0]?.[0]),
      "http://localhost",
    );
    expect(url.pathname).toBe(
      "/api/v1/seller/products/apple_iphone_16_128/pricing-advice",
    );
    expect(Object.fromEntries(url.searchParams)).toEqual({
      platform: "trendyol",
      target_price_kurus: "5299999",
      cost_inc_vat_kurus: "4500000",
      shipping_inc_vat_kurus: "0",
      commission_rate: "0.09",
      commission_includes_vat: "false",
      is_same_day_ship: "true",
      return_risk_rate: "0.02",
      min_net_margin: "0.05",
      is_refurbished: "false",
    });
  });

  it("parametresiz öneride sorgu eklemez, geçersiz anahtarda istek atmaz", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(makeAdvice()));
    vi.stubGlobal("fetch", fetchMock);

    await getSellerPricingAdvice("apple_iphone_16_128");
    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "/api/v1/seller/products/apple_iphone_16_128/pricing-advice",
    );
    await expect(
      getSellerPricingAdvice("Gecersiz Anahtar"),
    ).rejects.toMatchObject({ code: "invalid_request" });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("useSellerPricingAdvice aynı telefonda önceki veriyi korur, başka telefonda korumaz", async () => {
    let resolveSecond: ((value: Response) => void) | undefined;
    const fetchMock = vi.fn((url: string) => {
      if (url.includes("cost_inc_vat_kurus")) {
        return new Promise<Response>((resolve) => {
          resolveSecond = resolve;
        });
      }
      return Promise.resolve(jsonResponse(makeAdvice()));
    });
    vi.stubGlobal("fetch", fetchMock);

    function AdviceProbe({
      productKey,
      query,
    }: {
      productKey: string;
      query: SellerPricingAdviceQuery;
    }) {
      const { data, isPlaceholderData } = useSellerPricingAdvice(
        productKey,
        query,
      );
      return (
        <p>
          {data
            ? `${data.product.product_key}:${String(isPlaceholderData)}`
            : "veri yok"}
        </p>
      );
    }

    const client = createQueryClient({ retry: false, refetchInterval: false });
    const view = render(
      <QueryClientProvider client={client}>
        <AdviceProbe productKey="apple_iphone_16_128" query={{}} />
      </QueryClientProvider>,
    );
    expect(
      await screen.findByText("apple_iphone_16_128:false"),
    ).toBeInTheDocument();

    view.rerender(
      <QueryClientProvider client={client}>
        <AdviceProbe
          productKey="apple_iphone_16_128"
          query={{ cost_inc_vat_kurus: 4_500_000 }}
        />
      </QueryClientProvider>,
    );
    expect(
      await screen.findByText("apple_iphone_16_128:true"),
    ).toBeInTheDocument();

    view.rerender(
      <QueryClientProvider client={client}>
        <AdviceProbe
          productKey="samsung_galaxy_s25_256"
          query={{ cost_inc_vat_kurus: 4_500_000 }}
        />
      </QueryClientProvider>,
    );
    expect(await screen.findByText("veri yok")).toBeInTheDocument();
    resolveSecond?.(jsonResponse(makeAdvice()));
  });
});
