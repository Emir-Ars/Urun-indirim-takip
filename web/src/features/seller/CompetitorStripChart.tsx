import { ArrowUpRight, ScatterChart } from "lucide-react";
import { useMemo } from "react";
import { Link } from "react-router";

import type { SellerPricingAdviceResponse } from "../../api/types";
import { EChart } from "../../components/charts/EChart";
import { Card } from "../../components/ui/Card";
import { formatInteger, formatMoney, formatPercent } from "../../lib/format";
import { useTheme } from "../../theme/theme";
import {
  buildCompetitorStripOption,
  collectReferenceLines,
  getSellerChartPalette,
  splitStripOffers,
} from "./sellerHelpers";

export function CompetitorStripChart({
  advice,
}: {
  advice: SellerPricingAdviceResponse;
}) {
  const { theme } = useTheme();
  const option = useMemo(
    () => buildCompetitorStripOption(advice, getSellerChartPalette(theme)),
    [advice, theme],
  );
  const offers = useMemo(() => splitStripOffers(advice), [advice]);
  const references = useMemo(() => collectReferenceLines(advice), [advice]);
  const summary = advice.market_summary;
  const productKey = advice.product.product_key;
  const hasOffers = offers.cleanOffers.length + offers.outlierOffers.length > 0;

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
            <ScatterChart className="h-4 w-4 text-accent" aria-hidden="true" />
            <span>Rakip Teklif Dağılımı</span>
          </h2>
          <p className="mt-0.5 text-xs text-ink-muted">
            Son turdaki fiyatlı teklifler · soluk elmaslar aşağı yönlü aykırı
            fiyatlardır
            {summary.platform ? ` · Platform: ${summary.platform}` : ""}
          </p>
        </div>
        <Link
          to={`/telefon/${productKey}`}
          className="inline-flex items-center gap-1 text-xs font-medium text-ink-muted transition-colors hover:text-accent"
        >
          <span>Telefon detayına git</span>
          <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Link>
      </div>

      {hasOffers ? (
        <EChart
          option={option}
          ariaLabel={`${productKey} rakip teklif dağılımı grafiği`}
          heightClass="h-64"
        />
      ) : (
        <p className="rounded-xl bg-surface-muted/60 px-4 py-8 text-center text-sm text-ink-muted">
          Son turda fiyatlı rakip teklifi bulunmuyor.
        </p>
      )}

      {references.length > 0 ? (
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-muted tabular-nums">
          {references.map((ref) => (
            <li key={ref.key}>
              {ref.label}:{" "}
              <span className="font-medium text-ink">
                {formatMoney(ref.priceKurus)}
              </span>
            </li>
          ))}
        </ul>
      ) : null}

      <dl className="grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg bg-surface-muted/60 px-3 py-2">
          <dt className="text-ink-muted">Temiz / aykırı teklif</dt>
          <dd className="tabular-nums font-semibold text-ink">
            {formatInteger(summary.clean_count)} temiz ·{" "}
            {formatInteger(summary.outlier_count)} aykırı
          </dd>
        </div>
        <div className="rounded-lg bg-surface-muted/60 px-3 py-2">
          <dt className="text-ink-muted">En ucuz · medyan temiz</dt>
          <dd className="tabular-nums font-semibold text-ink">
            {formatMoney(summary.p1_kurus)} · {formatMoney(summary.p_med_kurus)}
          </dd>
        </div>
        <div className="rounded-lg bg-surface-muted/60 px-3 py-2">
          <dt className="text-ink-muted">30g dip – tepe</dt>
          <dd className="tabular-nums font-semibold text-ink">
            {formatMoney(summary.low_30d_kurus)} –{" "}
            {formatMoney(summary.high_30d_kurus)}
          </dd>
          {summary.volatility_30d != null ? (
            <dd className="text-[11px] text-ink-muted tabular-nums">
              Günlük oynaklık {formatPercent(summary.volatility_30d)}
            </dd>
          ) : null}
        </div>
        <div className="rounded-lg bg-surface-muted/60 px-3 py-2">
          <dt className="text-ink-muted">10g platform dibi</dt>
          {summary.platform_low_10d.length > 0 ? (
            summary.platform_low_10d.map((low) => (
              <dd key={low.platform} className="tabular-nums text-ink">
                {low.platform_name}:{" "}
                <span className="font-semibold">
                  {formatMoney(low.low_10d_kurus)}
                </span>
              </dd>
            ))
          ) : (
            <dd className="text-ink-muted">Veri yok</dd>
          )}
        </div>
      </dl>
    </Card>
  );
}
