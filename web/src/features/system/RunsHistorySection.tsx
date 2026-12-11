import type { EChartsCoreOption } from "echarts/core";
import { useMemo } from "react";

import type { RunSummaryItem } from "../../api/types";
import { EChart } from "../../components/charts/EChart";
import { Badge, type BadgeTone } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  EMPTY_VALUE,
  formatDuration,
  formatInteger,
  formatIstanbulTime,
  RUN_STATUS_LABELS,
  TRIGGER_LABELS,
} from "../../lib/format";
import { useTheme } from "../../theme/theme";
import { aggregateErrorCodes, buildRunsChartData } from "./systemHelpers";

const RUN_STATUS_TONE: Readonly<Record<RunSummaryItem["status"], BadgeTone>> = {
  completed: "success",
  running: "info",
  interrupted: "warning",
};

export interface RunsHistorySectionProps {
  runs: readonly RunSummaryItem[];
}

export function RunsHistorySection({ runs }: RunsHistorySectionProps) {
  const { theme } = useTheme();

  const chartData = useMemo(() => buildRunsChartData(runs), [runs]);
  const errorSummary = useMemo(() => aggregateErrorCodes(runs), [runs]);

  const option = useMemo<EChartsCoreOption>(() => {
    const isDark = theme === "dark";
    const textColor = isDark ? "#d9d5cc" : "#3a3833";
    const splitLineColor = isDark
      ? "rgba(161, 158, 149, 0.16)"
      : "rgba(28, 27, 25, 0.08)";
    const tooltipBg = isDark ? "#1d1d1b" : "#ffffff";
    const tooltipBorder = isDark ? "#2e2d2a" : "#e2ddd3";

    const series: Array<Record<string, unknown>> = [
      {
        name: "Teklif",
        type: "bar",
        stack: "pages",
        itemStyle: { color: isDark ? "#34d399" : "#059669" },
        data: chartData.offers,
      },
      {
        name: "Tükendi",
        type: "bar",
        stack: "pages",
        itemStyle: { color: isDark ? "#5c5a54" : "#a19e95" },
        data: chartData.soldOuts,
      },
      {
        name: "Hata",
        type: "bar",
        stack: "pages",
        itemStyle: { color: isDark ? "#f87171" : "#b42318" },
        data: chartData.errors,
      },
    ];

    if (chartData.hasUnchecked) {
      series.push({
        name: "Kontrolsüz",
        type: "bar",
        stack: "pages",
        itemStyle: { color: isDark ? "#fbbf24" : "#b45309" },
        data: chartData.unchecked,
      });
    }

    return {
      animation: false,
      grid: { top: 58, right: 16, bottom: 36, left: 52 },
      legend: {
        top: 0,
        left: 0,
        textStyle: { color: textColor, fontSize: 12 },
      },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: tooltipBg,
        borderColor: tooltipBorder,
        textStyle: { color: textColor, fontSize: 12 },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [params];
          const first = list[0] as Record<string, unknown> | undefined;
          const idx =
            typeof first?.dataIndex === "number" ? first.dataIndex : -1;
          const run = idx >= 0 ? chartData.orderedRuns[idx] : undefined;
          if (!run) {
            return "";
          }
          const codesText =
            run.error_codes.length > 0
              ? run.error_codes
                  .map((item) => `${item.code}: ${item.count}`)
                  .join(", ")
              : "Yok";
          return [
            `<div style="font-weight:600;margin-bottom:4px">Tur #${run.run_id} · ${RUN_STATUS_LABELS[run.status]}</div>`,
            `<div style="opacity:0.8;margin-bottom:4px">${formatIstanbulTime(run.started_at, { includeSeconds: false })} · ${formatDuration(run.duration_seconds)}</div>`,
            `<div>Teklif: <strong>${run.offer_count}</strong> · Tükendi: <strong>${run.sold_out_count}</strong> · Hata: <strong>${run.error_count}</strong></div>`,
            run.unchecked_count > 0
              ? `<div>Kontrolsüz: <strong>${run.unchecked_count}</strong> / Planlanan: ${run.planned_count}</div>`
              : `<div>Planlanan sayfa: ${run.planned_count}</div>`,
            `<div>Hata kodları: ${codesText}</div>`,
          ].join("");
        },
      },
      xAxis: {
        type: "category",
        data: chartData.labels,
        axisLabel: { color: textColor, fontSize: 11 },
        axisLine: { lineStyle: { color: splitLineColor } },
      },
      yAxis: {
        type: "value",
        name: "Sayfa",
        nameTextStyle: { color: textColor, fontSize: 11 },
        axisLabel: { color: textColor, fontSize: 11 },
        splitLine: { lineStyle: { color: splitLineColor } },
      },
      series,
    };
  }, [chartData, theme]);

  return (
    <Card className="space-y-5">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-medium text-ink">
            Son {runs.length} Toplama Turu
          </h2>
          <p className="text-xs text-ink-muted">
            Her turdaki sayfa sonuçlarının (Teklif / Tükendi / Hata) dağılımı ve
            hata kodu özeti.
          </p>
        </div>
        <Badge tone="neutral" className="self-start tabular-nums sm:self-auto">
          {formatInteger(runs.length)} tur
        </Badge>
      </div>

      {runs.length > 0 ? (
        <EChart
          option={option}
          ariaLabel="Son toplama turları teklif, tükendi ve hata yığınlı çubuk grafiği"
          heightClass="h-72"
        />
      ) : (
        <div className="rounded-xl border border-dashed border-border-subtle bg-surface px-4 py-8 text-center text-sm text-ink-muted">
          Henüz kaydedilmiş toplama turu bulunmuyor.
        </div>
      )}

      {/* Hata kodu dağılımı */}
      <div className="space-y-2 border-t border-border-subtle pt-4">
        <h3 className="text-xs font-semibold tracking-wide text-ink-muted uppercase">
          Hata Kodu Dağılımı (Son {runs.length} Tur)
        </h3>
        {errorSummary.length === 0 ? (
          <p className="text-xs text-ink-muted">
            Gösterilen turlarda hata kodu kaydedilmedi.
          </p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {errorSummary.map((entry) => (
              <Badge key={entry.code} tone="danger" className="tabular-nums">
                <span className="font-mono">{entry.code}</span>
                <span>× {formatInteger(entry.count)}</span>
              </Badge>
            ))}
          </div>
        )}
      </div>

      {/* Ayrıntılı son turlar tablosu */}
      {runs.length > 0 && (
        <div className="overflow-x-auto border-t border-border-subtle pt-4">
          <table className="min-w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-border-subtle text-ink-muted">
                <th className="py-2 pr-3 font-medium">Tur</th>
                <th className="py-2 pr-3 font-medium">Tetik</th>
                <th className="py-2 pr-3 font-medium">Durum</th>
                <th className="py-2 pr-3 font-medium">Başlangıç (İstanbul)</th>
                <th className="py-2 pr-3 text-right font-medium">Süre</th>
                <th className="py-2 pr-3 text-right font-medium">Teklif</th>
                <th className="py-2 pr-3 text-right font-medium">Tükendi</th>
                <th className="py-2 pr-3 text-right font-medium">Hata</th>
                <th className="py-2 pr-3 text-right font-medium">Planlanan</th>
                <th className="py-2 font-medium">Hata kodları</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {runs.map((run) => {
                const codesText =
                  run.error_codes.length > 0
                    ? run.error_codes
                        .map((item) => `${item.code}: ${item.count}`)
                        .join(", ")
                    : EMPTY_VALUE;
                return (
                  <tr key={run.run_id} className="hover:bg-surface">
                    <td className="py-2 pr-3 font-mono font-medium text-ink tabular-nums">
                      #{run.run_id}
                    </td>
                    <td className="py-2 pr-3 text-ink-muted">
                      {TRIGGER_LABELS[run.trigger]}
                    </td>
                    <td className="py-2 pr-3">
                      <Badge tone={RUN_STATUS_TONE[run.status]}>
                        {RUN_STATUS_LABELS[run.status]}
                      </Badge>
                    </td>
                    <td className="py-2 pr-3 text-ink tabular-nums">
                      {formatIstanbulTime(run.started_at, {
                        includeSeconds: false,
                      })}
                    </td>
                    <td className="py-2 pr-3 text-right text-ink-muted tabular-nums">
                      {formatDuration(run.duration_seconds)}
                    </td>
                    <td className="py-2 pr-3 text-right font-medium text-emerald-700 tabular-nums dark:text-emerald-300">
                      {formatInteger(run.offer_count)}
                    </td>
                    <td className="py-2 pr-3 text-right text-ink-muted tabular-nums">
                      {formatInteger(run.sold_out_count)}
                    </td>
                    <td className="py-2 pr-3 text-right font-medium text-rose-700 tabular-nums dark:text-rose-300">
                      {formatInteger(run.error_count)}
                    </td>
                    <td className="py-2 pr-3 text-right text-ink tabular-nums">
                      {formatInteger(run.planned_count)}
                    </td>
                    <td className="py-2 font-mono text-[11px] text-ink-muted">
                      {codesText}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
