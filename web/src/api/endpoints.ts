/**
 * OpenAPI sözleşmesindeki uçlar için tip güvenli fonksiyonlar.
 */

import { ApiError, apiFetch, apiSend, type ApiFetchOptions } from "./client";
import type {
  CompareQuery,
  CompareResponse,
  DeliveryResponse,
  HealthResponse,
  JobResponse,
  JobsResponse,
  LivenessResponse,
  MetricsResponse,
  OnboardingAcceptedResponse,
  OnboardingTarget,
  OverviewResponse,
  PredictionResponse,
  ProductDetailQuery,
  ProductResponse,
  ProductsResponse,
  ProductsSummaryQuery,
  ProductSummaryResponse,
  RunsResponse,
  SellerAlertResponse,
  SellerAlertsResponse,
  SellerListingCreate,
  SellerListingResponse,
  SellerListingsResponse,
  SellerListingUpdate,
  SellerOverviewResponse,
  SellerPricingAdviceQuery,
  SellerPricingAdviceResponse,
  ShadowPreviewResponse,
  StatusResponse,
} from "./types";

const PRODUCT_KEY_PATTERN = /^[a-z][a-z0-9_]*$/;
const MAX_PRODUCT_KEY_LENGTH = 128;

function assertProductKey(productKey: string): string {
  if (
    productKey.length === 0 ||
    productKey.length > MAX_PRODUCT_KEY_LENGTH ||
    !PRODUCT_KEY_PATTERN.test(productKey)
  ) {
    throw new ApiError("invalid_request", "İstek parametreleri geçersiz.");
  }
  return productKey;
}

function assertPositiveIntInRange(
  value: number,
  min: number,
  max: number,
): number {
  if (!Number.isInteger(value) || value < min || value > max) {
    throw new ApiError("invalid_request", "İstek parametreleri geçersiz.");
  }
  return value;
}

function withQuery(
  path: string,
  entries: ReadonlyArray<
    readonly [string, string | number | boolean | null | undefined]
  >,
): string {
  const params = new URLSearchParams();
  for (const [key, value] of entries) {
    if (value === undefined || value === null || value === "") {
      continue;
    }
    // FastAPI bool sorgu parametresi "true"/"false" metnini kabul eder.
    params.set(
      key,
      typeof value === "boolean" ? (value ? "true" : "false") : String(value),
    );
  }
  const query = params.toString();
  return query ? `${path}?${query}` : path;
}

export function getLivez(options?: ApiFetchOptions): Promise<LivenessResponse> {
  return apiFetch<LivenessResponse>("/livez", options);
}

export function getHealth(options?: ApiFetchOptions): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/health", options);
}

export function getDelivery(
  options?: ApiFetchOptions,
): Promise<DeliveryResponse> {
  return apiFetch<DeliveryResponse>("/api/v1/delivery", options);
}

export function getMetrics(
  options?: ApiFetchOptions,
): Promise<MetricsResponse> {
  return apiFetch<MetricsResponse>("/api/v1/metrics", options);
}

export function getStatus(options?: ApiFetchOptions): Promise<StatusResponse> {
  return apiFetch<StatusResponse>("/api/v1/status", options);
}

export function getProducts(
  options?: ApiFetchOptions,
): Promise<ProductsResponse> {
  return apiFetch<ProductsResponse>("/api/v1/products", options);
}

export function getProductsSummary(
  query: ProductsSummaryQuery = {},
  options?: ApiFetchOptions,
): Promise<ProductSummaryResponse> {
  const url = withQuery("/api/v1/products/summary", [
    ["q", query.q?.trim()],
    ["brand", query.brand?.trim()],
    ["storage_gb", query.storage_gb],
    ["state", query.state],
    ["platform", query.platform?.trim()],
    ["min_price", query.min_price],
    ["max_price", query.max_price],
    ["sort", query.sort],
    ["limit", query.limit],
    ["offset", query.offset],
  ]);
  return apiFetch<ProductSummaryResponse>(url, options);
}

export function getOverview(
  options?: ApiFetchOptions,
): Promise<OverviewResponse> {
  return apiFetch<OverviewResponse>("/api/v1/overview", options);
}

export async function getCompare(
  query: CompareQuery,
  options?: ApiFetchOptions,
): Promise<CompareResponse> {
  const keys = query.keys;
  if (keys.length < 2 || keys.length > 4) {
    throw new ApiError("invalid_request", "İstek parametreleri geçersiz.");
  }
  const unique = new Set<string>();
  for (const key of keys) {
    assertProductKey(key);
    if (unique.has(key)) {
      throw new ApiError("invalid_request", "İstek parametreleri geçersiz.");
    }
    unique.add(key);
  }
  const historyDays =
    query.history_days !== undefined
      ? assertPositiveIntInRange(query.history_days, 1, 366)
      : undefined;
  const cimriDays =
    query.cimri_days !== undefined
      ? assertPositiveIntInRange(query.cimri_days, 1, 366)
      : undefined;

  const url = withQuery("/api/v1/compare", [
    ["keys", keys.join(",")],
    ["history_days", historyDays],
    ["cimri_days", cimriDays],
  ]);
  return apiFetch<CompareResponse>(url, options);
}

