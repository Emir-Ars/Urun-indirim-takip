import { BrainCircuit, Eye, Lock, RefreshCw, ShieldAlert } from "lucide-react";

import {
  usePrediction,
  useShadowPreview,
  type PredictionResponse,
  type ShadowPreviewForecastResponse,
} from "../../api";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  formatIstanbulDate,
  formatIstanbulTime,
  formatMoney,
  formatPredictionReasons,
  formatProbability,
  formatProbabilityPoints,
} from "../../lib/format";

const SHADOW_PREVIEW_LABEL = "Gölge Mod · Ön İzleme";
const SHADOW_PREVIEW_NOTE =
  "Resmî gösterim onayı 5 Ocak 2027 kesin değerlendirmesine kadar kapalıdır; aşağıda dondurulmuş R2 + Platt modelinin kayıtlı son gölge tahmini ön izleme olarak sunulur.";

function probabilityWidth(probability: number): string {
  return `${Math.min(100, Math.max(0, Math.round(probability * 100)))}%`;
}

export interface PredictionCardProps {
  productKey: string;
  enabled?: boolean;
}

export function PredictionCard({
  productKey,
  enabled = true,
}: PredictionCardProps) {
  const prediction = usePrediction(productKey, { enabled });
  // Ön izleme yalnız resmî gösterim kapalıyken istenir; resmî tahmin açıkken
  // ek ağ isteği atılmaz.
  const shadowPreview = useShadowPreview(productKey, {
    enabled: enabled && prediction.data?.state === "closed",
  });

  if (!enabled) {
    return null;
  }

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-0.5">
          <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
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
              className="mt-0.5 h-4 w-4 shrink-0 text-warning-fg"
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
        shadowPreview.isPending ? (
          <div aria-label="Gölge ön izleme yükleniyor" className="space-y-2.5">
            <div className="h-5 w-40 animate-pulse rounded bg-surface-muted" />
            <div className="h-12 w-full animate-pulse rounded-xl bg-surface-muted" />
          </div>
        ) : shadowPreview.isError ? (
          <ClosedNotice reasons={prediction.data.reasons} />
        ) : shadowPreview.data.state === "preview" &&
          shadowPreview.data.forecast ? (
          <ShadowPreview forecast={shadowPreview.data.forecast} />
        ) : shadowPreview.data.state === "insufficient_data" ? (
          <div className="space-y-2 rounded-xl border border-border-subtle bg-surface-muted/60 p-4">
            <ShadowPreviewBadge />
            <p className="text-sm font-semibold text-ink">
              Bu telefon gölge ön izlemeye dahil edilmedi
            </p>
            <p className="text-sm text-ink-muted">
              {formatPredictionReasons(shadowPreview.data.reasons)}
            </p>
          </div>
        ) : (
          <ClosedNotice reasons={prediction.data.reasons} />
        )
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

function ClosedNotice({ reasons }: { reasons: PredictionResponse["reasons"] }) {
  return (
    <div className="rounded-xl border border-border-subtle bg-surface-muted/60 p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Lock className="h-4 w-4 text-ink-muted" aria-hidden="true" />
        <span className="text-sm font-semibold text-ink">
          Gösterim Kapalı · 5 Ocak 2027 Kesin Değerlendirme Kapısı
        </span>
        <Badge tone="info">Dondurulmuş R2 + Platt</Badge>
      </div>
      <p className="mt-2 text-sm text-ink-muted">
        {formatPredictionReasons(reasons)}
      </p>
    </div>
  );
}

function ShadowPreviewBadge() {
  return (
    <Badge tone="warning">
      <Eye className="h-3.5 w-3.5" aria-hidden="true" />
      <span>{SHADOW_PREVIEW_LABEL}</span>
    </Badge>
  );
}

function ShadowPreview({
  forecast,
}: {
  forecast: ShadowPreviewForecastResponse;
}) {
  return (
    <div className="space-y-4">
      <div className="space-y-2 rounded-xl border border-warning/30 bg-warning/5 p-3">
        <ShadowPreviewBadge />
        <p className="text-xs text-ink-muted">{SHADOW_PREVIEW_NOTE}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-border-subtle bg-surface p-4">
          <p className="text-xs font-medium text-ink-muted">
            7 Gün İçinde En Az %5 Düşüş Olasılığı
          </p>
          <p className="mt-1 tabular-nums text-3xl font-bold text-ink">
            {formatProbability(forecast.probability)}
          </p>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-surface-muted">
            <div
              className="h-full rounded-full bg-ink-muted"
              style={{ width: probabilityWidth(forecast.probability) }}
            />
          </div>
          <p className="mt-2 text-xs text-ink-muted tabular-nums">
            Sabit oran R0: {formatProbability(forecast.baseline_probability)} ·
            Fark: {formatProbabilityPoints(forecast.baseline_diff)}
          </p>
        </div>

        <div className="rounded-xl border border-border-subtle bg-surface p-4">
          <p className="text-xs text-ink-muted">
            Referans 22:00 Fiyatı ({formatIstanbulDate(forecast.anchor_day)})
          </p>
          <p className="mt-1 tabular-nums text-lg font-semibold text-ink">
            {formatMoney(forecast.reference_price_kurus)}
          </p>
          <p className="mt-1 text-xs text-ink-muted tabular-nums">
            Kapsam: {forecast.listing_count} sayfa
          </p>
        </div>

        <div className="rounded-xl border border-border-subtle bg-surface p-4">
          <p className="text-xs text-ink-muted">Hedef 7 Gün Penceresi</p>
          <p className="mt-1 tabular-nums text-sm font-semibold text-ink">
            {formatIstanbulDate(forecast.target_start)} –{" "}
            {formatIstanbulDate(forecast.target_end)}
          </p>
          <p className="mt-1 text-xs text-ink-muted tabular-nums">
            Model: {forecast.model_name} · Kayıt:{" "}
            {formatIstanbulTime(forecast.recorded_at, {
              includeSeconds: false,
            })}
          </p>
        </div>
      </div>
    </div>
  );
}
