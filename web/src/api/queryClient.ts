/**
 * TanStack Query istemci fabrikası: 30 saniyelik arka plan yenilemesi ve
 * 4xx hatalarında gereksiz tekrarı engelleyen akıllı yeniden deneme kuralı.
 */

import { QueryClient } from "@tanstack/react-query";

import { isApiError } from "./client";

export const AUTO_REFRESH_MS = 30_000;

export function shouldRetryApiError(
  failureCount: number,
  error: unknown,
): boolean {
  if (failureCount >= 1) {
    return false;
  }
  if (isApiError(error)) {
    if (
      error.code === "aborted" ||
      error.code === "invalid_request" ||
      error.code === "redirect_rejected" ||
      error.code === "prediction_unavailable" ||
      error.code === "seller_store_disabled"
    ) {
      return false;
    }
    if (error.status !== null && error.status >= 400 && error.status < 500) {
      return false;
    }
  }
  return true;
}

export interface CreateQueryClientOptions {
  retry?: boolean;
  refetchInterval?: number | false;
}

export function createQueryClient(
  options: CreateQueryClientOptions = {},
): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        // Sunucu ETag + Cache-Control: no-cache döner; tazelik doğrulaması
        // veri değişmediyse gövdesiz 304 ile maliyetsiz tamamlanır.
        staleTime: 0,
        gcTime: 5 * 60_000,
        refetchInterval: options.refetchInterval ?? AUTO_REFRESH_MS,
        refetchIntervalInBackground: false,
        refetchOnWindowFocus: true,
        retry: options.retry === false ? false : shouldRetryApiError,
        retryDelay: 1_000,
      },
    },
  });
}
