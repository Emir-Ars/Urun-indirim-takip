/**
 * Merkezi query key fabrikası ve API uçları için TanStack Query hook'ları.
 */

import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";

import type { ApiError } from "./client";
import {
  cancelJob,
  createOnboardingJob,
  createSellerListing,
  deleteSellerListing,
  dismissSellerAlert,
  getCompare,
  getDelivery,
  getHealth,
  getJobs,
  getLivez,
  getMetrics,
  getOverview,
  getPrediction,
  getProduct,
  getProducts,
  getProductsSummary,
  getRuns,
  getSellerAlerts,
  getSellerListings,
  getSellerOverview,
  getSellerPricingAdvice,
  getShadowPreview,
  getStatus,
  updateSellerListing,
} from "./endpoints";
import { AUTO_REFRESH_MS } from "./queryClient";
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
  SellerListingResponse,
  SellerListingsResponse,
  SellerListingTerms,
  SellerOverviewResponse,
  SellerPricingAdviceQuery,
  SellerPricingAdviceResponse,
  ShadowPreviewResponse,
  StatusResponse,
} from "./types";

export const queryKeys = {
  livez: () => ["api", "livez"] as const,
  health: () => ["api", "health"] as const,
  delivery: () => ["api", "delivery"] as const,
  metrics: () => ["api", "metrics"] as const,
  status: () => ["api", "status"] as const,
  products: () => ["api", "products"] as const,
  productsSummary: (query: ProductsSummaryQuery = {}) =>
    ["api", "products", "summary", query] as const,
  overview: () => ["api", "overview"] as const,
  compare: (query: CompareQuery) => ["api", "compare", query] as const,
  runs: (limit?: number) => ["api", "runs", { limit: limit ?? 20 }] as const,
  product: (productKey: string, query: ProductDetailQuery = {}) =>
    ["api", "product", productKey, query] as const,
  prediction: (productKey: string) =>
    ["api", "prediction", productKey] as const,
  shadowPreview: (productKey: string) =>
    ["api", "shadow-preview", productKey] as const,
  sellerOverview: () => ["api", "seller", "overview"] as const,
  sellerPricingAdvice: (
    productKey: string,
    query: SellerPricingAdviceQuery = {},
  ) => ["api", "seller", "pricing-advice", productKey, query] as const,
  sellerListings: () => ["api", "seller", "listings"] as const,
  sellerAlerts: () => ["api", "seller", "alerts"] as const,
  jobs: () => ["api", "jobs"] as const,
};

/** Süren iş varken ilerleme bu aralıkla okunur (API'nin Retry-After değeri). */
export const JOB_POLL_MS = 3_000;

export interface QueryToggleOptions {
  enabled?: boolean;
}

export function useLivez(
  options?: QueryToggleOptions,
): UseQueryResult<LivenessResponse, ApiError> {
  return useQuery<LivenessResponse, ApiError>({
    queryKey: queryKeys.livez(),
    queryFn: ({ signal }) => getLivez({ signal }),
    enabled: options?.enabled,
  });
}

export function useHealth(
  options?: QueryToggleOptions,
): UseQueryResult<HealthResponse, ApiError> {
  return useQuery<HealthResponse, ApiError>({
    queryKey: queryKeys.health(),
    queryFn: ({ signal }) => getHealth({ signal }),
    enabled: options?.enabled,
  });
}

export function useDelivery(
  options?: QueryToggleOptions,
): UseQueryResult<DeliveryResponse, ApiError> {
  return useQuery<DeliveryResponse, ApiError>({
    queryKey: queryKeys.delivery(),
    queryFn: ({ signal }) => getDelivery({ signal }),
    // Teslim kaydı API süreci çalışırken değişmez; 30 sn yenileme gerekmez.
    staleTime: Infinity,
    refetchInterval: false,
    refetchOnWindowFocus: false,
    enabled: options?.enabled,
  });
}

export function useMetrics(
  options?: QueryToggleOptions,
): UseQueryResult<MetricsResponse, ApiError> {
  return useQuery<MetricsResponse, ApiError>({
    queryKey: queryKeys.metrics(),
    queryFn: ({ signal }) => getMetrics({ signal }),
    enabled: options?.enabled,
  });
}

export function useStatus(
  options?: QueryToggleOptions,
): UseQueryResult<StatusResponse, ApiError> {
  return useQuery<StatusResponse, ApiError>({
    queryKey: queryKeys.status(),
    queryFn: ({ signal }) => getStatus({ signal }),
    enabled: options?.enabled,
  });
}

export function useProducts(
  options?: QueryToggleOptions,
): UseQueryResult<ProductsResponse, ApiError> {
  return useQuery<ProductsResponse, ApiError>({
    queryKey: queryKeys.products(),
    queryFn: ({ signal }) => getProducts({ signal }),
    enabled: options?.enabled,
  });
}

