import type { UseQueryResult } from "@tanstack/react-query";
import { Activity, Clock, Database } from "lucide-react";

import type {
  ApiError,
  HealthResponse,
  LivenessResponse,
  StatusResponse,
} from "../../api";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  formatInteger,
  formatIstanbulTime,
  formatRelativeTime,
  RUN_STATUS_LABELS,
  TRIGGER_LABELS,
} from "../../lib/format";

export interface HealthStatusCardsProps {
  livezQuery: UseQueryResult<LivenessResponse, ApiError>;
  healthQuery: UseQueryResult<HealthResponse, ApiError>;
  statusQuery: UseQueryResult<StatusResponse, ApiError>;
}

export function HealthStatusCards({
  livezQuery,
  healthQuery,
  statusQuery,
}: HealthStatusCardsProps) {
  const livezOk = livezQuery.data?.alive === true;
  const healthOk = healthQuery.data?.ready === true;
  const status = statusQuery.data;

  return (
    <section
      aria-label="Canlı servis ve toplama durumu"
      className="grid grid-cols-1 gap-4 md:grid-cols-3"
    >
      {/* /livez */}
      <Card className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-ink">
            <Activity className="h-4 w-4 text-accent" aria-hidden="true" />
            <span>API Süreci (/livez)</span>
          </div>
          {livezQuery.isLoading ? (
            <Badge tone="neutral">Kontrol ediliyor</Badge>
          ) : livezOk ? (
            <Badge tone="success">Ayakta</Badge>
          ) : (
            <Badge tone="danger">Erişilemiyor</Badge>
          )}
        </div>
        <p className="text-xs text-ink-muted">
          {livezQuery.isLoading
            ? "FastAPI süreci yanıtı bekleniyor…"
            : livezOk
              ? "FastAPI süreci veritabanına gitmeden canlılık yanıtı döndürüyor."
              : (livezQuery.error?.message ?? "API sürecine erişilemiyor.")}
        </p>
      </Card>

      {/* /health */}
      <Card className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-ink">
            <Database className="h-4 w-4 text-accent" aria-hidden="true" />
            <span>Veritabanı Hazırlığı (/health)</span>
          </div>
          {healthQuery.isLoading ? (
            <Badge tone="neutral">Kontrol ediliyor</Badge>
          ) : healthOk ? (
            <Badge tone="success">Hazır</Badge>
          ) : (
            <Badge tone="danger">Hazır değil</Badge>
          )}
        </div>
        <p className="text-xs text-ink-muted">
          {healthQuery.isLoading
            ? "PostgreSQL bağlantısı, okuma rolü ve şema kontrol ediliyor…"
            : healthOk
              ? "PostgreSQL bağlantısı, salt okunur rol ve şema API okumalarına hazır."
              : (healthQuery.error?.message ??
                "Veritabanı hazırlık denetimi başarısız.")}
        </p>
        {healthQuery.error?.requestId && (
          <p className="font-mono text-[11px] text-ink-muted">
            İstek: {healthQuery.error.requestId}
          </p>
        )}
      </Card>

      {/* /api/v1/status */}
      <Card className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-ink">
            <Clock className="h-4 w-4 text-accent" aria-hidden="true" />
            <span>Toplama Turu (/api/v1/status)</span>
          </div>
          {statusQuery.isLoading ? (
            <Badge tone="neutral">Yükleniyor</Badge>
          ) : statusQuery.isError ? (
            <Badge tone="danger">Hata</Badge>
          ) : status?.running ? (
            <Badge tone="info">Tur çalışıyor</Badge>
          ) : status?.completed ? (
            <Badge tone="success">Boşta</Badge>
          ) : (
            <Badge tone="warning">Tur kaydı yok</Badge>
          )}
        </div>

        {statusQuery.isError ? (
          <p className="text-xs text-ink-muted">{statusQuery.error.message}</p>
        ) : status?.running ? (
          <div className="space-y-1 text-xs">
            <p className="font-medium text-ink tabular-nums">
              Tur #{status.running.run_id} (
              {TRIGGER_LABELS[status.running.trigger]}) ·{" "}
              {formatInteger(status.running.planned_count)} sayfa
            </p>
            <p className="text-ink-muted">
              Başlangıç: {formatIstanbulTime(status.running.started_at)}
            </p>
          </div>
        ) : status?.completed ? (
          <div className="space-y-1 text-xs">
            <p className="font-medium text-ink tabular-nums">
              Son tur #{status.completed.run_id} ·{" "}
              {RUN_STATUS_LABELS[status.completed.status]} (
              {TRIGGER_LABELS[status.completed.trigger]})
            </p>
            <p className="text-ink-muted">
              Bitiş:{" "}
              {formatIstanbulTime(
                status.completed.finished_at ?? status.completed.started_at,
                { includeSeconds: false },
              )}{" "}
              (
              {formatRelativeTime(
                status.completed.finished_at ?? status.completed.started_at,
              )}
              )
            </p>
          </div>
        ) : (
          <p className="text-xs text-ink-muted">
            Henüz tamamlanmış veya süren toplama turu bulunmuyor.
          </p>
        )}
      </Card>
    </section>
  );
}
