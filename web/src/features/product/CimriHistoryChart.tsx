import type { EChartsCoreOption } from "echarts/core";
import { Download, History, Info } from "lucide-react";
import { useMemo } from "react";

import type { MarketResponse } from "../../api/types";
import { EChart } from "../../components/charts/EChart";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { buildMarketCsv, downloadCsv } from "../../lib/csv";
import {
  formatInteger,
  formatIstanbulDate,
  formatMoney,
} from "../../lib/format";
import { useTheme } from "../../theme/theme";
import { buildCimriSeries } from "./chartSeries";

const CIMRI_DAY_OPTIONS: ReadonlyArray<{
  days: number;
  label: string;
}> = [
  { days: 30, label: "30g" },
  { days: 90, label: "90g" },
  { days: 180, label: "180g" },
  { days: 366, label: "366g" },
];

export interface CimriHistoryChartProps {
  productKey: string;
  cimriHistory: readonly MarketResponse[];
  days: number;
  isFetching: boolean;
  onChangeDays: (days: number) => void;
}

function extractTimeValue(item: unknown): number | null {
  if (typeof item !== "object" || item === null || !("value" in item)) {
    return null;
  }
  const value = item.value;
  if (Array.isArray(value) && typeof value[0] === "number") {
    return value[0];
  }
  return null;
}

export function CimriHistoryChart({
  productKey,
  cimriHistory,
  days,
  isFetching,
  onChangeDays,
}: CimriHistoryChartProps) {
  const { theme } = useTheme();
  const series = useMemo(() => buildCimriSeries(cimriHistory), [cimriHistory]);

  const option: EChartsCoreOption = useMemo(() => {
    const isDark = theme === "dark";
    const textColor = isDark ? "#a19e95" : "#66625b";
    const gridColor = isDark ? "#2e2d2a" : "#e2ddd3";
    const lineColor = isDark ? "#38bdf8" : "#0284c7";
    const tooltipBg = isDark ? "#1d1d1b" : "#ffffff";
    const tooltipBorder = isDark ? "#2e2d2a" : "#e2ddd3";
    const tooltipText = isDark ? "#f5f2eb" : "#1c1b19";

    return {
      animation: false,
      grid: { top: 24, right: 20, bottom: 64, left: 76 },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "cross" },
        backgroundColor: tooltipBg,
        borderColor: tooltipBorder,
        textStyle: { color: tooltipText, fontSize: 12 },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [params];
          let matched: MarketResponse | undefined;
          for (const entry of list) {
            const ts = extractTimeValue(entry);
            if (ts != null) {
              matched = series.metaByTime.get(ts);
              if (matched) break;
            }
          }
          if (!matched) {
            return "";
          }
          return [
            `<strong>${formatIstanbulDate(matched.day)}</strong>`,
            `Cimri piyasa fiyatı: <strong>${formatMoney(matched.price_kurus)}</strong>`,
            `Kaynak: Cimri (#${matched.source_product_id})`,
          ].join("<br/>");
        },
      },
      xAxis: {
        type: "time",
        axisLine: { lineStyle: { color: gridColor } },
        axisLabel: {
          color: textColor,
          fontSize: 11,
          formatter: (val: number) => formatIstanbulDate(new Date(val)),
        },
      },
      yAxis: {
        type: "value",
        scale: true,
        splitLine: { lineStyle: { color: gridColor } },
        axisLabel: {
          color: textColor,
          fontSize: 11,
          formatter: (val: number) => `${formatInteger(Math.round(val))} TL`,
        },
      },
      dataZoom: [
        { type: "inside", filterMode: "none" },
        {
          type: "slider",
          height: 22,
          bottom: 8,
          borderColor: gridColor,
          textStyle: { color: textColor, fontSize: 10 },
        },
      ],
      series: [
        {
          name: "Cimri günlük fiyat",
          type: "line",
          showSymbol: series.priceCount <= 35,
          symbolSize: 5,
          connectNulls: false,
          smooth: false,
          lineStyle: { color: lineColor, width: 2 },
          itemStyle: { color: lineColor },
          data: series.lineData,
        },
      ],
    };
  }, [series, theme]);

  function handleExportCsv() {
    if (cimriHistory.length === 0) {
      return;
    }
    downloadCsv(
      `${productKey}_cimri_gecmisi_${days}g.csv`,
      buildMarketCsv(cimriHistory),
    );
  }

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
              <History
                className="h-4 w-4 text-violet-600 dark:text-violet-400"
                aria-hidden="true"
              />
              <span>Cimri 1 Yıllık Piyasa Geçmişi</span>
            </h2>
            <Badge tone="neutral">Ayrı Piyasa Kaynağı</Badge>
          </div>
          <p className="text-xs text-ink-muted">
            Farklı kaynak ve günlük toplulaştırma metodolojisi nedeniyle kendi
            ölçümlerimizle birleştirilmez
            {isFetching ? " · Güncelleniyor…" : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label="Cimri geçmişi gün aralığı"
            className="inline-flex rounded-lg border border-border-subtle bg-surface p-0.5"
          >
            {CIMRI_DAY_OPTIONS.map((item) => (
              <button
                key={item.days}
                type="button"
                onClick={() => onChangeDays(item.days)}
                aria-pressed={days === item.days}
                className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                  days === item.days
                    ? "bg-accent text-accent-ink"
                    : "text-ink-muted hover:text-ink"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={handleExportCsv}
            disabled={cimriHistory.length === 0}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border-subtle bg-surface px-3 text-xs font-medium text-ink transition-colors hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-45"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Cimri CSV</span>
          </button>
        </div>
      </div>

      {series.priceCount > 0 ? (
        <>
          <EChart
            option={option}
            ariaLabel={`${productKey} Cimri piyasa geçmişi grafiği`}
          />
          {series.hasGaps ? (
            <p className="flex items-start gap-2 rounded-xl bg-surface-muted/70 px-3 py-2 text-xs text-ink-muted">
              <Info
                className="mt-0.5 h-3.5 w-3.5 shrink-0"
                aria-hidden="true"
              />
              <span>
                Cimri kaynağında verisi bulunmayan günler boşluk olarak
                bırakılır; eksik günler arasında düz çizgi uydurulmaz.
              </span>
            </p>
          ) : null}
        </>
      ) : (
        <p className="rounded-xl bg-surface-muted/60 px-4 py-10 text-center text-sm text-ink-muted">
          Bu telefon için seçilen aralıkta Cimri piyasa geçmişi bulunmuyor.
        </p>
      )}
    </Card>
  );
}
