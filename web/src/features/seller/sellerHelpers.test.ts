import { describe, expect, it } from "vitest";

import { makeAdvice } from "../../test/sellerFixtures";
import {
  buildCompetitorStripOption,
  buildSimulatorQuery,
  EMPTY_SIMULATOR_DRAFT,
  getSellerChartPalette,
  parsePercentInput,
  parseTlInputToKurus,
  splitStripOffers,
  worstSeverity,
} from "./sellerHelpers";

interface ScatterSeries {
  name: string;
  data: Array<[number, string]>;
  markLine?: {
    data: Array<{ name: string; xAxis: number }>;
  };
}

function seriesOf(option: unknown): ScatterSeries[] {
  return (option as { series: ScatterSeries[] }).series;
}

function markLinesOf(option: unknown): Array<{ name: string; xAxis: number }> {
  return seriesOf(option).flatMap((s) => s.markLine?.data ?? []);
}

describe("parseTlInputToKurus", () => {
  it("tam sayı, binlik nokta ve ondalık virgülü kuruşa çevirir", () => {
    expect(parseTlInputToKurus("45000")).toEqual({
      ok: true,
      kurus: 4_500_000,
    });
    expect(parseTlInputToKurus("45.000")).toEqual({
      ok: true,
      kurus: 4_500_000,
    });
    expect(parseTlInputToKurus("45.000,50")).toEqual({
      ok: true,
      kurus: 4_500_050,
    });
    expect(parseTlInputToKurus("45000.50")).toEqual({
      ok: true,
      kurus: 4_500_050,
    });
    expect(parseTlInputToKurus(" 1.250.000,5 TL ")).toEqual({
      ok: true,
      kurus: 125_000_050,
    });
  });

  it("boş girişte null döner", () => {
    expect(parseTlInputToKurus("")).toEqual({ ok: true, kurus: null });
    expect(parseTlInputToKurus("   ")).toEqual({ ok: true, kurus: null });
  });

  it("negatif veya hatalı girişte hata döner", () => {
    expect(parseTlInputToKurus("-500")).toMatchObject({ ok: false });
    expect(parseTlInputToKurus("45,000,5")).toMatchObject({ ok: false });
    expect(parseTlInputToKurus("12a")).toMatchObject({ ok: false });
    expect(parseTlInputToKurus("1234.567")).toMatchObject({ ok: false });
    expect(parseTlInputToKurus("45,123")).toMatchObject({ ok: false });
  });
});

describe("parsePercentInput ve buildSimulatorQuery", () => {
  it("yüzdeyi orana çevirir ve üst sınırı uygular", () => {
    expect(parsePercentInput("7,5", 50)).toEqual({ ok: true, rate: 0.075 });
    expect(parsePercentInput("", 50)).toEqual({ ok: true, rate: null });
    expect(parsePercentInput("60", 50)).toMatchObject({ ok: false });
  });

  it("dolu alanları sorguya, hatalı alanları hata listesine koyar", () => {
    const { query, errors } = buildSimulatorQuery({
      ...EMPTY_SIMULATOR_DRAFT,
      platform: "trendyol",
      cost: "45.000",
      target: "abc",
      commission: "9",
      commissionIncludesVat: false,
      sameDay: true,
    });
    expect(query).toEqual({
      platform: "trendyol",
      cost_inc_vat_kurus: 4_500_000,
      commission_rate: 0.09,
      commission_includes_vat: false,
      is_same_day_ship: true,
    });
    expect(Object.keys(errors)).toEqual(["target"]);
  });
});

describe("buildCompetitorStripOption", () => {
  const palette = getSellerChartPalette("light");

  it("temiz ve aykırı teklifleri ayrı serilere ayırır", () => {
    const advice = makeAdvice();
    const split = splitStripOffers(advice);
    expect(split.categories).toEqual(["Trendyol", "Hepsiburada"]);
    expect(split.cleanOffers).toHaveLength(3);
    expect(split.outlierOffers).toHaveLength(1);
    expect(split.outlierOffers[0]?.outlierReason).toBe("ratio_low");

    const series = seriesOf(buildCompetitorStripOption(advice, palette));
    const byName = Object.fromEntries(series.map((s) => [s.name, s]));
    expect(byName.Trendyol?.data).toEqual([
      [49_500, "Trendyol"],
      [51_000, "Trendyol"],
    ]);
    expect(byName.Hepsiburada?.data).toEqual([[50_000, "Hepsiburada"]]);
    expect(byName["Aykırı teklif"]?.data).toEqual([[39_000, "Hepsiburada"]]);
  });

  it("nakit taban, dengeli öneri, hedef fiyat ve 10g dip çizgilerini ekler", () => {
    const advice = makeAdvice({ withCost: true, withTarget: true });
    const lines = markLinesOf(buildCompetitorStripOption(advice, palette));
    expect(lines.map((line) => [line.name, line.xAxis])).toEqual([
      ["Nakit Taban", 46_500],
      ["Dengeli Öneri", 50_499.99],
      ["Hedef Fiyat", 52_999.99],
      ["10g Dip (Trendyol)", 48_500],
    ]);
  });

  it("maliyet ve hedef yokken yalnız mevcut referansları çizer", () => {
    const lines = markLinesOf(
      buildCompetitorStripOption(makeAdvice(), palette),
    );
    expect(lines.map((line) => line.name)).toEqual([
      "Dengeli Öneri",
      "10g Dip (Trendyol)",
    ]);
  });

  it("teklifsiz telefonda boş seri ve varsayılan platform satırları üretir", () => {
    const advice = {
      ...makeAdvice({ noBands: true }),
      offers: [],
      market_summary: {
        ...makeAdvice().market_summary,
        platform_low_10d: [],
      },
    };
    const option = buildCompetitorStripOption(advice, palette) as {
      yAxis: { data: string[] };
    };
    const series = seriesOf(option);
    expect(series).toHaveLength(1);
    expect(series[0]?.data).toEqual([]);
    expect(series[0]?.markLine).toBeUndefined();
    expect(option.yAxis.data).toEqual(["Trendyol", "Hepsiburada"]);
  });
});

describe("worstSeverity", () => {
  it("uyarı kodları arasındaki en ağır dereceyi seçer", () => {
    expect(worstSeverity([])).toBeNull();
    expect(worstSeverity(["cost_missing"])).toBe("info");
    expect(worstSeverity(["cost_missing", "price_war_below_floor"])).toBe(
      "critical",
    );
  });
});