export function useProductsSummary(
  query: ProductsSummaryQuery = {},
  options?: QueryToggleOptions,
): UseQueryResult<ProductSummaryResponse, ApiError> {
  return useQuery<ProductSummaryResponse, ApiError>({
    queryKey: queryKeys.productsSummary(query),
    queryFn: ({ signal }) => getProductsSummary(query, { signal }),
    enabled: options?.enabled,
  });
}

export function useOverview(
  options?: QueryToggleOptions,
): UseQueryResult<OverviewResponse, ApiError> {
  return useQuery<OverviewResponse, ApiError>({
    queryKey: queryKeys.overview(),
    queryFn: ({ signal }) => getOverview({ signal }),
    enabled: options?.enabled,
  });
}

function sameKeyOrder(a: readonly string[], b: readonly string[]): boolean {
  return a.length === b.length && a.every((key, index) => key === b[index]);
}

export function useCompare(
  query: CompareQuery,
  options?: QueryToggleOptions,
): UseQueryResult<CompareResponse, ApiError> {
  const validCount = query.keys.length >= 2 && query.keys.length <= 4;
  return useQuery<CompareResponse, ApiError>({
    queryKey: queryKeys.compare(query),
    queryFn: ({ signal }) => getCompare(query, { signal }),
    // Aynı telefon kümesinde gün aralığı değişirken ekran sıçramaz; telefon
    // listesi değiştiğinde eski karşılaştırma sonucu gösterilmez.
    placeholderData: (previousData, previousQuery) => {
      const prevQuery = previousQuery?.queryKey[2] as CompareQuery | undefined;
      return prevQuery && sameKeyOrder(prevQuery.keys, query.keys)
        ? previousData
        : undefined;
    },
    enabled: (options?.enabled ?? true) && validCount,
  });
}

export function useRuns(
  limit?: number,
  options?: QueryToggleOptions,
): UseQueryResult<RunsResponse, ApiError> {
  return useQuery<RunsResponse, ApiError>({
    queryKey: queryKeys.runs(limit),
    queryFn: ({ signal }) => getRuns(limit, { signal }),
    enabled: options?.enabled,
  });
}

export function useProduct(
  productKey: string,
  query: ProductDetailQuery = {},
  options?: QueryToggleOptions,
): UseQueryResult<ProductResponse, ApiError> {
  return useQuery<ProductResponse, ApiError>({
    queryKey: queryKeys.product(productKey, query),
    queryFn: ({ signal }) => getProduct(productKey, query, { signal }),
    // Aynı telefonda gün aralığı değişirken ekran sıçramaz; başka telefona
    // geçildiğinde önceki telefonun verisi gösterilmez.
    placeholderData: (previousData, previousQuery) =>
      previousQuery?.queryKey[2] === productKey ? previousData : undefined,
    enabled: (options?.enabled ?? true) && productKey.length > 0,
  });
}

export function usePrediction(
  productKey: string,
  options?: QueryToggleOptions,
): UseQueryResult<PredictionResponse, ApiError> {
  return useQuery<PredictionResponse, ApiError>({
    queryKey: queryKeys.prediction(productKey),
    queryFn: ({ signal }) => getPrediction(productKey, { signal }),
    // Tahmin kartı ürün detayından bağımsızdır; hata durumunda hemen raporlanır.
    retry: false,
    enabled: (options?.enabled ?? true) && productKey.length > 0,
  });
}

export function useShadowPreview(
  productKey: string,
  options?: QueryToggleOptions,
): UseQueryResult<ShadowPreviewResponse, ApiError> {
  return useQuery<ShadowPreviewResponse, ApiError>({
    queryKey: queryKeys.shadowPreview(productKey),
    queryFn: ({ signal }) => getShadowPreview(productKey, { signal }),
    // Ön izleme yalnız ek bilgidir; hata olursa beklemeden kapalı karta düşülür.
    retry: false,
    enabled: (options?.enabled ?? true) && productKey.length > 0,
  });
}

export function useSellerOverview(
  options?: QueryToggleOptions,
): UseQueryResult<SellerOverviewResponse, ApiError> {
  return useQuery<SellerOverviewResponse, ApiError>({
    queryKey: queryKeys.sellerOverview(),
    queryFn: ({ signal }) => getSellerOverview({ signal }),
    enabled: options?.enabled,
  });
}

