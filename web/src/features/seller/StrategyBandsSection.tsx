import { Calculator, Info, Scale, Star } from "lucide-react";
import type { ReactNode } from "react";

import type {
  SellerBandResponse,
  SellerBreakdownResponse,
  SellerBreakevenResponse,
  SellerEconomicsResponse,
  SellerPricingAdviceResponse,
} from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  EMPTY_VALUE,
  formatInteger,
  formatMoney,
  formatPercent,
} from "../../lib/format";
import {
  STRATEGY_DESCRIPTIONS,
  STRATEGY_LABELS,
  STRATEGY_ORDER,
} from "./sellerHelpers";

const BREAKDOWN_ROWS: ReadonlyArray<{
  key: keyof Omit<SellerBreakdownResponse, "raw_kurus">;
  label: string;
}> = [
  { key: "anchor_kurus", label: "Çapa fiyat" },
  { key: "scarcity_premium_kurus", label: "Kıtlık primi" },
  { key: "drop_risk_adjustment_kurus", label: "Düşüş riski düzeltmesi" },
  { key: "volatility_buffer_kurus", label: "Oynaklık tamponu" },
  { key: "gap_recovery_kurus", label: "Boşluk telafisi" },
  { key: "positioning_kurus", label: "Konumlandırma" },
];

function ratioPercent(value: number | null | undefined): string {
  return value == null
    ? EMPTY_VALUE
    : formatPercent(value * 100, { signed: false });
}

function Row({
  label,
  value,
  emphasis = false,
  tone,
}: {
  label: string;
  value: ReactNode;
  emphasis?: boolean;
  tone?: "positive" | "negative";
}) {
  const toneClass =
    tone === "positive"
      ? "text-positive-fg"
      : tone === "negative"
        ? "text-danger-fg"
        : "text-ink";
  return (
    <div className="flex items-baseline justify-between gap-3 text-xs">
      <dt className="text-ink-muted">{label}</dt>
      <dd
        className={`tabular-nums ${emphasis ? "font-semibold" : ""} ${toneClass}`}
      >
        {value}
      </dd>
    </div>
  );
}

function signTone(
  value: number | null | undefined,
): "positive" | "negative" | undefined {
  if (value == null || value === 0) return undefined;
  return value > 0 ? "positive" : "negative";
}

