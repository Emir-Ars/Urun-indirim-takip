/**
 * Yerel, salt okunur FastAPI uclarına tek kaynaktan (same-origin) istek atan
 * merkezi HTTP istemcisi.
 *
 * Geliştirmede Vite server.proxy, Docker tesliminde Web Gateway istekleri
 * sabit 127.0.0.1:8000 API adresine iletir; tarayıcıya CORS açılmaz.
 */

export const DEFAULT_TIMEOUT_MS = 15_000;

export type ApiErrorCode =
  | "product_not_found"
  | "not_found"
  | "method_not_allowed"
  | "invalid_request"
  | "internal_error"
  | "pool_unavailable"
  | "database_unavailable"
  | "read_access_denied"
  | "schema_not_ready"
  | "prediction_unavailable"
  | "timeout"
  | "aborted"
  | "network_error"
  | "redirect_rejected"
  | "invalid_response"
  | "http_error";

const KNOWN_ERROR_MESSAGES: Readonly<Record<string, string>> = {
  "404:product_not_found": "Telefon bulunamadı.",
  "404:not_found": "İstenen API adresi bulunamadı.",
  "405:method_not_allowed": "Bu API adresinde yalnız GET kullanılabilir.",
  "422:invalid_request": "İstek parametreleri geçersiz.",
  "500:internal_error": "API cevabı hazırlanamadı.",
  "503:pool_unavailable": "Veritabanı bağlantısı şu anda alınamıyor.",
  "503:database_unavailable": "Veritabanı şu anda okunamıyor.",
  "503:read_access_denied": "API okuma hesabının izinleri uygun değil.",
  "503:schema_not_ready": "Veritabanı şeması API için hazır değil.",
  "503:prediction_unavailable": "Tahmin kaydı şu anda doğrulanamıyor.",
};

export class ApiError extends Error {
  readonly code: ApiErrorCode;
  readonly status: number | null;
  readonly requestId: string | null;

  constructor(
    code: ApiErrorCode,
    message: string,
    options?: {
      status?: number | null;
      requestId?: string | null;
      cause?: unknown;
    },
  ) {
    super(message, { cause: options?.cause });
    this.name = "ApiError";
    this.code = code;
    this.status = options?.status ?? null;
    this.requestId = options?.requestId ?? null;
  }
}

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError;
}

export interface ApiFetchOptions {
  signal?: AbortSignal;
  timeoutMs?: number;
}

export interface RequestTrace {
  requestId: string;
  path: string;
  status: number;
  receivedAt: string;
}

let lastRequestTrace: RequestTrace | null = null;

export function getLastRequestTrace(): RequestTrace | null {
  return lastRequestTrace;
}

export function resetLastRequestTrace(): void {
  lastRequestTrace = null;
}

function readRequestId(headers: Headers): string | null {
  const value = headers.get("X-Request-ID")?.trim();
  return value ? value : null;
}

function extractErrorCode(payload: unknown): string | null {
  if (typeof payload !== "object" || payload === null) {
    return null;
  }
  const detail = (payload as { detail?: unknown }).detail;
  if (typeof detail !== "object" || detail === null) {
    return null;
  }
  const code = (detail as { code?: unknown }).code;
  return typeof code === "string" && code.length > 0 ? code : null;
}

function assertSameOriginPath(path: string): void {
  if (!path.startsWith("/") || path.startsWith("//")) {
    throw new ApiError(
      "invalid_request",
      "İstek yalnızca aynı kaynaktaki göreli API yollarına gönderilebilir.",
    );
  }
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  const requestId = readRequestId(response.headers);
  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  const serverCode = extractErrorCode(payload);
  const key = serverCode ? `${response.status}:${serverCode}` : "";
  const knownMessage = KNOWN_ERROR_MESSAGES[key];
  if (serverCode && knownMessage) {
    return new ApiError(serverCode as ApiErrorCode, knownMessage, {
      status: response.status,
      requestId,
    });
  }
  return new ApiError("http_error", "Yerel API isteği tamamlanamadı.", {
    status: response.status,
    requestId,
  });
}

export async function apiFetch<T>(
  path: string,
  options: ApiFetchOptions = {},
): Promise<T> {
  assertSameOriginPath(path);

  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const externalSignal = options.signal;

  if (externalSignal?.aborted) {
    throw new ApiError("aborted", "API isteği iptal edildi.");
  }

  const controller = new AbortController();
  let timedOut = false;

  const onExternalAbort = () => {
    controller.abort();
  };
  externalSignal?.addEventListener("abort", onExternalAbort, { once: true });

  const timer = globalThis.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  let response: Response;
  try {
    response = await fetch(path, {
      method: "GET",
      headers: { Accept: "application/json" },
      // API yönlendirme yapmaz; olası 3xx açıkça reddedilir.
      // HTTP 304 koşullu önbellek tarayıcı tarafından şeffaf işlenir.
      redirect: "manual",
      signal: controller.signal,
    });
  } catch (error) {
    if (timedOut) {
      throw new ApiError("timeout", "Yerel API yanıtı zaman aşımına uğradı.", {
        cause: error,
      });
    }
    if (externalSignal?.aborted || controller.signal.aborted) {
      throw new ApiError("aborted", "API isteği iptal edildi.", {
        cause: error,
      });
    }
    throw new ApiError("network_error", "Yerel API'ye erişilemiyor.", {
      cause: error,
    });
  } finally {
    globalThis.clearTimeout(timer);
    externalSignal?.removeEventListener("abort", onExternalAbort);
  }

  const requestId = readRequestId(response.headers);
  if (requestId) {
    lastRequestTrace = {
      requestId,
      path,
      status: response.status,
      receivedAt: new Date().toISOString(),
    };
  }

  if (
    response.type === "opaqueredirect" ||
    (response.status >= 300 && response.status < 400)
  ) {
    throw new ApiError(
      "redirect_rejected",
      "Yerel API yönlendirmesi kabul edilmedi.",
      {
        status: response.status || null,
        requestId,
      },
    );
  }

  if (response.status >= 400) {
    throw await parseErrorResponse(response);
  }

  if (response.status !== 200) {
    throw new ApiError("invalid_response", "Yerel API cevabı geçersiz.", {
      status: response.status,
      requestId,
    });
  }

  try {
    return (await response.json()) as T;
  } catch (error) {
    throw new ApiError("invalid_response", "Yerel API cevabı geçersiz.", {
      status: response.status,
      requestId,
      cause: error,
    });
  }
}
