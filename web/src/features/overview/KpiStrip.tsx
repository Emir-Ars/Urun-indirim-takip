import { Activity, AlertTriangle, Award, Smartphone } from "lucide-react";

import type { OverviewResponse } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  formatInteger,
  formatIstanbulTime,
  formatPercent,
  formatRelativeTime,
  RUN_STATUS_LABELS,
} from "../../lib/format";

export interface KpiStripProps {
  overview: OverviewResponse | undefined;
  isPending: boolean;
}

function KpiSkeleton() {
  return (
    <div
      aria-label="Özet göstergeler yükleniyor"
      className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
    >
      {Array.from({ length: 4 }, (_, index) => (
        <Card key={index} className="space-y-3">
          <div className="h-4 w-28 animate-pulse rounded bg-surface-muted" />
          <div className="h-8 w-20 animate-pulse rounded bg-surface-muted" />
          <div className="h-3 w-full animate-pulse rounded bg-surface-muted" />
        </Card>
      ))}
    </div>
  );
}

export function KpiStrip({ overview, isPending }: KpiStripProps) {
  if (isPending || !overview) {
    return <KpiSkeleton />;
  }

  const { counts, platform_leaders: leaders, last_run: lastRun } = overview;
  const totalLeaders = leaders.reduce((sum, item) => sum + item.products, 0);
  const attentionCount = counts.unverified + counts.stale + counts.no_history;

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Card className="flex flex-col justify-between gap-3">
        <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
          <span>Etkin Telefonlar</span>
          <Smartphone className="h-4 w-4 text-accent" aria-hidden="true" />
        </div>
        <div className="tabular-nums text-3xl font-semibold tracking-tight text-ink">
          {formatInteger(counts.total)}
        </div>
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <Badge tone="success" className="tabular-nums">
            {formatInteger(counts.offer)} teklifli
          </Badge>
          <Badge tone="warning" className="tabular-nums">
            {formatInteger(counts.sold_out)} tükendi
          </Badge>
        </div>
      </Card>

      <Card className="flex flex-col justify-between gap-3">
        <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
          <span>Veri Sağlığı & Tazelik</span>
          <AlertTriangle
            className={`h-4 w-4 ${attentionCount > 0 ? "text-amber-500" : "text-emerald-500"}`}
            aria-hidden="true"
          />
        </div>
        <div className="tabular-nums text-3xl font-semibold tracking-tight text-ink">
          {formatInteger(attentionCount)}
        </div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-muted tabular-nums">
          <span>Doğrulanamadı: {formatInteger(counts.unverified)}</span>
          <span>Bayat (&gt;18 sa): {formatInteger(counts.stale)}</span>
          {counts.no_history > 0 ? (
            <span>Tur yok: {formatInteger(counts.no_history)}</span>
          ) : null}
        </div>
      </Card>

      <Card className="flex flex-col justify-between gap-3">
        <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
          <span>En Ucuz Fiyat Liderliği</span>
          <Award className="h-4 w-4 text-accent" aria-hidden="true" />
        </div>
        {totalLeaders > 0 ? (
          <>
            <div className="space-y-1.5">
              {leaders.map((leader) => {
                const share = (leader.products / totalLeaders) * 100;
                const barClass =
                  leader.platform === "trendyol"
                    ? "bg-orange-500 dark:bg-orange-400"
                    : leader.platform === "hepsiburada"
                      ? "bg-sky-500 dark:bg-sky-400"
                      : "bg-accent";
                return (
                  <div key={leader.platform} className="space-y-1">
                    <div className="flex items-center justify-between text-xs tabular-nums">
                      <span className="font-medium text-ink">
                        {leader.platform_name}
                      </span>
                      <span className="text-ink-muted">
                        {formatInteger(leader.products)} ({formatPercent(share)}
                        )
                      </span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface-muted">
                      <div
                        className={`h-full rounded-full ${barClass}`}
                        style={{ width: `${Math.max(4, Math.round(share))}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        ) : (
          <p className="text-sm text-ink-muted">
            Aktif teklif bulunmadığı için liderlik hesaplanamadı.
          </p>
        )}
      </Card>

      <Card className="flex flex-col justify-between gap-3">
        <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
          <span>Son Toplama Turu</span>
          <Activity className="h-4 w-4 text-accent" aria-hidden="true" />
        </div>
        {lastRun ? (
          <>
            <div className="flex items-center gap-2">
              <span className="tabular-nums text-lg font-semibold text-ink">
                #{lastRun.run_id}
              </span>
              <Badge
                tone={
                  lastRun.status === "completed"
                    ? "success"
                    : lastRun.status === "running"
                      ? "info"
                      : "warning"
                }
              >
                {RUN_STATUS_LABELS[lastRun.status]}
              </Badge>
            </div>
            <div className="space-y-0.5 text-xs text-ink-muted tabular-nums">
              <p title={formatIstanbulTime(lastRun.started_at)}>
                {formatRelativeTime(lastRun.finished_at ?? lastRun.started_at)}{" "}
                ·{" "}
                {formatIstanbulTime(lastRun.finished_at ?? lastRun.started_at, {
                  includeSeconds: false,
                })}
              </p>
              <p>
                {formatInteger(lastRun.offer_count)} teklif ·{" "}
                {formatInteger(lastRun.sold_out_count)} tükendi ·{" "}
                {formatInteger(lastRun.error_count)} hata
              </p>
            </div>
          </>
        ) : (
          <p className="text-sm text-ink-muted">Henüz tamamlanmış tur yok.</p>
        )}
      </Card>
    </div>
  );
}
