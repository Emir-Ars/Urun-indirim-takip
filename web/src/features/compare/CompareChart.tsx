import type { EChartsCoreOption } from "echarts/core";
import { useMemo, useState } from "react";

import type { ProductResponse } from "../../api/types";
import { EChart } from "../../components/charts/EChart";
import { Card } from "../../components/ui/Card";
import {
  formatIstanbulTime,
  formatMoney,
  formatNumber,
} from "../../lib/format";
import { useTheme } from "../../theme/theme";
import { buildComparisonSeries } from "./compareHelpers";

const HISTORY_DAY_OPTIONS = [
  { label: "7g", value: 7 },
  { label: "14g", value: 14 },
  { label: "30g", value: 30 },
  { label: "90g", value: 90 },
  { label: "Tümü", value: 366 },
] as const;

const SERIES_COLORS = ["#047857", "#0284c7", "#b45309", "#b42318"] as const;

export interface CompareChartProps {
  items: readonly ProductResponse[];
  historyDays: number;
  onHistoryDaysChange: (days: number) => void;
  isFetching: boolean;
}

export function CompareChart({
  items,
  historyDays,
  onHistoryDaysChange,
  isFetching,
}: CompareChartProps) {
  const { theme } = useTheme();
  const [normalized, setNormalized] = useState(false);

  const seriesList = useMemo(
    () => buildComparisonSeries(items, normalized),
    [items, normalized],
  );

  const hasAnyPrice = seriesList.some((series) => series.hasPrices);
  const totalPartial = seriesList.reduce(
    (sum, series) => sum + series.partialCount,
    0,
  );

  const option = useMemo<EChartsCoreOption>(() => {
    const isDark = theme === "dark";
    const textColor = isDark ? "#d9d5cc" : "#3a3833";
    const splitLineColor = isDark
      ? "rgba(161, 158, 149, 0.16)"
      : "rgba(28, 27, 25, 0.08)";
    const tooltipBg = isDark ? "#1d1d1b" : "#ffffff";
    const tooltipBorder = isDark ? "#2e2d2a" : "#e2ddd3";

    const seriesByName = new Map(
      seriesList.map((series) => [series.name, series]),
    );

    return {
      animation: false,
      color: [...SERIES_COLORS],
      grid: { top: 58, right: 24, bottom: 64, left: 72 },
      legend: {
        type: "scroll",
        top: 0,
        left: 0,
        textStyle: { color: textColor, fontSize: 12 },
      },
      tooltip: {
        trigger: "axis",
        backgroundColor: tooltipBg,
        borderColor: tooltipBorder,
        textStyle: { color: textColor, fontSize: 12 },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [params];
          const entries = list.filter(
            (item): item is Record<string, unknown> =>
              typeof item === "object" && item !== null,
          );
          if (entries.length === 0) {
            return "";
          }
          const firstVal = entries[0]?.value;
          const ts =
            Array.isArray(firstVal) && typeof firstVal[0] === "number"
              ? firstVal[0]
              : null;
          const header = ts != null ? formatIstanbulTime(new Date(ts)) : "";
          const lines = [
            `<div style="font-weight:600;margin-bottom:4px">${header}</div>`,
          ];
          for (const entry of entries) {
            const name =
              typeof entry.seriesName === "string" ? entry.seriesName : "";
            const color = typeof entry.color === "string" ? entry.color : "";
            const val = entry.value;
            const yVal =
              Array.isArray(val) && typeof val[1] === "number" ? val[1] : null;
            if (yVal == null) {
              continue;
            }
            const meta =
              ts != null ? seriesByName.get(name)?.metaByTime.get(ts) : null;
            const realMoney =
              meta?.best_price != null
                ? formatMoney(meta.best_price)
                : normalized
                  ? "—"
                  : formatMoney(Math.round(yVal * 100));
            const valueText = normalized
              ? `${formatNumber(yVal, 2)} (${realMoney})`
              : realMoney;
            lines.push(
              `<div style="display:flex;align-items:center;justify-content:space-between;gap:12px">` +
                `<span><span style="display:inline-block;width:8px;height:8px;border-radius:999px;background:${color};margin-right:6px"></span>${name}</span>` +
                `<strong style="font-variant-numeric:tabular-nums">${valueText}</strong>` +
                `</div>`,
            );
          }
          return lines.join("");
        },
      },
      xAxis: {
        type: "time",
        axisLabel: { color: textColor, fontSize: 11 },
        axisLine: { lineStyle: { color: splitLineColor } },
        splitLine: { show: false },
      },
      yAxis: {
        type: "value",
        scale: true,
        name: normalized ? "Endeks (İlk = 100)" : "Fiyat (TL)",
        nameTextStyle: { color: textColor, fontSize: 11 },
        axisLabel: {
          color: textColor,
          fontSize: 11,
          formatter: (value: number) =>
            normalized
              ? formatNumber(value, 0)
              : `${formatNumber(value, 0)} TL`,
        },
        splitLine: { lineStyle: { color: splitLineColor } },
      },
      dataZoom: [
        { type: "inside", filterMode: "none" },
        {
          type: "slider",
          height: 22,
          bottom: 10,
          borderColor: splitLineColor,
          textStyle: { color: textColor, fontSize: 10 },
        },
      ],
      series: seriesList.map((series) => ({
        name: series.name,
        type: "line",
        data: series.lineData,
        connectNulls: false,
        showSymbol: false,
        symbolSize: 5,
        lineStyle: { width: 2.2 },
      })),
    };
  }, [normalized, seriesList, theme]);

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-lg font-medium text-ink">
            Çoklu Fiyat Geçmişi Karşılaştırması
          </h2>
          <p className="text-xs text-ink-muted">
            {normalized
              ? "Her telefonun seçili dönemdeki ilk tam kapsamlı fiyatı 100 kabul edilerek göreli değişim gösterilir."
              : "Tam kapsamlı turların en ucuz teklifleri TL cinsinden karşılaştırılır; kapsam veya 18 sa üstü boşluklarda çizgi kesilir."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* TL / Baz=100 anahtarı */}
          <div
            role="group"
            aria-label="Grafik ölçek modu"
            className="inline-flex rounded-xl border border-border-subtle bg-surface p-0.5 text-xs"
          >
            <button
              type="button"
              onClick={() => setNormalized(false)}
              aria-pressed={!normalized}
              className={`rounded-lg px-2.5 py-1 font-medium transition ${
                !normalized
                  ? "bg-accent text-accent-ink"
                  : "text-ink-muted hover:text-ink"
              }`}
            >
              TL
            </button>
            <button
              type="button"
              onClick={() => setNormalized(true)}
              aria-pressed={normalized}
              className={`rounded-lg px-2.5 py-1 font-medium transition ${
                normalized
                  ? "bg-accent text-accent-ink"
                  : "text-ink-muted hover:text-ink"
              }`}
            >
              Baz=100 (Normalize)
            </button>
          </div>

          {/* Gün aralığı seçici */}
          <div
            role="group"
            aria-label="Karşılaştırma zaman aralığı"
            className="inline-flex rounded-xl border border-border-subtle bg-surface p-0.5 text-xs"
          >
            {HISTORY_DAY_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => onHistoryDaysChange(opt.value)}
                aria-pressed={historyDays === opt.value}
                className={`rounded-lg px-2.5 py-1 font-medium transition ${
                  historyDays === opt.value
                    ? "bg-surface-elevated text-ink shadow-xs"
                    : "text-ink-muted hover:text-ink"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {hasAnyPrice ? (
        <div className={isFetching ? "opacity-75 transition-opacity" : ""}>
          <EChart
            option={option}
            ariaLabel={
              normalized
                ? "Baz 100 normalize çoklu fiyat karşılaştırma grafiği"
                : "TL cinsinden çoklu fiyat karşılaştırma grafiği"
            }
            heightClass="h-96"
          />
        </div>
      ) : (
        <div className="rounded-xl border border-dashed border-border-subtle bg-surface px-4 py-10 text-center text-sm text-ink-muted">
          Seçili telefonlar için bu dönemde çizilebilecek tam kapsamlı fiyat
          gözlemi bulunmuyor.
        </div>
      )}

      {totalPartial > 0 && (
        <p className="text-xs text-ink-muted">
          Not: Seçili aralıkta toplam {totalPartial} kısmi kapsamlı tur
          bulunuyor; karşılaştırma çizgisinde sahte bağlantı oluşturmamak için
          yalnız tam kapsamlı gözlemler birleştirilir.
        </p>
      )}
    </Card>
  );
}