export async function getRuns(
  limit?: number,
  options?: ApiFetchOptions,
): Promise<RunsResponse> {
  const checkedLimit =
    limit !== undefined ? assertPositiveIntInRange(limit, 1, 100) : undefined;
  const url = withQuery("/api/v1/runs", [["limit", checkedLimit]]);
  return apiFetch<RunsResponse>(url, options);
}

export async function getProduct(
  productKey: string,
  query: ProductDetailQuery = {},
  options?: ApiFetchOptions,
): Promise<ProductResponse> {
  const key = assertProductKey(productKey);
  const historyDays =
    query.history_days !== undefined
      ? assertPositiveIntInRange(query.history_days, 1, 366)
      : undefined;
  const cimriDays =
    query.cimri_days !== undefined
      ? assertPositiveIntInRange(query.cimri_days, 1, 366)
      : undefined;

  const url = withQuery(`/api/v1/products/${encodeURIComponent(key)}`, [
    ["history_days", historyDays],
    ["cimri_days", cimriDays],
  ]);
  return apiFetch<ProductResponse>(url, options);
}

export async function getPrediction(
  productKey: string,
  options?: ApiFetchOptions,
): Promise<PredictionResponse> {
  const key = assertProductKey(productKey);
  return apiFetch<PredictionResponse>(
    `/api/v1/products/${encodeURIComponent(key)}/prediction`,
    options,
  );
}

export async function getShadowPreview(
  productKey: string,
  options?: ApiFetchOptions,
): Promise<ShadowPreviewResponse> {
  const key = assertProductKey(productKey);
  return apiFetch<ShadowPreviewResponse>(
    `/api/v1/products/${encodeURIComponent(key)}/shadow-preview`,
    options,
  );
}

export function getSellerOverview(
  options?: ApiFetchOptions,
): Promise<SellerOverviewResponse> {
  return apiFetch<SellerOverviewResponse>("/api/v1/seller/overview", options);
}

export async function getSellerPricingAdvice(
  productKey: string,
  query: SellerPricingAdviceQuery = {},
  options?: ApiFetchOptions,
): Promise<SellerPricingAdviceResponse> {
  const key = assertProductKey(productKey);
  const url = withQuery(
    `/api/v1/seller/products/${encodeURIComponent(key)}/pricing-advice`,
    [
      ["platform", query.platform?.trim()],
      ["target_price_kurus", query.target_price_kurus],
      ["cost_inc_vat_kurus", query.cost_inc_vat_kurus],
      ["shipping_inc_vat_kurus", query.shipping_inc_vat_kurus],
      ["service_fee_inc_vat_kurus", query.service_fee_inc_vat_kurus],
      ["commission_rate", query.commission_rate],
      ["commission_includes_vat", query.commission_includes_vat],
      ["is_same_day_ship", query.is_same_day_ship],
      ["return_risk_rate", query.return_risk_rate],
      ["min_net_margin", query.min_net_margin],
      ["is_refurbished", query.is_refurbished],
    ],
  );
  return apiFetch<SellerPricingAdviceResponse>(url, options);
}

export function getSellerListings(
  options?: ApiFetchOptions,
): Promise<SellerListingsResponse> {
  return apiFetch<SellerListingsResponse>("/api/v1/seller/listings", options);
}

export function createSellerListing(
  body: SellerListingCreate,
): Promise<SellerListingResponse> {
  return apiSend<SellerListingResponse>("POST", "/api/v1/seller/listings", {
    body,
  });
}

/** `version` bilinen son sürümdür; kayıt bu arada değiştiyse 412 döner. */
export function updateSellerListing(
  id: number,
  version: number,
  body: SellerListingUpdate,
): Promise<SellerListingResponse> {
  return apiSend<SellerListingResponse>(
    "PATCH",
    `/api/v1/seller/listings/${id}`,
    { body, headers: { "If-Match": `"${version}"` } },
  );
}

export function deleteSellerListing(
  id: number,
  version: number,
): Promise<void> {
  return apiSend<void>("DELETE", `/api/v1/seller/listings/${id}`, {
    headers: { "If-Match": `"${version}"` },
  });
}

export function getSellerAlerts(
  options?: ApiFetchOptions,
): Promise<SellerAlertsResponse> {
  return apiFetch<SellerAlertsResponse>("/api/v1/seller/alerts", options);
}

export function dismissSellerAlert(id: number): Promise<SellerAlertResponse> {
  return apiSend<SellerAlertResponse>("PATCH", `/api/v1/seller/alerts/${id}`, {
    body: { status: "dismissed" },
  });
}

export function getJobs(options?: ApiFetchOptions): Promise<JobsResponse> {
  return apiFetch<JobsResponse>("/api/v1/jobs", options);
}

/** Aynı `idempotencyKey` ile yinelenen istek ikinci iş açmaz. */
export function createOnboardingJob(
  body: OnboardingTarget,
  idempotencyKey: string,
): Promise<OnboardingAcceptedResponse> {
  return apiSend<OnboardingAcceptedResponse>(
    "POST",
    "/api/v1/seller/onboarding-jobs",
    { body, headers: { "Idempotency-Key": idempotencyKey } },
  );
}

export function cancelJob(id: string): Promise<JobResponse> {
  return apiSend<JobResponse>(
    "POST",
    `/api/v1/jobs/${encodeURIComponent(id)}/cancel`,
  );
}
