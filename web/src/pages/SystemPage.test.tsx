import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { resetLastRequestTrace } from "../api";
import type {
  DeliveryResponse,
  HealthResponse,
  LivenessResponse,
  MetricsResponse,
  RunsResponse,
  StatusResponse,
} from "../api/types";
import { ThemeProvider } from "../theme/ThemeProvider";
import { SystemPage } from "./SystemPage";

function requestUrl(input: string | URL | Request): string {
  if (typeof input === "string") {
    return input;
  }
  return input instanceof URL ? input.toString() : input.url;
}

function jsonResponse(
  body: unknown,
  status = 200,
  headers: Record<string, string> = {},
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...headers },
  });
}

function renderSystem() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, refetchInterval: false },
    },
  });
  return render(
    <ThemeProvider initialTheme="light">
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={["/sistem"]}>
          <SystemPage />
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe("SystemPage", () => {
  const fetchMock =
    vi.fn<(input: string | URL | Request) => Promise<Response>>();

  beforeEach(() => {
    resetLastRequestTrace();
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    resetLastRequestTrace();
    vi.unstubAllGlobals();
  });

  it("canlı sağlık, son turlar, API metrikleri, X-Request-ID ve teslim kartlarını gösterir", async () => {
    fetchMock.mockImplementation((input) => {
      const url = requestUrl(input);
      if (url === "/livez") {
        return Promise.resolve(
          jsonResponse({ alive: true } satisfies LivenessResponse, 200, {
            "X-Request-ID": "req-livez-001",
          }),
        );
      }
      if (url === "/health") {
        return Promise.resolve(
          jsonResponse({ ready: true } satisfies HealthResponse, 200, {
            "X-Request-ID": "req-health-002",
          }),
        );
      }
      if (url === "/api/v1/status") {
        const body: StatusResponse = {
          running: null,
          completed: {
            run_id: 42,
            trigger: "scheduled",
            status: "completed",
            started_at: "2026-12-03T07:00:00Z",
            finished_at: "2026-12-03T07:31:00Z",
            planned_count: 112,
          },
        };
        return Promise.resolve(jsonResponse(body));
      }
      if (url.startsWith("/api/v1/runs")) {
        const body: RunsResponse = {
          runs: [
            {
              run_id: 42,
              trigger: "scheduled",
              status: "completed",
              started_at: "2026-12-03T07:00:00Z",
              finished_at: "2026-12-03T07:31:00Z",
              duration_seconds: 1860,
              planned_count: 112,
              offer_count: 104,
              sold_out_count: 6,
              error_count: 2,
              unchecked_count: 0,
              error_codes: [{ code: "http_404", count: 2 }],
            },
          ],
          generated_at: "2026-12-03T08:00:00Z",
        };
        return Promise.resolve(jsonResponse(body));
      }
      if (url === "/api/v1/metrics") {
        const body: MetricsResponse = {
          started_at: "2026-12-03T06:00:00Z",
          uptime_seconds: 7200,
          total_requests: 50,
          status_2xx: 30,
          status_3xx: 20,
          status_4xx: 0,
          status_5xx: 0,
          etag_responses: 40,
          not_modified: 20,
          not_modified_ratio: 0.5,
          window_size: 500,
          endpoints: [
            {
              route: "/api/v1/overview",
              method: "GET",
              count: 50,
              window_count: 50,
              avg_ms: 8.4,
              p95_ms: 19.2,
            },
          ],
          generated_at: "2026-12-03T08:00:00Z",
        };
        return Promise.resolve(
          jsonResponse(body, 200, { "X-Request-ID": "req-metrics-999" }),
        );
      }
      if (url === "/api/v1/delivery") {
        const body: DeliveryResponse = {
          mode: "delivery",
          verified: true,
          database: "fiyat_takip_delivery",
          captured_at: "2026-12-03T07:35:00Z",
          prepared_at: "2026-12-03T07:40:00Z",
          code_commit: "606674c1234567890abcdef1234567890abcdef1",
          bundle_sha256_short: "a1b2c3d4e5f6",
          generated_at: "2026-12-03T08:00:00Z",
        };
        return Promise.resolve(jsonResponse(body));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });

    renderSystem();

    expect(
      screen.getByRole("heading", { level: 1, name: "Sistem ve API Sağlığı" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("Ayakta")).toBeInTheDocument();
    expect(await screen.findByText("Hazır")).toBeInTheDocument();
    expect(await screen.findByText("Son 1 Toplama Turu")).toBeInTheDocument();
    expect(screen.getByText("http_404")).toBeInTheDocument();
    expect(await screen.findByText("%50,0")).toBeInTheDocument();
    expect(screen.getByText("/api/v1/overview")).toBeInTheDocument();
    expect(screen.getByText("a1b2c3d4e5f6")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Swagger UI (/docs)" }),
    ).toHaveAttribute("href", "/docs");
  });
});
