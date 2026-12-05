import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { DeliveryResponse } from "../../api/types";
import { DeliveryBadge } from "./DeliveryBadge";

const VERIFIED: DeliveryResponse = {
  mode: "delivery",
  verified: true,
  database: "fiyat_takip",
  captured_at: "2026-12-01T09:30:00Z",
  prepared_at: "2026-12-01T10:00:00Z",
  code_commit: "6239b36abcdef",
  bundle_sha256_short: "0123456789ab",
  generated_at: "2026-12-04T09:00:00Z",
};

function renderBadge(body: DeliveryResponse) {
  vi.stubGlobal(
    "fetch",
    vi.fn(() =>
      Promise.resolve(
        new Response(JSON.stringify(body), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    ),
  );
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <QueryClientProvider client={client}>
      <DeliveryBadge />
    </QueryClientProvider>,
  );
}

describe("DeliveryBadge", () => {
  beforeEach(() => {
    vi.unstubAllGlobals();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("teslim kopyası _test veritabanındaysa Test verisi uyarısı gösterir", async () => {
    renderBadge({ ...VERIFIED, database: "fiyat_takip_test" });
    const warning = await screen.findByText("Test verisi");
    expect(warning.parentElement).toHaveAttribute(
      "title",
      "Test verisi — gerçek fiyatlar değildir.",
    );
    expect(screen.getByText(/^Teslim ·/)).toBeInTheDocument();
  });

  it("gerçek veri kopyasında uyarı göstermez", async () => {
    renderBadge(VERIFIED);
    expect(await screen.findByText(/^Teslim ·/)).toBeInTheDocument();
    expect(screen.queryByText("Test verisi")).not.toBeInTheDocument();
  });

  it("yalnız adın sonundaki _test ekini sayar", async () => {
    renderBadge({ ...VERIFIED, database: "fiyat_test_kopya" });
    expect(await screen.findByText(/^Teslim ·/)).toBeInTheDocument();
    expect(screen.queryByText("Test verisi")).not.toBeInTheDocument();
  });

  it("yerel kurulumda teslim ve test rozeti göstermez", async () => {
    renderBadge({
      ...VERIFIED,
      mode: "local",
      verified: false,
      database: null,
    });
    expect(await screen.findByText("Yerel Kurulum")).toBeInTheDocument();
    expect(screen.queryByText("Test verisi")).not.toBeInTheDocument();
  });
});
