import { afterEach, describe, expect, it, vi } from "vitest";

import {
  ApiError,
  apiFetch,
  apiSend,
  getLastRequestTrace,
  isApiError,
  resetLastRequestTrace,
} from "./client";
import {
  getCompare,
  getDelivery,
  getHealth,
  getLivez,
  getMetrics,
  getOverview,
  getPrediction,
  getProduct,
  getProducts,
  getProductsSummary,
  getRuns,
  getShadowPreview,
  getStatus,
} from "./endpoints";

function jsonResponse(
  body: unknown,
  init: { status?: number; headers?: Record<string, string> } = {},
): Response {
  return new Response(JSON.stringify(body), {
    status: init.status ?? 200,
    headers: {
      "Content-Type": "application/json",
      ...init.headers,
    },
  });
}

afterEach(() => {
  resetLastRequestTrace();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("apiSend", () => {
  it("gövdeyi JSON, koşul başlığını olduğu gibi gönderir; 201 ve 204'ü kabul eder", async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(jsonResponse({ id: 1 }, { status: 201 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      apiSend("POST", "/api/v1/x", { body: { a: 1 } }),
    ).resolves.toEqual({ id: 1 });
    await expect(
      apiSend("DELETE", "/api/v1/x/1", { headers: { "If-Match": '"2"' } }),
    ).resolves.toBeUndefined();

    expect(fetchMock.mock.calls[0]?.[1]).toMatchObject({
      method: "POST",
      redirect: "manual",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body: '{"a":1}',
    });
    expect(fetchMock.mock.calls[1]?.[1]?.headers).toEqual({
      Accept: "application/json",
      "If-Match": '"2"',
    });
  });

  it("bilinen hata kodunu kendi metniyle verir, sunucu metnini göstermez", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          jsonResponse(
            { detail: { code: "version_conflict", message: "gizli" } },
            { status: 412 },
          ),
        ),
    );
    await expect(apiSend("PATCH", "/api/v1/x/1")).rejects.toMatchObject({
      code: "version_conflict",
      status: 412,
      message: "Kayıt bu arada değişti.",
    });
  });

  it.each([
    ["product_already_tracked", "Bu telefon zaten takip ediliyor."],
    ["product_inactive", "Bu telefon katalogda kapatılmış."],
  ])("telefon ekleme hatasını ayırır: %s", async (code, message) => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          jsonResponse({ detail: { code, message: "gizli" } }, { status: 409 }),
        ),
    );
    await expect(
      apiSend("POST", "/api/v1/seller/onboarding-jobs"),
    ).rejects.toMatchObject({ code, status: 409, message });
  });
});

