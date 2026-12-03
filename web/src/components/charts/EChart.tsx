/**
 * Modüler Apache ECharts sarmalayıcısı (yalnız kullanılan grafik ve bileşenler
 * içe aktarılır). Boyut değişimlerini ResizeObserver ile izler ve çıkışta
 * belleği temizler.
 */

import { BarChart, LineChart, ScatterChart } from "echarts/charts";
import {
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
} from "echarts/components";
import * as echarts from "echarts/core";
import type { EChartsCoreOption, EChartsType } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { useEffect, useRef } from "react";

echarts.use([
  LineChart,
  ScatterChart,
  BarChart,
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
  MarkLineComponent,
  LegendComponent,
  CanvasRenderer,
]);

export interface EChartProps {
  option: EChartsCoreOption;
  ariaLabel: string;
  heightClass?: string;
}

function hasVisibleBox(el: HTMLElement): boolean {
  return el.clientWidth > 0 && el.clientHeight > 0;
}

export function EChart({
  option,
  ariaLabel,
  heightClass = "h-80",
}: EChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const instanceRef = useRef<EChartsType | null>(null);
  const latestOptionRef = useRef<EChartsCoreOption>(option);

  useEffect(() => {
    latestOptionRef.current = option;
    const chart = instanceRef.current;
    if (!chart) {
      return;
    }
    try {
      chart.setOption(option, { notMerge: true });
    } catch {
      // Canvas bağlamı desteklenmiyorsa sessizce atlanır.
    }
  }, [option]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) {
      return;
    }

    const ensureChart = () => {
      if (instanceRef.current || !hasVisibleBox(container)) {
        return;
      }
      try {
        const created = echarts.init(container, undefined, {
          renderer: "canvas",
        });
        instanceRef.current = created;
        created.setOption(latestOptionRef.current, { notMerge: true });
      } catch {
        instanceRef.current = null;
      }
    };

    ensureChart();

    const handleResize = () => {
      if (!instanceRef.current) {
        ensureChart();
        return;
      }
      instanceRef.current.resize();
    };

    let observer: ResizeObserver | null = null;
    if (typeof ResizeObserver !== "undefined") {
      observer = new ResizeObserver(handleResize);
      observer.observe(container);
    } else {
      window.addEventListener("resize", handleResize);
    }

    return () => {
      observer?.disconnect();
      window.removeEventListener("resize", handleResize);
      try {
        instanceRef.current?.dispose();
      } catch {
        // Kapanışta canvas yoksa yok sayılır.
      }
      instanceRef.current = null;
    };
  }, []);

  return (
    <div
      ref={containerRef}
      role="img"
      aria-label={ariaLabel}
      className={`w-full ${heightClass}`}
    />
  );
}
