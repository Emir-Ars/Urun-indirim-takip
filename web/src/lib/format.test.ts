import { describe, expect, it } from "vitest";

import {
  computeRangePosition,
  EMPTY_VALUE,
  formatDuration,
  formatInteger,
  formatIstanbulDate,
  formatIstanbulTime,
  formatMilliseconds,
  formatMoney,
  formatNumber,
  formatPercent,
  formatPredictionReasons,
  formatPriceDelta,
  formatProbability,
  formatProbabilityPoints,
  formatProductName,
  formatRating,
  formatReasons,
  formatRelativeTime,
  getFreshness,
  getOutcomeLabel,
  STALE_AFTER_SECONDS,
} from "./format";

describe("formatMoney", () => {
  it("kuruş tam sayısını Streamlit ile aynı kuruşlu TL biçimine çevirir", () => {
    expect(formatMoney(5724900)).toBe("57.249,00 TL");
    expect(formatMoney(123456789)).toBe("1.234.567,89 TL");
    expect(formatMoney(95)).toBe("0,95 TL");
    expect(formatMoney(0)).toBe("0,00 TL");
  });

  it("işaretli ve boş değerleri doğru biçimler", () => {
    expect(formatMoney(-125000)).toBe("−1.250,00 TL");
    expect(formatMoney(125000, { signed: true })).toBe("+1.250,00 TL");
    expect(formatMoney(0, { signed: true })).toBe("0,00 TL");
    expect(formatMoney(null)).toBe(EMPTY_VALUE);
    expect(formatMoney(undefined)).toBe(EMPTY_VALUE);
    expect(formatMoney(Number.NaN)).toBe(EMPTY_VALUE);
  });
});

describe("formatPercent ve formatPriceDelta", () => {
  it("yüzde ve olasılık değerlerini Türkçe virgülle biçimler", () => {
    expect(formatPercent(-2.14, { signed: true })).toBe("−%2,1");
    expect(formatPercent(3.5, { signed: true })).toBe("+%3,5");
    expect(formatPercent(-0.01, { signed: true })).toBe("%0,0");
    expect(formatProbability(0.642)).toBe("%64,2");
    expect(formatProbability(0.229)).toBe("%22,9");
    expect(formatProbability(0.102)).toBe("%10,2");
    expect(formatPercent(null)).toBe(EMPTY_VALUE);
  });

  it("0–1 olasılık farkını 100 ile çarpıp işaretli yüzde puan olarak biçimler", () => {
    expect(formatProbabilityPoints(0.127)).toBe("+12,7 puan");
    expect(formatProbabilityPoints(-0.037)).toBe("−3,7 puan");
    expect(formatProbabilityPoints(0)).toBe("0,0 puan");
    expect(formatProbabilityPoints(-0.0004)).toBe("0,0 puan");
    expect(formatProbabilityPoints(null)).toBe(EMPTY_VALUE);
    expect(formatProbabilityPoints(Number.NaN)).toBe(EMPTY_VALUE);
  });

  it("fiyat farkını TL ve yüzde olarak birleştirir", () => {
    expect(formatPriceDelta(4900000, 5000000)).toBe("−1.000,00 TL (−%2,0)");
    expect(formatPriceDelta(5100000, 5000000)).toBe("+1.000,00 TL (+%2,0)");
    expect(formatPriceDelta(5000000, 5000000)).toBe("0,00 TL");
    expect(formatPriceDelta(5000000, null)).toBe(EMPTY_VALUE);
  });

  it("sayı, tam sayı ve satıcı puanını biçimler", () => {
    expect(formatNumber(1234.5)).toBe("1.234,50");
    expect(formatInteger(2721)).toBe("2.721");
    expect(formatRating(9.6, 10)).toBe("9,60 / 10,00");
    expect(formatRating(null, 10)).toBe("Bilinmiyor");
  });
});

