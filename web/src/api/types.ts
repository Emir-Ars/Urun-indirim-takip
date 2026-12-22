/**
 * OpenAPI şemasından (src/api/schema.ts) doğrudan türetilen okunaklı tip
 * kısayolları. Backend sözleşmesi değiştiğinde TypeScript derlemesi bozulur.
 */

import type { components, paths } from "./schema";

type JsonGet<T> = {
  get: { responses: { 200: { content: { "application/json": T } } } };
};

/** 200 JSON döndüren GET yolları; yalnız yazma kabul eden yollar elenir. */
type JsonGetPath = {
  [P in keyof paths]: paths[P] extends JsonGet<unknown> ? P : never;
}[keyof paths];

type JsonGet200<P extends JsonGetPath> =
  paths[P] extends JsonGet<infer T> ? T : never;

export type LivenessResponse = JsonGet200<"/livez">;
export type HealthResponse = JsonGet200<"/health">;
export type DeliveryResponse = JsonGet200<"/api/v1/delivery">;
export type MetricsResponse = JsonGet200<"/api/v1/metrics">;
export type StatusResponse = JsonGet200<"/api/v1/status">;
export type ProductsResponse = JsonGet200<"/api/v1/products">;
export type ProductSummaryResponse = JsonGet200<"/api/v1/products/summary">;
export type OverviewResponse = JsonGet200<"/api/v1/overview">;
export type CompareResponse = JsonGet200<"/api/v1/compare">;
export type RunsResponse = JsonGet200<"/api/v1/runs">;
export type ProductResponse = JsonGet200<"/api/v1/products/{product_key}">;
export type PredictionResponse =
  JsonGet200<"/api/v1/products/{product_key}/prediction">;
export type ShadowPreviewResponse =
  JsonGet200<"/api/v1/products/{product_key}/shadow-preview">;
export type SellerOverviewResponse = JsonGet200<"/api/v1/seller/overview">;
export type SellerPricingAdviceResponse =
  JsonGet200<"/api/v1/seller/products/{product_key}/pricing-advice">;

export type SellerListingsResponse = JsonGet200<"/api/v1/seller/listings">;
export type SellerAlertsResponse = JsonGet200<"/api/v1/seller/alerts">;
export type JobsResponse = JsonGet200<"/api/v1/jobs">;

export type ProductsSummaryQuery = NonNullable<
  paths["/api/v1/products/summary"]["get"]["parameters"]["query"]
>;
export type SummaryState = NonNullable<ProductsSummaryQuery["state"]>;
export type SummarySort = NonNullable<ProductsSummaryQuery["sort"]>;

export type ProductDetailQuery = NonNullable<
  paths["/api/v1/products/{product_key}"]["get"]["parameters"]["query"]
>;

export interface CompareQuery {
  keys: readonly string[];
  history_days?: number;
  cimri_days?: number;
}

export type SellerPricingAdviceQuery = NonNullable<
  paths["/api/v1/seller/products/{product_key}/pricing-advice"]["get"]["parameters"]["query"]
>;

export type RunsQuery = NonNullable<
  paths["/api/v1/runs"]["get"]["parameters"]["query"]
>;

export type ErrorResponse = components["schemas"]["ErrorResponse"];
export type ErrorDetail = components["schemas"]["ErrorDetail"];
export type Product = components["schemas"]["Product"];
export type ProductSummaryItem = components["schemas"]["ProductSummaryItem"];
export type ListingResponse = components["schemas"]["ListingResponse"];
export type HistoryResponse = components["schemas"]["HistoryResponse"];
export type MarketResponse = components["schemas"]["MarketResponse"];
export type StatisticsResponse = components["schemas"]["StatisticsResponse"];
export type RunResponse = components["schemas"]["RunResponse"];
export type RunSummaryItem = components["schemas"]["RunSummaryItem"];
export type BrandCount = components["schemas"]["BrandCount"];
export type PlatformLeader = components["schemas"]["PlatformLeader"];
export type OverviewCounts = components["schemas"]["OverviewCounts"];
export type EndpointMetrics = components["schemas"]["EndpointMetrics"];
export type ForecastResponse = components["schemas"]["ForecastResponse"];
export type ShadowPreviewForecastResponse =
  components["schemas"]["ShadowPreviewForecastResponse"];
export type SellerOverviewItem = components["schemas"]["SellerOverviewItem"];
export type SellerOverviewTotals =
  components["schemas"]["SellerOverviewTotals"];
export type SellerBandResponse = components["schemas"]["SellerBandResponse"];
export type SellerBandsResponse = components["schemas"]["SellerBandsResponse"];
export type SellerBreakevenResponse =
  components["schemas"]["SellerBreakevenResponse"];
export type SellerBreakdownResponse =
  components["schemas"]["SellerBreakdownResponse"];
export type SellerConfidenceResponse =
  components["schemas"]["SellerConfidenceResponse"];
export type SellerEconomicsResponse =
  components["schemas"]["SellerEconomicsResponse"];
export type SellerMarketSummaryResponse =
  components["schemas"]["SellerMarketSummaryResponse"];
export type SellerPositionResponse =
  components["schemas"]["SellerPositionResponse"];
export type SellerRiskSignalResponse =
  components["schemas"]["SellerRiskSignalResponse"];
export type SellerTariffResponse =
  components["schemas"]["SellerTariffResponse"];
export type SellerWarningResponse =
  components["schemas"]["SellerWarningResponse"];
export type SellerListingCreate = components["schemas"]["SellerListingCreate"];
/** Kaydın telefonu dışındaki alanları; ekleme ve değiştirmede aynıdır. */
export type SellerListingTerms = Omit<SellerListingCreate, "product_key">;
export type SellerListingUpdate = components["schemas"]["SellerListingUpdate"];
export type SellerListingResponse =
  components["schemas"]["SellerListingResponse"];
export type SellerAlertResponse = components["schemas"]["SellerAlertResponse"];
export type OnboardingTarget = components["schemas"]["OnboardingTarget"];
export type OnboardingAcceptedResponse =
  components["schemas"]["OnboardingAcceptedResponse"];
export type JobResponse = components["schemas"]["JobResponse"];
export type OfferWithOutlierResponse =
  components["schemas"]["OfferWithOutlierResponse"];