describe("apiFetch", () => {
  it("başarılı 200 JSON cevabını same-origin GET ayarlarıyla okur ve X-Request-ID izini kaydeder", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        jsonResponse(
          { status: "ok" },
          { headers: { "X-Request-ID": "trace-200" } },
        ),
      );
    vi.stubGlobal("fetch", fetchMock);

    const data = await apiFetch<{ status: string }>("/livez");

    expect(data).toEqual({ status: "ok" });
    expect(getLastRequestTrace()).toMatchObject({
      requestId: "trace-200",
      path: "/livez",
      status: 200,
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/livez");
    expect(init.method).toBe("GET");
    expect(init.redirect).toBe("manual");
    expect(init.headers).toEqual({ Accept: "application/json" });
  });

  it("aynı kaynak dışındaki veya göreli olmayan yolları ağa çıkmadan reddeder", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    for (const badPath of [
      "http://127.0.0.1:8000/livez",
      "//127.0.0.1:8000/livez",
      "api/v1/status",
    ]) {
      await expect(apiFetch(badPath)).rejects.toMatchObject({
        code: "invalid_request",
        status: null,
      });
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("bilinen API hatalarını Türkçe mesaj ve X-Request-ID ile ayrıştırır", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        jsonResponse(
          { detail: { code: "product_not_found", message: "ham mesaj" } },
          { status: 404, headers: { "X-Request-ID": "abc123def456" } },
        ),
      );
    vi.stubGlobal("fetch", fetchMock);

    let caught: unknown;
    try {
      await apiFetch("/api/v1/products/yok");
    } catch (error) {
      caught = error;
    }

    expect(isApiError(caught)).toBe(true);
    expect(caught).toBeInstanceOf(ApiError);
    expect(caught).toMatchObject({
      code: "product_not_found",
      message: "Telefon bulunamadı.",
      status: 404,
      requestId: "abc123def456",
    });
  });

  it("bilinmeyen veya bozuk hata cevabında ham sunucu metnini sızdırmaz", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response("INTERNAL STACK TRACE", {
        status: 502,
        headers: { "X-Request-ID": "req999" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch("/api/v1/overview")).rejects.toMatchObject({
      code: "http_error",
      message: "Yerel API isteği tamamlanamadı.",
      status: 502,
      requestId: "req999",
    });
  });

  it("3xx yönlendirmelerini redirect_rejected ile reddeder", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(null, {
        status: 302,
        headers: { Location: "https://example.com", "X-Request-ID": "r302" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch("/api/v1/status")).rejects.toMatchObject({
      code: "redirect_rejected",
      status: 302,
      requestId: "r302",
    });
  });

  it("bozuk JSON gövdesini veya 200 dışı başarı kodunu invalid_response sayar", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response("{bozuk", { status: 200 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch("/api/v1/status")).rejects.toMatchObject({
      code: "invalid_response",
      status: 200,
    });
    await expect(apiFetch("/api/v1/status")).rejects.toMatchObject({
      code: "invalid_response",
      status: 204,
    });
  });

  it("ağ hatasını network_error olarak bildirir", async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValue(new TypeError("Failed to fetch"));
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch("/livez")).rejects.toMatchObject({
      code: "network_error",
      status: null,
    });
  });

  it("zaman aşımı dolunca isteği iptal edip timeout hatası verir", async () => {
    vi.useFakeTimers();
    const fetchMock = vi.fn(
      (_url: string, init?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => {
            reject(new DOMException("Aborted", "AbortError"));
          });
        }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const promise = apiFetch("/api/v1/overview", { timeoutMs: 250 });
    const expectation = expect(promise).rejects.toMatchObject({
      code: "timeout",
      status: null,
    });
    await vi.advanceTimersByTimeAsync(250);
    await expectation;
  });

  it("harici AbortSignal iptalini aborted olarak ayırır", async () => {
    const fetchMock = vi.fn(
      (_url: string, init?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => {
            reject(new DOMException("Aborted", "AbortError"));
          });
        }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const controller = new AbortController();
    const promise = apiFetch("/api/v1/overview", { signal: controller.signal });
    controller.abort();

    await expect(promise).rejects.toMatchObject({
      code: "aborted",
      status: null,
    });
  });

  it("önceden iptal edilmiş AbortSignal ile ağ isteği başlatmaz", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    const controller = new AbortController();
    controller.abort();

    await expect(
      apiFetch("/livez", { signal: controller.signal }),
    ).rejects.toMatchObject({ code: "aborted" });
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("API uç fonksiyonları", () => {
  it("parametresiz uçları doğru yollara gönderir", async () => {
    const fetchMock = vi.fn<(input: string) => Promise<Response>>(() =>
      Promise.resolve(jsonResponse({})),
    );
    vi.stubGlobal("fetch", fetchMock);

    await getLivez();
    await getHealth();
    await getDelivery();
    await getMetrics();
    await getStatus();
    await getProducts();
    await getOverview();

    const urls = fetchMock.mock.calls.map(([url]) => url);
    expect(urls).toEqual([
      "/livez",
      "/health",
      "/api/v1/delivery",
      "/api/v1/metrics",
      "/api/v1/status",
      "/api/v1/products",
      "/api/v1/overview",
    ]);
  });

  it("getProductsSummary yalnız dolu filtreleri sorgu dizesine ekler", async () => {
    const fetchMock = vi
      .fn()
      .mockImplementation(() => Promise.resolve(jsonResponse({})));
    vi.stubGlobal("fetch", fetchMock);

    await getProductsSummary();
    await getProductsSummary({
      q: "  iPhone Pro ",
      brand: "Apple",
      storage_gb: 256,
      state: "offer",
      platform: "trendyol",
      min_price: 4000000,
      max_price: 8000000,
      sort: "price_asc",
      limit: 20,
      offset: 0,
    });

    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/products/summary");
    expect(fetchMock.mock.calls[1]?.[0]).toBe(
      "/api/v1/products/summary?q=iPhone+Pro&brand=Apple&storage_gb=256&state=offer&platform=trendyol&min_price=4000000&max_price=8000000&sort=price_asc&limit=20&offset=0",
    );
  });

  it("getCompare 2–4 benzersiz ürün anahtarını birleştirir, kural dışını reddeder", async () => {
    const fetchMock = vi
      .fn()
      .mockImplementation(() => Promise.resolve(jsonResponse({})));
    vi.stubGlobal("fetch", fetchMock);

    await getCompare({
      keys: ["apple_iphone_15_128gb", "samsung_galaxy_s24_256gb"],
      history_days: 30,
      cimri_days: 90,
    });
    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "/api/v1/compare?keys=apple_iphone_15_128gb%2Csamsung_galaxy_s24_256gb&history_days=30&cimri_days=90",
    );

    fetchMock.mockClear();
    await expect(
      getCompare({ keys: ["apple_iphone_15_128gb"] }),
    ).rejects.toMatchObject({ code: "invalid_request" });
    await expect(
      getCompare({
        keys: ["apple_iphone_15_128gb", "apple_iphone_15_128gb"],
      }),
    ).rejects.toMatchObject({ code: "invalid_request" });
    await expect(
      getCompare({
        keys: [
          "apple_iphone_15_128gb",
          "samsung_galaxy_s24_256gb",
          "xiaomi_redmi_note_13_256gb",
          "poco_x6_pro_256gb",
          "apple_iphone_16_128gb",
        ],
      }),
    ).rejects.toMatchObject({ code: "invalid_request" });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("getProduct, getPrediction ve getRuns parametre sınırlarını denetler", async () => {
    const fetchMock = vi.fn<(input: string) => Promise<Response>>(() =>
      Promise.resolve(jsonResponse({})),
    );
    vi.stubGlobal("fetch", fetchMock);

    await getProduct("apple_iphone_15_128gb", {
      history_days: 90,
      cimri_days: 180,
    });
    await getPrediction("apple_iphone_15_128gb");
    await getRuns(25);

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "/api/v1/products/apple_iphone_15_128gb?history_days=90&cimri_days=180",
      "/api/v1/products/apple_iphone_15_128gb/prediction",
      "/api/v1/runs?limit=25",
    ]);

    fetchMock.mockClear();
    await expect(getProduct("../etc/passwd")).rejects.toMatchObject({
      code: "invalid_request",
    });
    await expect(
      getProduct("apple_iphone_15_128gb", { history_days: 0 }),
    ).rejects.toMatchObject({ code: "invalid_request" });
    await expect(getPrediction("BÜYÜK_HARF")).rejects.toMatchObject({
      code: "invalid_request",
    });
    await expect(getRuns(101)).rejects.toMatchObject({
      code: "invalid_request",
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("getShadowPreview doğru yolu kullanır ve productKey sınırlarını denetler", async () => {
    const fetchMock = vi.fn<(input: string) => Promise<Response>>(() =>
      Promise.resolve(jsonResponse({})),
    );
    vi.stubGlobal("fetch", fetchMock);

    await getShadowPreview("apple_iphone_15_128gb");
    await getShadowPreview("a".repeat(128));

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "/api/v1/products/apple_iphone_15_128gb/shadow-preview",
      `/api/v1/products/${"a".repeat(128)}/shadow-preview`,
    ]);

    fetchMock.mockClear();
    for (const invalid of [
      "",
      "a".repeat(129),
      "BÜYÜK_HARF",
      "1_rakamla_baslar",
      "../etc/passwd",
      "apple iphone",
      "apple%2Fiphone",
    ]) {
      await expect(getShadowPreview(invalid)).rejects.toMatchObject({
        code: "invalid_request",
      });
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