describe("İstanbul zamanı, göreli zaman ve checked_at tazeliği", () => {
  it("UTC ISO zamanını İstanbul (+03:00) saatine çevirir", () => {
    expect(formatIstanbulTime("2026-12-03T07:05:09Z")).toBe(
      "03.12.2026 10:05:09",
    );
    expect(
      formatIstanbulTime("2026-12-03T07:05:09Z", { includeSeconds: false }),
    ).toBe("03.12.2026 10:05");
    expect(formatIstanbulDate("2026-12-03T21:30:00Z")).toBe("04.12.2026");
    expect(formatIstanbulDate("2027-01-05")).toBe("05.01.2027");
    expect(formatIstanbulTime(null)).toBe(EMPTY_VALUE);
  });

  it("göreli zamanı saniye, dakika, saat, gün ve eski tarih için biçimler", () => {
    const now = Date.parse("2026-12-03T12:00:00Z");
    expect(formatRelativeTime("2026-12-03T11:59:30Z", now)).toBe("Az önce");
    expect(formatRelativeTime("2026-12-03T11:45:00Z", now)).toBe(
      "15 dakika önce",
    );
    expect(formatRelativeTime("2026-12-03T09:00:00Z", now)).toBe("3 saat önce");
    expect(formatRelativeTime("2026-12-01T12:00:00Z", now)).toBe("2 gün önce");
    expect(formatRelativeTime("2026-10-15T12:00:00Z", now)).toBe("15.10.2026");
  });

  it("checked_at ile 18 saat sınırına göre tazelik ve bayatlık hesaplar", () => {
    const checkedAt = "2026-12-02T12:00:00Z";
    const exact18h = Date.parse(checkedAt) + STALE_AFTER_SECONDS * 1000;
    const over18h = exact18h + 1000;

    const fresh = getFreshness(checkedAt, exact18h);
    expect(fresh).not.toBeNull();
    expect(fresh?.isStale).toBe(false);
    expect(fresh?.ageSeconds).toBe(STALE_AFTER_SECONDS);
    expect(fresh?.label).toBe("Güncel (18 saat önce)");

    const stale = getFreshness(checkedAt, over18h);
    expect(stale?.isStale).toBe(true);
    expect(stale?.label).toBe("Bayat (18 saat önce)");

    expect(getFreshness(null, exact18h)).toBeNull();
  });
});

describe("alan yardımcıları", () => {
  it("dip-zirve konumunu 0..1 aralığında hesaplar", () => {
    const pos = computeRangePosition(5500000, 5000000, 6000000);
    expect(pos).toEqual({ ratio: 0.5, aboveLowPct: 10 });
    expect(computeRangePosition(4500000, 5000000, 6000000)?.ratio).toBe(0);
    expect(computeRangePosition(5000000, 5000000, 5000000)).toBeNull();
  });

  it("ürün adı, sonuç ve gerekçe metinlerini döndürür", () => {
    expect(
      formatProductName({
        brand: "Apple",
        model: "iPhone 16",
        storage_gb: 128,
      }),
    ).toBe("Apple iPhone 16 128 GB");
    expect(getOutcomeLabel(null)).toBe("Kontrol edilmedi");
    expect(getOutcomeLabel("sold_out")).toBe("Tükendi");
    expect(formatReasons(["no_history"])).toContain("Tamamlanmış ürün turu");
    expect(formatPredictionReasons(["display_closed"])).toContain(
      "5 Ocak 2027",
    );
    expect(formatPredictionReasons(["shadow_record_missing"])).toBe(
      "Bu telefon için tamamlanmış günlük gölge tahmin kaydı henüz bulunmuyor.",
    );
  });

  it("süre ve milisaniye değerlerini Türkçe biçimler", () => {
    expect(formatDuration(42)).toBe("42 sn");
    expect(formatDuration(1874)).toBe("31 dk 14 sn");
    expect(formatDuration(3600)).toBe("1 sa");
    expect(formatDuration(7500)).toBe("2 sa 5 dk");
    expect(formatDuration(93600)).toBe("1 gün 2 sa");
    expect(formatDuration(null)).toBe(EMPTY_VALUE);

    expect(formatMilliseconds(12.34)).toBe("12,3 ms");
    expect(formatMilliseconds(145.6)).toBe("146 ms");
    expect(formatMilliseconds(-1)).toBe(EMPTY_VALUE);
  });
});
