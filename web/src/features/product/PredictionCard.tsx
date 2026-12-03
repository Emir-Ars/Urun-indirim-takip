import { BrainCircuit, Lock, RefreshCw, ShieldAlert } from "lucide-react";

import { usePrediction } from "../../api";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  formatIstanbulDate,
  formatIstanbulTime,
  formatMoney,
  formatPredictionReasons,
  formatProbability,
} from "../../lib/format";

export interface PredictionCardProps {
  productKey: string;
  enabled?: boolean;
}

export function PredictionCard({
  productKey,
  enabled = true,
}: PredictionCardProps) {
  const prediction = usePrediction(productKey, { enabled });

  if (!enabled) {
    return null;
  }

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-0.5">
          <h2 className="flex items-center gap-2 text-base font-semibold tracking-tight text-ink">
            <BrainCircuit className="h-4 w-4 text-accent" aria-hidden="true" />
            <span>7 Günlük İndirim Tahmini</span>
          </h2>
          <p className="text-xs text-ink-muted">
            Bağımsız gölge mod tahmini — fiyat ekranını engellemeden ayrı
            yüklenir
          </p>
        </div>
        <Badge tone="neutral">R2 + Platt · Gölge Mod</Badge>
      </div>

      {prediction.isPending ? (
        <div aria-label="Tahmin durumu yükleniyor" className="space-y-2.5">
          <div className="h-5 w-48 animate-pulse rounded bg-surface-muted" />
          <div className="h-12 w-full animate-pulse rounded-xl bg-surface-muted" />
        </div>
      ) : prediction.isError ? (
        <div className="flex flex-col gap-3 rounded-xl border border-amber-200 bg-amber-50/70 p-4 sm:flex-row sm:items-center sm:justify-between dark:border-amber-900/70 dark:bg-amber-950/30">
          <div className="flex items-start gap-2.5">
            <ShieldAlert
              className="mt-0.5 h-4 w-4 shrink-0 text-amber-700 dark:text-amber-400"
              aria-hidden="true"
            />
            <div className="space-y-1 text-xs">
              <p className="font-semibold text-amber-900 dark:text-amber-200">
                Tahmin kaydı şu anda okunamıyor
              </p>
              <p className="text-amber-800 dark:text-amber-300">
                {prediction.error.message}
              </p>
              {prediction.error.requestId ? (
                <p className="font-mono text-[11px] text-amber-700/80 dark:text-amber-400/80">
                  İstek kimliği: {prediction.error.requestId}
                </p>
              ) : null}
            </div>
          </div>
          <button
            type="button"
            onClick={() => {
              void prediction.refetch();
            }}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-medium text-amber-900 hover:bg-amber-100 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Tekrar Dene</span>
          </button>
        </div>
      ) : prediction.data.state === "available" && prediction.data.forecast ? (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-xl border border-accent/30 bg-accent-soft/50 p-4">
              <p className="text-xs font-medium text-ink-muted">
                7 Gün İçinde İndirim Olasılığı
              </p>
              <p className="mt-1 tabular-nums text-3xl font-bold text-accent">
                {formatProbability(prediction.data.forecast.probability)}
              </p>
              <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-surface-muted">
                <div
                  className="h-full rounded-full bg-accent"
                  style={{
                    width: `${Math.round(prediction.data.forecast.probability * 100)}%`,
                  }}
                />
              </div>
            </div>

            <div className="rounded-xl border border-border-subtle bg-surface p-4">
              <p className="text-xs text-ink-muted">
                Referans 22:00 Fiyatı (
                {formatIstanbulDate(prediction.data.forecast.anchor_day)})
              </p>
              <p className="mt-1 tabular-nums text-lg font-semibold text-ink">
                {formatMoney(prediction.data.forecast.reference_price_kurus)}
              </p>
              <p className="mt-1 text-xs text-ink-muted tabular-nums">
                Kapsam: {prediction.data.forecast.listing_count} sayfa
              </p>
            </div>

            <div className="rounded-xl border border-border-subtle bg-surface p-4">
              <p className="text-xs text-ink-muted">Hedef Pencere</p>
              <p className="mt-1 tabular-nums text-sm font-semibold text-ink">
                {formatIstanbulDate(prediction.data.forecast.target_start)} –{" "}
                {formatIstanbulDate(prediction.data.forecast.target_end)}
              </p>
              <p className="mt-1 text-xs text-ink-muted tabular-nums">
                Model: {prediction.data.forecast.model_name} · Kayıt:{" "}
                {formatIstanbulTime(prediction.data.forecast.recorded_at, {
                  includeSeconds: false,
                })}
              </p>
            </div>
          </div>
        </div>
      ) : prediction.data.state === "closed" ? (
        <div className="rounded-xl border border-border-subtle bg-surface-muted/60 p-4">
          <div className="flex flex-wrap items-center gap-2">
            <Lock className="h-4 w-4 text-ink-muted" aria-hidden="true" />
            <span className="text-sm font-semibold text-ink">
              Gösterim Kapalı · 5 Ocak 2027 Kesin Değerlendirme Kapısı
            </span>
            <Badge tone="info">Dondurulmuş R2 + Platt</Badge>
          </div>
          <p className="mt-2 text-sm text-ink-muted">
            {formatPredictionReasons(prediction.data.reasons)}
          </p>
        </div>
      ) : (
        <div className="rounded-xl border border-border-subtle bg-surface-muted/60 p-4">
          <p className="text-sm font-semibold text-ink">
            {prediction.data.state === "insufficient_data"
              ? "Bu telefon için tahmin verisi yetersiz"
              : "Güncel günlük tahmin kaydı henüz hazır değil"}
          </p>
          <p className="mt-1.5 text-sm text-ink-muted">
            {formatPredictionReasons(prediction.data.reasons)}
          </p>
        </div>
      )}
    </Card>
  );
}
