import { AlertTriangle, Eye, Gauge, ShieldCheck } from "lucide-react";

import type {
  SellerConfidenceResponse,
  SellerRiskSignalResponse,
  SellerWarningResponse,
} from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  formatIstanbulDate,
  formatInteger,
  formatProbability,
  formatProbabilityPoints,
} from "../../lib/format";
import {
  CONFIDENCE_LABELS,
  CONFIDENCE_TONES,
  formatShadowReasons,
  SEVERITY_LABELS,
  SEVERITY_TONES,
  WARNING_LABELS,
} from "./sellerHelpers";

export const SHADOW_PREVIEW_LABEL = "Gölge Mod · Ön İzleme";
const SHADOW_NOTE =
  "Bu olasılık resmî onaylı bir tahmin değildir; 5 Ocak 2027 kesin değerlendirmesine kadar dondurulmuş modelin gölge kaydı ön izleme olarak gösterilir.";

const CONFIDENCE_PARTS: ReadonlyArray<{
  key: keyof Pick<
    SellerConfidenceResponse,
    "c_n" | "c_fresh" | "c_disp" | "c_plat" | "c_hist"
  >;
  label: string;
}> = [
  { key: "c_n", label: "Teklif sayısı" },
  { key: "c_fresh", label: "Veri tazeliği" },
  { key: "c_disp", label: "Fiyat tutarlılığı" },
  { key: "c_plat", label: "Platform çeşitliliği" },
  { key: "c_hist", label: "Geçmiş uzunluğu" },
];

const SEVERITY_ORDER = { critical: 0, warning: 1, info: 2 } as const;

function clampPercent(value: number): number {
  return Math.min(100, Math.max(0, Math.round(value * 100)));
}

function NaturalFrequencyDots({ outOf10 }: { outOf10: number }) {
  const filled = Math.min(10, Math.max(0, outOf10));
  return (
    <div
      role="img"
      aria-label={`10 benzer durumun ${filled} tanesinde düşüş`}
      className="flex flex-wrap gap-1.5"
    >
      {Array.from({ length: 10 }, (_, index) => (
        <span
          key={index}
          aria-hidden="true"
          className={`h-4 w-4 rounded-full border ${
            index < filled
              ? "border-warning bg-warning"
              : "border-border-subtle bg-track"
          }`}
        />
      ))}
    </div>
  );
}

export function RiskSignalCard({ risk }: { risk: SellerRiskSignalResponse }) {
  return (
    <Card className="space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
          <Gauge className="h-4 w-4 text-accent" aria-hidden="true" />
          <span>7 Günlük Düşüş Riski</span>
        </h2>
        <Badge tone="warning">
          <Eye className="h-3.5 w-3.5" aria-hidden="true" />
          <span>{SHADOW_PREVIEW_LABEL}</span>
        </Badge>
      </div>
      <p className="text-[11px] text-ink-muted">{SHADOW_NOTE}</p>

      {risk.state === "preview" && risk.probability != null ? (
        <div className="space-y-3">
          {risk.natural_frequency_out_of_10 != null ? (
            <div className="space-y-2">
              <p className="tabular-nums text-2xl font-semibold text-ink">
                {formatInteger(risk.natural_frequency_out_of_10)}/10
              </p>
              <NaturalFrequencyDots
                outOf10={risk.natural_frequency_out_of_10}
              />
            </div>
          ) : null}
          {risk.natural_frequency_text ? (
            <p className="text-sm text-ink">{risk.natural_frequency_text}</p>
          ) : null}
          <dl className="grid gap-2 text-xs sm:grid-cols-3">
            <div>
              <dt className="text-ink-muted">Olasılık</dt>
              <dd className="tabular-nums font-semibold text-ink">
                {formatProbability(risk.probability)}
              </dd>
            </div>
            <div>
              <dt className="text-ink-muted">Taban orana fark</dt>
              <dd className="tabular-nums font-semibold text-ink">
                {formatProbabilityPoints(risk.baseline_diff)}
              </dd>
              {risk.baseline_probability != null ? (
                <dd className="text-[11px] text-ink-muted tabular-nums">
                  Taban: {formatProbability(risk.baseline_probability)}
                </dd>
              ) : null}
            </div>
            <div>
              <dt className="text-ink-muted">Pencere</dt>
              <dd className="tabular-nums text-ink">
                {formatIstanbulDate(risk.target_start)} –{" "}
                {formatIstanbulDate(risk.target_end)}
              </dd>
              <dd className="text-[11px] text-ink-muted tabular-nums">
                Başlangıç günü: {formatIstanbulDate(risk.anchor_day)}
              </dd>
            </div>
          </dl>
        </div>
      ) : (
        <div className="space-y-1 rounded-xl bg-surface-muted/60 p-3">
          <p className="text-sm font-semibold text-ink">
            {risk.state === "insufficient_data"
              ? "Bu telefon için gölge risk verisi yetersiz"
              : "Gölge risk sinyali şu anda gösterilemiyor"}
          </p>
          <p className="text-xs text-ink-muted">
            {risk.reasons.length > 0
              ? formatShadowReasons(risk.reasons)
              : "Fiyat önerisi düşüş sinyali olmadan hesaplandı."}
          </p>
        </div>
      )}
    </Card>
  );
}

