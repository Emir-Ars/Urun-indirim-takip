import type { EChartsCoreOption } from "echarts/core";
import { Download, Info, LineChart as LineChartIcon } from "lucide-react";
import { useMemo } from "react";

import type { HistoryResponse, StatisticsResponse } from "../../api/types";
import { EChart } from "../../components/charts/EChart";
import { Card } from "../../components/ui/Card";
import { buildHistoryCsv, downloadCsv } from "../../lib/csv";
import {
  formatInteger,
  formatIstanbulDate,
  formatIstanbulTime,
  formatMoney,
} from "../../lib/format";
import { useTheme } from "../../theme/theme";
import { buildOwnHistorySeries } from "./chartSeries";

const OWN_HISTORY_DAY_OPTIONS: ReadonlyArray<{
  days: number;
  label: string;
}> = [
  { days: 7, label: "7g" },
  { days: 14, label: "14g" },
  { days: 30, label: "30g" },
  { days: 90, label: "90g" },
  { days: 366, label: "Tümü" },
];

export interface PriceHistoryChartProps {
  productKey: string;
  history: readonly HistoryResponse[];
  statistics: StatisticsResponse;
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

export function PriceHistoryChart({
  productKey,
  history,
  statistics,
  days,
  isFetching,
  onChangeDays,
}: PriceHistoryChartProps) {
  const { theme } = useTheme();
  const series = useMemo(() => buildOwnHistorySeries(history), [history]);

  const option: EChartsCoreOption = useMemo(() => {
    const isDark = theme === "dark";
    const textColor = isDark ? "#a3ab9f" : "#5e6a62";
    const gridColor = isDark ? "#2e3531" : "#e4e1d8";
    const lineColor = isDark ? "#a3b18a" : "#3a5a40";
    const partialColor = isDark ? "#e0b35a" : "#b07d2a";
    const lowColor = isDark ? "#a3b18a" : "#588157";
    const highColor = isDark ? "#e08a72" : "#a8452e";
    const tooltipBg = isDark ? "#1d2220" : "#ffffff";
    const tooltipBorder = isDark ? "#2e3531" : "#dad7cd";
    const tooltipText = isDark ? "#e9e7e0" : "#1f2a24";

    const markLines: Array<Record<string, unknown>> = [];
    if (statistics.low_30d.value != null) {
      markLines.push({
        yAxis: statistics.low_30d.value / 100,
        name: "30g Dip",
        lineStyle: { color: lowColor, type: "dashed", width: 1.5 },
        label: {
          formatter: `30g Dip: ${formatMoney(statistics.low_30d.value)}`,
          color: lowColor,
          position: "insideStartTop",
          fontSize: 11,
        },
      });
    }
    if (statistics.high_in_scope.value != null) {
      markLines.push({
        yAxis: statistics.high_in_scope.value / 100,
        name: "Kapsam Zirvesi",
        lineStyle: { color: highColor, type: "dashed", width: 1.5 },
        label: {
          formatter: `Zirve: ${formatMoney(statistics.high_in_scope.value)}`,
          color: highColor,
          position: "insideEndTop",
          fontSize: 11,
        },
      });
    }

    return {
      animation: false,
      grid: { top: 36, right: 20, bottom: 64, left: 76 },
      legend: {
        top: 0,
        right: 0,
        textStyle: { color: textColor, fontSize: 12 },
      },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "cross" },
        backgroundColor: tooltipBg,
        borderColor: tooltipBorder,
        textStyle: { color: tooltipText, fontSize: 12 },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [params];
          let matched: HistoryResponse | undefined;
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
          const scopeText = matched.partial
            ? `Kısmi kapsam (${matched.answered_pages}/${matched.planned_pages})`
            : `Tam kapsam (${matched.answered_pages}/${matched.planned_pages})`;
          return [
            `<strong>Tur #${matched.run_id}</strong>`,
            `Başlangıç: ${formatIstanbulTime(matched.run_started_at)}`,
            `En ucuz: <strong>${formatMoney(matched.best_price)}</strong>`,
            `Kapsam: ${scopeText}`,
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
          name: "Tam kapsam en ucuz",
          type: "line",
          showSymbol: series.fullLineData.length <= 24,
          symbolSize: 6,
          connectNulls: false,
          smooth: false,
          lineStyle: { color: lineColor, width: 2.2 },
          itemStyle: { color: lineColor },
          data: series.fullLineData,
          markLine:
            markLines.length > 0
              ? { silent: true, symbol: "none", data: markLines }
              : undefined,
        },
        ...(series.partialPoints.length > 0
          ? [
              {
                name: "Kısmi kapsam",
                type: "scatter",
                symbol: "diamond",
                symbolSize: 10,
                itemStyle: { color: partialColor },
                data: series.partialPoints,
              },
            ]
          : []),
      ],
    };
  }, [series, statistics.high_in_scope.value, statistics.low_30d.value, theme]);

  function handleExportCsv() {
    if (history.length === 0) {
      return;
    }
    downloadCsv(
      `${productKey}_fiyat_gecmisi_${days}g.csv`,
      buildHistoryCsv(history),
    );
  }

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
            <LineChartIcon className="h-4 w-4 text-accent" aria-hidden="true" />
            <span>Kendi Fiyat Geçmişimiz</span>
          </h2>
          <p className="mt-0.5 text-xs text-ink-muted">
            Trendyol &amp; Hepsiburada toplama turları (yalnız aynı kapsam ve
            ≤18 saat aralıklı tam turlar çizgiyle bağlanır)
            {isFetching ? " · Güncelleniyor…" : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label="Kendi fiyat geçmişi gün aralığı"
            className="inline-flex rounded-lg border border-border-subtle bg-surface p-0.5"
          >
            {OWN_HISTORY_DAY_OPTIONS.map((item) => (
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
            disabled={history.length === 0}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border-subtle bg-surface px-3 text-xs font-medium text-ink transition-colors hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-45"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Geçmiş CSV</span>
          </button>
        </div>
      </div>

      {series.hasPrices ? (
        <>
          <EChart
            option={option}
            ariaLabel={`${productKey} kendi fiyat geçmişi grafiği`}
          />
          {series.partialCount > 0 ? (
            <p className="flex items-start gap-2 rounded-xl bg-amber-50/70 px-3 py-2 text-xs text-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
              <Info
                className="mt-0.5 h-3.5 w-3.5 shrink-0"
                aria-hidden="true"
              />
              <span>
                Elmas işaretçisiyle gösterilen {series.partialCount} turda
                planlanan tüm sayfalar cevaplanamadığı için (kısmi kapsam)
                çizgiyle birleştirilmedi.
              </span>
            </p>
          ) : null}
        </>
      ) : (
        <p className="rounded-xl bg-surface-muted/60 px-4 py-10 text-center text-sm text-ink-muted">
          Seçilen {days} günlük aralıkta fiyat gözlemi bulunmuyor.
        </p>
      )}
    </Card>
  );
}