export function useSellerPricingAdvice(
  productKey: string,
  query: SellerPricingAdviceQuery = {},
  options?: QueryToggleOptions,
): UseQueryResult<SellerPricingAdviceResponse, ApiError> {
  return useQuery<SellerPricingAdviceResponse, ApiError>({
    queryKey: queryKeys.sellerPricingAdvice(productKey, query),
    queryFn: ({ signal }) =>
      getSellerPricingAdvice(productKey, query, { signal }),
    // Aynı telefonda simülatör girdileri değişirken ekran sıçramaz; başka
    // telefona geçildiğinde önceki telefonun önerisi gösterilmez.
    placeholderData: (previousData, previousQuery) =>
      previousQuery?.queryKey[3] === productKey ? previousData : undefined,
    enabled: (options?.enabled ?? true) && productKey.length > 0,
  });
}

export function useSellerListings(): UseQueryResult<
  SellerListingsResponse,
  ApiError
> {
  return useQuery<SellerListingsResponse, ApiError>({
    queryKey: queryKeys.sellerListings(),
    queryFn: ({ signal }) => getSellerListings({ signal }),
    // Satıcı kayıtları kapalı kurulumda (ör. teslim kopyası) durum değişmez.
    refetchInterval: (query) =>
      query.state.error?.code === "seller_store_disabled"
        ? false
        : AUTO_REFRESH_MS,
  });
}

export function useSellerAlerts(
  options?: QueryToggleOptions,
): UseQueryResult<SellerAlertsResponse, ApiError> {
  return useQuery<SellerAlertsResponse, ApiError>({
    queryKey: queryKeys.sellerAlerts(),
    queryFn: ({ signal }) => getSellerAlerts({ signal }),
    enabled: options?.enabled,
  });
}

export function isActiveJob(job: JobResponse): boolean {
  return job.status === "queued" || job.status === "running";
}

export function useJobs(
  options?: QueryToggleOptions,
): UseQueryResult<JobsResponse, ApiError> {
  return useQuery<JobsResponse, ApiError>({
    queryKey: queryKeys.jobs(),
    queryFn: ({ signal }) => getJobs({ signal }),
    refetchInterval: (query) =>
      query.state.data?.items.some(isActiveJob) ? JOB_POLL_MS : AUTO_REFRESH_MS,
    enabled: options?.enabled,
  });
}

export interface SaveListingInput {
  productKey: string;
  terms: SellerListingTerms;
  /** Değiştirilecek kayıt; yoksa yeni kayıt açılır. */
  current: Pick<SellerListingResponse, "id" | "version"> | null;
}

export function useSaveListing(): UseMutationResult<
  SellerListingResponse,
  ApiError,
  SaveListingInput
> {
  const queryClient = useQueryClient();
  return useMutation<SellerListingResponse, ApiError, SaveListingInput>({
    mutationFn: ({ productKey, terms, current }) =>
      current
        ? updateSellerListing(current.id, current.version, terms)
        : createSellerListing({ product_key: productKey, ...terms }),
    onSuccess: (saved) => {
      queryClient.setQueryData<SellerListingsResponse>(
        queryKeys.sellerListings(),
        (previous) => ({
          items: [
            saved,
            ...(previous?.items ?? []).filter((item) => item.id !== saved.id),
          ],
        }),
      );
    },
    onSettled: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.sellerListings() }),
  });
}

export function useDeleteListing(): UseMutationResult<
  void,
  ApiError,
  Pick<SellerListingResponse, "id" | "version">
> {
  const queryClient = useQueryClient();
  return useMutation<
    void,
    ApiError,
    Pick<SellerListingResponse, "id" | "version">
  >({
    mutationFn: ({ id, version }) => deleteSellerListing(id, version),
    // Silinen kaydın açık uyarıları da kapanır.
    onSettled: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.sellerListings() }),
        queryClient.invalidateQueries({ queryKey: queryKeys.sellerAlerts() }),
      ]),
  });
}

export function useDismissAlert(): UseMutationResult<
  SellerAlertResponse,
  ApiError,
  number
> {
  const queryClient = useQueryClient();
  return useMutation<SellerAlertResponse, ApiError, number>({
    mutationFn: dismissSellerAlert,
    onSettled: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.sellerAlerts() }),
  });
}

export interface StartOnboardingInput {
  target: OnboardingTarget;
  idempotencyKey: string;
}

export function useStartOnboarding(): UseMutationResult<
  OnboardingAcceptedResponse,
  ApiError,
  StartOnboardingInput
> {
  const queryClient = useQueryClient();
  return useMutation<
    OnboardingAcceptedResponse,
    ApiError,
    StartOnboardingInput
  >({
    mutationFn: ({ target, idempotencyKey }) =>
      createOnboardingJob(target, idempotencyKey),
    onSettled: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs() }),
  });
}

export function useCancelJob(): UseMutationResult<
  JobResponse,
  ApiError,
  string
> {
  const queryClient = useQueryClient();
  return useMutation<JobResponse, ApiError, string>({
    mutationFn: cancelJob,
    onSettled: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs() }),
  });
}
