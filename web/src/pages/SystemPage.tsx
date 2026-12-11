import { RefreshCw } from "lucide-react";

import {
  getLastRequestTrace,
  useDelivery,
  useHealth,
  useLivez,
  useMetrics,
  useRuns,
  useStatus,
} from "../api";
import { ErrorNotice } from "../features/overview/ProductBadges";
import { ApiMetricsCard } from "../features/system/ApiMetricsCard";
import { DeliverySecurityCard } from "../features/system/DeliverySecurityCard";
import { HealthStatusCards } from "../features/system/HealthStatusCards";
import { RunsHistorySection } from "../features/system/RunsHistorySection";

export function SystemPage() {
  const livezQuery = useLivez();
  const healthQuery = useHealth();
  const statusQuery = useStatus();
  const runsQuery = useRuns(20);
  const metricsQuery = useMetrics();
  const deliveryQuery = useDelivery();

  const isRefreshing =
    livezQuery.isFetching ||
    healthQuery.isFetching ||
    statusQuery.isFetching ||
    runsQuery.isFetching ||
    metricsQuery.isFetching;

  const handleRefreshAll = () => {
    void Promise.all([
      livezQuery.refetch(),
      healthQuery.refetch(),
      statusQuery.refetch(),
      runsQuery.refetch(),
      metricsQuery.refetch(),
      deliveryQuery.refetch(),
    ]);
  };

  const lastTrace = getLastRequestTrace();

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-medium tracking-wide text-accent uppercase">
            İşletim ve Gözlemlenebilirlik
          </p>
          <h1 className="text-3xl font-medium tracking-tight text-ink sm:text-4xl">
            Sistem ve API Sağlığı
          </h1>
          <p className="mt-1 text-sm text-ink-muted">
            Canlı servis hazırlığı, son 20 toplama turunun başarımı, API yanıt
            süreleri ve teslim güvenlik bilgileri.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRefreshAll}
          disabled={isRefreshing}
          className="inline-flex items-center gap-1.5 self-start rounded-xl border border-border-subtle bg-surface-elevated px-3.5 py-2 text-xs font-medium text-ink transition hover:border-accent hover:text-accent disabled:opacity-60 sm:self-auto"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          <span>{isRefreshing ? "Yenileniyor…" : "Şimdi yenile"}</span>
        </button>
      </header>

      <HealthStatusCards
        livezQuery={livezQuery}
        healthQuery={healthQuery}
        statusQuery={statusQuery}
      />

      {/* Son 20 toplama turu */}
      {runsQuery.isLoading ? (
        <div
          aria-label="Toplama turları yükleniyor"
          className="h-80 animate-pulse rounded-2xl border border-border-subtle bg-surface-elevated"
        />
      ) : runsQuery.isError ? (
        <ErrorNotice
          title="Toplama turları yüklenemedi"
          error={runsQuery.error}
          onRetry={() => {
            void runsQuery.refetch();
          }}
        />
      ) : runsQuery.data ? (
        <RunsHistorySection runs={runsQuery.data.runs} />
      ) : null}

      {/* Canlı API performans kartı */}
      {metricsQuery.isLoading ? (
        <div
          aria-label="API metrikleri yükleniyor"
          className="h-64 animate-pulse rounded-2xl border border-border-subtle bg-surface-elevated"
        />
      ) : metricsQuery.isError ? (
        <ErrorNotice
          title="API metrikleri yüklenemedi"
          error={metricsQuery.error}
          onRetry={() => {
            void metricsQuery.refetch();
          }}
        />
      ) : metricsQuery.data ? (
        <ApiMetricsCard metrics={metricsQuery.data} lastTrace={lastTrace} />
      ) : null}

      {/* Teslim ve güvenlik kartı */}
      {deliveryQuery.isLoading ? (
        <div
          aria-label="Teslim bilgisi yükleniyor"
          className="h-48 animate-pulse rounded-2xl border border-border-subtle bg-surface-elevated"
        />
      ) : deliveryQuery.isError ? (
        <ErrorNotice
          title="Teslim bilgisi yüklenemedi"
          error={deliveryQuery.error}
          onRetry={() => {
            void deliveryQuery.refetch();
          }}
        />
      ) : deliveryQuery.data ? (
        <DeliverySecurityCard delivery={deliveryQuery.data} />
      ) : null}
    </div>
  );
}