function BandCard({
  band,
  hasCost,
}: {
  band: SellerBandResponse;
  hasCost: boolean;
}) {
  const isRecommended = band.strategy === "balanced";
  const { economics, position, breakdown } = band;
  const label = STRATEGY_LABELS[band.strategy];

  return (
    <article
      aria-label={`${label} stratejisi`}
      className={`flex flex-col gap-3 rounded-xl border p-4 ${
        isRecommended
          ? "border-accent/60 bg-accent-soft/40 shadow-sm"
          : "border-border-subtle bg-surface"
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-ink">{label}</h3>
          <p className="text-[11px] text-ink-muted">
            {STRATEGY_DESCRIPTIONS[band.strategy]}
          </p>
        </div>
        {isRecommended ? (
          <Badge tone="success">
            <Star className="h-3 w-3" aria-hidden="true" />
            <span>Önerilen</span>
          </Badge>
        ) : null}
      </div>

      <div>
        <p
          className={`tabular-nums text-2xl font-semibold tracking-tight ${isRecommended ? "text-accent" : "text-ink"}`}
        >
          {formatMoney(band.recommended_price_kurus)}
        </p>
        {band.diff_vs_target_kurus != null ? (
          <p className="text-xs text-ink-muted tabular-nums">
            Hedef fiyata göre{" "}
            {formatMoney(band.diff_vs_target_kurus, { signed: true })}
          </p>
        ) : null}
      </div>

      <dl className="space-y-1.5">
        <Row
          label="Piyasa sırası"
          value={`${formatInteger(position.rank)}. / ${formatInteger(position.total_active_competitors)} rakip`}
        />
        <Row
          label="Bizden ucuz rakip"
          value={formatInteger(position.cheaper_count)}
        />
        <Row
          label="En ucuza fark"
          value={
            position.diff_vs_min_kurus == null
              ? EMPTY_VALUE
              : `${formatMoney(position.diff_vs_min_kurus, { signed: true })}${
                  position.diff_vs_min_pct != null
                    ? ` (${formatPercent(position.diff_vs_min_pct * 100, { signed: true })})`
                    : ""
                }`
          }
        />
        <Row
          label="Net hakediş"
          value={formatMoney(economics.net_payout_kurus)}
          emphasis
        />
        {hasCost ? (
          <>
            <Row
              label="Net kâr (KDV hariç)"
              value={formatMoney(economics.net_profit_ex_vat_kurus, {
                signed: true,
              })}
              tone={signTone(economics.net_profit_ex_vat_kurus)}
              emphasis
            />
            <Row
              label="Net marj"
              value={ratioPercent(economics.net_margin_pct)}
              tone={signTone(economics.net_margin_pct)}
            />
            <Row
              label="Nakit fazlası"
              value={formatMoney(economics.cash_surplus_kurus, {
                signed: true,
              })}
              tone={signTone(economics.cash_surplus_kurus)}
            />
          </>
        ) : null}
      </dl>
      {!hasCost ? (
        <p className="text-[11px] text-ink-muted">
          Kâr ve marj için alış maliyetini girin.
        </p>
      ) : null}

      <p className="text-xs text-ink">{band.rationale}</p>

      <details className="group rounded-lg bg-surface-muted/60 px-3 py-2">
        <summary className="cursor-pointer text-xs font-medium text-ink-muted">
          Katkı kırılımı
        </summary>
        <dl className="mt-2 space-y-1">
          {BREAKDOWN_ROWS.map((row) => (
            <Row
              key={row.key}
              label={row.label}
              value={
                row.key === "anchor_kurus"
                  ? formatMoney(breakdown[row.key])
                  : formatMoney(breakdown[row.key], { signed: true })
              }
            />
          ))}
          <Row
            label="Ham fiyat (yuvarlama öncesi)"
            value={formatMoney(breakdown.raw_kurus)}
            emphasis
          />
        </dl>
      </details>
    </article>
  );
}

function EconomicsSummary({
  economics,
}: {
  economics: SellerEconomicsResponse;
}) {
  return (
    <dl className="space-y-1.5">
      <Row
        label="Hedef fiyat"
        value={formatMoney(economics.price_kurus)}
        emphasis
      />
      <Row label="Komisyon" value={formatMoney(-economics.commission_kurus)} />
      <Row label="Kargo" value={formatMoney(-economics.shipping_kurus)} />
      <Row
        label="Hizmet bedeli"
        value={formatMoney(-economics.service_fee_kurus)}
      />
      <Row
        label="%1 stopaj"
        value={formatMoney(-economics.withholding_kurus)}
      />
      <Row
        label="Net hakediş"
        value={formatMoney(economics.net_payout_kurus)}
        emphasis
      />
      <Row
        label="Net kâr (KDV hariç)"
        value={formatMoney(economics.net_profit_ex_vat_kurus, {
          signed: true,
        })}
        tone={signTone(economics.net_profit_ex_vat_kurus)}
      />
      <Row
        label="Net marj"
        value={ratioPercent(economics.net_margin_pct)}
        tone={signTone(economics.net_margin_pct)}
      />
      <Row
        label="Nakit fazlası"
        value={formatMoney(economics.cash_surplus_kurus, { signed: true })}
        tone={signTone(economics.cash_surplus_kurus)}
      />
    </dl>
  );
}

export function BreakevenSummary({
  breakeven,
}: {
  breakeven: SellerBreakevenResponse;
}) {
  const hasFloors =
    breakeven.floor_econ_kurus != null || breakeven.floor_cash_kurus != null;
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="space-y-3 rounded-xl border border-border-subtle bg-surface p-4">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-ink">
          <Scale className="h-4 w-4 text-accent" aria-hidden="true" />
          <span>Çift Başabaş</span>
        </h3>
        {hasFloors ? (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <p className="text-xs text-ink-muted">Ekonomik Başabaş</p>
              <p className="tabular-nums text-lg font-semibold text-ink">
                {formatMoney(breakeven.floor_econ_kurus)}
              </p>
              <p className="text-[11px] text-ink-muted">
                KDV ve iade riski dahil, kâr sıfır
              </p>
            </div>
            <div>
              <p className="text-xs text-ink-muted">
                Nakit Taban (%1 stopajlı)
              </p>
              <p className="tabular-nums text-lg font-semibold text-danger-fg">
                {formatMoney(breakeven.floor_cash_kurus)}
              </p>
              <p className="text-[11px] text-ink-muted">
                Hakediş maliyeti karşılar; öneriler bunun altına inmez
              </p>
            </div>
          </div>
        ) : (
          <p className="flex items-start gap-2 text-xs text-ink-muted">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              KDV dahil alış maliyeti girilmediği için ekonomik başabaş ve nakit
              taban hesaplanmadı.
            </span>
          </p>
        )}
      </div>

      <div className="space-y-3 rounded-xl border border-border-subtle bg-surface p-4">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-ink">
          <Calculator className="h-4 w-4 text-accent" aria-hidden="true" />
          <span>Hedef Fiyat Ekonomisi</span>
        </h3>
        {breakeven.target_economics ? (
          <EconomicsSummary economics={breakeven.target_economics} />
        ) : (
          <p className="text-xs text-ink-muted">
            Hedef satış fiyatı girildiğinde komisyon, kargo, hizmet bedeli,
            stopaj ve net kâr burada özetlenir.
          </p>
        )}
      </div>
    </div>
  );
}

export function StrategyBandsSection({
  advice,
}: {
  advice: SellerPricingAdviceResponse;
}) {
  const hasCost =
    advice.breakeven.floor_cash_kurus != null ||
    advice.breakeven.floor_econ_kurus != null;

  return (
    <Card className="space-y-4">
      <div>
        <h2 className="text-lg font-medium tracking-tight text-ink">
          Strateji Bantları
        </h2>
        <p className="mt-0.5 text-xs text-ink-muted">
          Üç fiyat bandı sonu *99 TL ile biter ve nakit tabanın altına inmez.
        </p>
      </div>

      {advice.bands ? (
        <div className="grid gap-4 lg:grid-cols-3">
          {STRATEGY_ORDER.map((strategy) => {
            const band = advice.bands?.[strategy];
            return band ? (
              <BandCard key={strategy} band={band} hasCost={hasCost} />
            ) : null;
          })}
        </div>
      ) : (
        <p className="rounded-xl bg-surface-muted/60 px-4 py-8 text-center text-sm text-ink-muted">
          Bu telefon için rakip teklifi ve fiyat geçmişi bulunmadığından fiyat
          bandı üretilemedi. Hedef fiyat girerseniz ekonomisi aşağıda
          hesaplanır.
        </p>
      )}

      <BreakevenSummary breakeven={advice.breakeven} />
    </Card>
  );
}
