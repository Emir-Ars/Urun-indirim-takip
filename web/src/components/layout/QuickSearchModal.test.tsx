import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { Product } from "../../api/types";
import { ThemeProvider } from "../../theme/ThemeProvider";
import { AppShell } from "./AppShell";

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

const SAMPLE_PRODUCTS: Product[] = [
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
    product_key: "samsung_galaxy_s25_256",
    brand: "Samsung",
    model: "Galaxy S25",
    storage_gb: 256,
    active: true,
  },
];

describe("Ctrl+K Global Hızlı Arama", () => {
  const fetchMock =
    vi.fn<(input: string | URL | Request) => Promise<Response>>();

  beforeEach(() => {
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("Ctrl+K ile açılır, Türkçe arar ve Enter ile telefon detayına gider", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/api/v1/products") {
        return Promise.resolve(jsonResponse(SAMPLE_PRODUCTS));
      }
      if (url === "/health") {
        return Promise.resolve(jsonResponse({ ready: true }));
      }
      if (url === "/livez") {
        return Promise.resolve(jsonResponse({ alive: true }));
      }
      if (url === "/api/v1/delivery") {
        return Promise.resolve(
          jsonResponse({
            mode: "local",
            verified: false,
            database: null,
            captured_at: null,
            prepared_at: null,
            code_commit: null,
            bundle_sha256_short: null,
            generated_at: "2026-12-03T08:00:00Z",
          }),
        );
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    const queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
          refetchInterval: false,
          refetchOnWindowFocus: false,
        },
      },
    });

    render(
      <ThemeProvider initialTheme="light">
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={["/"]}>
            <Routes>
              <Route element={<AppShell />}>
                <Route index element={<div>Ana Sayfa İçeriği</div>} />
                <Route
                  path="telefon/:productKey"
                  element={<div>Detay Sayfası Açıldı</div>}
                />
              </Route>
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>
      </ThemeProvider>,
    );

    fireEvent.keyDown(window, { key: "k", ctrlKey: true });

    const input = await screen.findByRole("searchbox", { name: "Hızlı arama" });
    expect(
      await screen.findByText("Samsung Galaxy S25 256 GB"),
    ).toBeInTheDocument();

    fireEvent.change(input, { target: { value: "s25" } });
    expect(
      screen.queryByText("Apple iPhone 16 128 GB"),
    ).not.toBeInTheDocument();

    fireEvent.keyDown(input, { key: "Enter" });
    expect(await screen.findByText("Detay Sayfası Açıldı")).toBeInTheDocument();
  });
});
