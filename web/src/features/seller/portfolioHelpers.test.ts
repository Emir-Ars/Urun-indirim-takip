import { describe, expect, it } from "vitest";

import type { SellerAlertResponse } from "../../api/types";
import { makeAdvice, makeListing } from "../../test/sellerFixtures";
import {
  alertDetail,
  alertLabel,
  buildListingTerms,
  draftFromListing,
  sameTerms,
  sortAlerts,
} from "./portfolioHelpers";
import { buildSimulatorQuery } from "./sellerHelpers";

describe("portföy kaydı ↔ simülatör", () => {
  it("kayıt forma açılıp değişmeden kaydedilince aynı değerleri verir", () => {
    const listing = makeListing({
      platform: "hepsiburada",
      cost_inc_vat_kurus: 4_512_345,
      target_price_kurus: 123_456_789,
      commission_rate_override: 0.0725,
      commission_includes_vat: false,
      shipping_inc_vat_kurus: 0,
      service_fee_inc_vat_kurus: 1234,
      is_same_day_ship: true,
      return_risk_rate: 0.025,
      min_net_margin: 0.0333,
      strategy_mode: "margin",
      is_refurbished: true,
    });
    const { query, errors } = buildSimulatorQuery(draftFromListing(listing));
    expect(errors).toEqual({});
    // Sunucu, gönderilen değerleri uygulanan tarife olarak geri verir.
    const tariff = {
      ...makeAdvice().applied_tariff,
      commission_includes_vat: query.commission_includes_vat ?? true,
      shipping_inc_vat_kurus: query.shipping_inc_vat_kurus ?? -1,
      service_fee_inc_vat_kurus: query.service_fee_inc_vat_kurus ?? -1,
      is_same_day_ship: query.is_same_day_ship ?? false,
      return_risk_rate: query.return_risk_rate ?? 0,
      min_net_margin: query.min_net_margin ?? 0,
    };
    const terms = buildListingTerms(
      query,
      tariff,
      listing.strategy_mode,
      query.target_price_kurus ?? 0,
    );
    expect(sameTerms(terms, listing)).toBe(true);
    expect(sameTerms({ ...terms, strategy_mode: "fast" }, listing)).toBe(false);
  });

  it("maliyetsiz ve özel komisyonsuz kaydı boş alanlarla açar", () => {
    const draft = draftFromListing(makeListing());
    expect(draft).toMatchObject({
      platform: "",
      cost: "",
      commission: "",
      margin: "",
      target: "51.000,00",
    });
  });

  it("%0 komisyonu boş alana çevirmez", () => {
    expect(
      draftFromListing(makeListing({ commission_rate_override: 0 })).commission,
    ).toBe("0");
  });
});

function makeAlert(
  alertType: string,
  payload: SellerAlertResponse["payload"],
): SellerAlertResponse {
  return {
    id: 1,
    listing_id: 1,
    product_key: "apple_iphone_16_128gb",
    alert_type: alertType,
    severity: "warning",
    payload,
    status: "open",
    created_at: "2026-12-22T09:00:00Z",
    resolved_at: null,
  };
}

describe("uyarı metni", () => {
  it.each([
    [
      "competitor_below_target",
      { competitor_kurus: 4_850_000, target_kurus: 5_000_000, page: "a" },
      "En ucuz rakip 48.500,00 TL, hedefinizin %3,0 altında.",
    ],
    [
      "price_war_below_floor",
      { competitor_kurus: 4_850_000, floor_kurus: 4_900_000, page: "a" },
      "En ucuz rakip 48.500,00 TL, nakit tabanınız 49.000,00 TL.",
    ],
    [
      "target_below_floor",
      { target_kurus: 4_850_000, floor_kurus: 4_900_000 },
      "Hedefiniz 48.500,00 TL, nakit tabanınız 49.000,00 TL.",
    ],
    ["high_scarcity", { scarcity_ratio: 0.75 }, "Kıtlık oranı %75:"],
  ])("%s tutarlarıyla açıklanır", (type, payload, expected) => {
    const alert = makeAlert(type, payload);
    expect(alertDetail(alert)).toContain(expected);
    expect(alertLabel(alert)).not.toBe(type);
  });

  it("önemli uyarıyı öne alır, aynı önemde en yeniyi önde tutar", () => {
    const alerts = (["info", "warning", "critical", "warning"] as const).map(
      (severity, index) => ({
        ...makeAlert("high_scarcity", {}),
        id: 9 - index,
        severity,
      }),
    );
    expect(sortAlerts(alerts).map((alert) => alert.id)).toEqual([7, 8, 6, 9]);
  });

  it("eksik, bozuk veya tanınmayan içerikte uydurma tutar göstermez", () => {
    for (const payload of [
      {},
      { competitor_kurus: "4850000", target_kurus: 5_000_000 },
      { competitor_kurus: 4_850_000, target_kurus: 0 },
    ]) {
      expect(
        alertDetail(makeAlert("competitor_below_target", payload)),
      ).toBeNull();
    }
    const unknown = makeAlert("yeni_tur", { target_kurus: 1 });
    expect(alertDetail(unknown)).toBeNull();
    expect(alertLabel(unknown)).toBe("yeni_tur");
  });
});
