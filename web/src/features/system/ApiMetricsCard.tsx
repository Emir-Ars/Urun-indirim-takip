import { Gauge } from "lucide-react";
import { useMemo } from "react";

import type { MetricsResponse, RequestTrace } from "../../api";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  EMPTY_VALUE,
  formatDuration,
  formatInteger,
  formatIstanbulTime,
  formatMilliseconds,
  formatPercent,
} from "../../lib/format";
import { sortEndpointsByCount } from "./systemHelpers";

export interface ApiMetricsCardProps {
  metrics: MetricsResponse;
  lastTrace: RequestTrace | null;
}

export function ApiMetricsCard({ metrics, lastTrace }: ApiMetricsCardProps) {
  const orderedEndpoints = useMemo(
    () => sortEndpointsByCount(metrics.endpoints),
    [metrics.endpoints],
  );

  const etagRatioText =
    metrics.not_modified_ratio != null
      ? formatPercent(metrics.not_modified_ratio * 100, { decimals: 1 })
      : "Henüz yok";

  return (
    <Card className="space-y-5">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2">
          <Gauge className="h-4 w-4 text-accent" aria-hidden="true" />
          <div>
            <h2 className="text-base font-semibold text-ink">
              Canlı API Performansı (/api/v1/metrics)
            </h2>
            <p className="text-xs text-ink-muted">
              Süreç açılışından beri bellek içi sabit pencereli (son{" "}
              {formatInteger(metrics.window_size)} istek/uç) yanıt süresi ve
              ETag önbellek metrikleri.
            </p>
          </div>
        </div>
        <span className="text-xs text-ink-muted tabular-nums">
          Başlangıç:{" "}
          {formatIstanbulTime(metrics.started_at, { includeSeconds: false })}
        </span>
      </div>

      {/* Üst metrik özeti */}
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-border-subtle bg-surface p-3">
          <dt className="text-xs text-ink-muted">Çalışma süresi</dt>
          <dd className="mt-1 text-lg font-semibold text-ink tabular-nums">
            {formatDuration(metrics.uptime_seconds)}
          </dd>
        </div>
        <div className="rounded-xl border border-border-subtle bg-surface p-3">
          <dt className="text-xs text-ink-muted">Toplam istek</dt>
          <dd className="mt-1 text-lg font-semibold text-ink tabular-nums">
            {formatInteger(metrics.total_requests)}
          </dd>
        </div>
        <div className="rounded-xl border border-border-subtle bg-surface p-3">
          <dt className="text-xs text-ink-muted">304 ETag isabeti</dt>
          <dd className="mt-1 text-lg font-semibold text-ink tabular-nums">
            {etagRatioText}
          </dd>
          <p className="mt-0.5 text-[11px] text-ink-muted tabular-nums">
            {formatInteger(metrics.not_modified)} /{" "}
            {formatInteger(metrics.etag_responses)} ETag yanıtı
          </p>
        </div>
        <div className="rounded-xl border border-border-subtle bg-surface p-3">
          <dt className="text-xs text-ink-muted">Son X-Request-ID</dt>
          <dd
            className="mt-1 truncate font-mono text-xs font-semibold text-ink"
            title={
              lastTrace
                ? `${lastTrace.requestId} (${lastTrace.path} · HTTP ${lastTrace.status})`
                : undefined
            }
          >
            {lastTrace ? lastTrace.requestId : EMPTY_VALUE}
          </dd>
          <p className="mt-0.5 truncate text-[11px] text-ink-muted">
            {lastTrace
              ? `${lastTrace.path} · HTTP ${lastTrace.status}`
              : "Henüz yanıt başlığı gözlenmedi"}
          </p>
        </div>
      </dl>

      {/* HTTP durum sınıfı dağılımı */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-medium text-ink-muted">
          HTTP durum dağılımı:
        </span>
        <Badge tone="success" className="tabular-nums">
          2xx: {formatInteger(metrics.status_2xx)}
        </Badge>
        <Badge tone="info" className="tabular-nums">
          3xx: {formatInteger(metrics.status_3xx)}
        </Badge>
        <Badge
          tone={metrics.status_4xx > 0 ? "warning" : "neutral"}
          className="tabular-nums"
        >
          4xx: {formatInteger(metrics.status_4xx)}
        </Badge>
        <Badge
          tone={metrics.status_5xx > 0 ? "danger" : "neutral"}
          className="tabular-nums"
        >
          5xx: {formatInteger(metrics.status_5xx)}
        </Badge>
      </div>

      {/* Uç bazlı gecikme tablosu */}
      {orderedEndpoints.length > 0 ? (
        <div className="overflow-x-auto border-t border-border-subtle pt-4">
          <table className="min-w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-border-subtle text-ink-muted">
                <th className="py-2 pr-3 font-medium">Uç şablonu</th>
                <th className="py-2 pr-3 text-right font-medium">İstek</th>
                <th className="py-2 pr-3 text-right font-medium">Pencere</th>
                <th className="py-2 pr-3 text-right font-medium">Ortalama</th>
                <th className="py-2 text-right font-medium">p95</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {orderedEndpoints.map((ep) => (
                <tr
                  key={`${ep.method}:${ep.route}`}
                  className="hover:bg-surface"
                >
                  <td className="py-2 pr-3 font-mono text-ink">
                    <span className="mr-1.5 rounded bg-surface-muted px-1.5 py-0.5 text-[10px] font-semibold text-ink-muted">
                      {ep.method}
                    </span>
                    {ep.route}
                  </td>
                  <td className="py-2 pr-3 text-right font-medium text-ink tabular-nums">
                    {formatInteger(ep.count)}
                  </td>
                  <td className="py-2 pr-3 text-right text-ink-muted tabular-nums">
                    {formatInteger(ep.window_count)}
                  </td>
                  <td className="py-2 pr-3 text-right text-ink tabular-nums">
                    {formatMilliseconds(ep.avg_ms)}
                  </td>
                  <td className="py-2 text-right font-medium text-ink tabular-nums">
                    {formatMilliseconds(ep.p95_ms)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="text-xs text-ink-muted">
          Henüz ölçülmüş uç isteği bulunmuyor (metrik ucu kendi çağrılarını
          saymaz).
        </p>
      )}
    </Card>
  );
}