export function ConfidenceCard({
  confidence,
}: {
  confidence: SellerConfidenceResponse;
}) {
  return (
    <Card className="space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
          <ShieldCheck className="h-4 w-4 text-accent" aria-hidden="true" />
          <span>Güven Skoru</span>
        </h2>
        <Badge tone={CONFIDENCE_TONES[confidence.level]}>
          {CONFIDENCE_LABELS[confidence.level]}
        </Badge>
      </div>
      <p className="tabular-nums text-3xl font-semibold tracking-tight text-ink">
        {formatInteger(confidence.score)}
        <span className="text-base font-normal text-ink-muted">/100</span>
      </p>
      <dl className="space-y-2">
        {CONFIDENCE_PARTS.map((part) => {
          const width = clampPercent(confidence[part.key]);
          return (
            <div key={part.key} className="space-y-1">
              <div className="flex items-center justify-between text-xs">
                <dt className="text-ink-muted">{part.label}</dt>
                <dd className="tabular-nums text-ink">{width}/100</dd>
              </div>
              <div
                aria-hidden="true"
                className="h-1.5 w-full overflow-hidden rounded-full bg-track"
              >
                <div
                  className="h-full rounded-full bg-accent"
                  style={{ width: `${Math.max(2, width)}%` }}
                />
              </div>
            </div>
          );
        })}
      </dl>
    </Card>
  );
}

export function WarningsPanel({
  warnings,
}: {
  warnings: readonly SellerWarningResponse[];
}) {
  const ordered = [...warnings].sort(
    (a, b) => SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity],
  );
  return (
    <Card className="space-y-3">
      <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
        <AlertTriangle className="h-4 w-4 text-warning" aria-hidden="true" />
        <span>Uyarılar</span>
      </h2>
      {ordered.length === 0 ? (
        <p className="text-sm text-ink-muted">Bu fiyat ayarı için uyarı yok.</p>
      ) : (
        <ul className="space-y-2">
          {ordered.map((warning) => (
            <li
              key={warning.code}
              className="flex flex-col gap-1 rounded-lg border border-border-subtle bg-surface px-3 py-2 sm:flex-row sm:items-start sm:gap-3"
            >
              <Badge
                tone={SEVERITY_TONES[warning.severity]}
                className="shrink-0 self-start"
              >
                {SEVERITY_LABELS[warning.severity]}
              </Badge>
              <div className="space-y-0.5">
                <p className="text-sm font-medium text-ink">
                  {WARNING_LABELS[warning.code] ?? warning.code}
                </p>
                <p className="text-xs text-ink-muted">{warning.message}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

export interface RiskAndConfidenceCardProps {
  risk: SellerRiskSignalResponse;
  confidence: SellerConfidenceResponse;
  warnings: readonly SellerWarningResponse[];
}

export function RiskAndConfidenceCard({
  risk,
  confidence,
  warnings,
}: RiskAndConfidenceCardProps) {
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <div className="lg:col-span-5">
        <RiskSignalCard risk={risk} />
      </div>
      <div className="lg:col-span-3">
        <ConfidenceCard confidence={confidence} />
      </div>
      <div className="lg:col-span-4">
        <WarningsPanel warnings={warnings} />
      </div>
    </div>
  );
}
