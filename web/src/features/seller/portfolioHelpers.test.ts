import { describe, expect, it } from "vitest";

import { makeAdvice, makeListing } from "../../test/sellerFixtures";
import {
  buildListingTerms,
  draftFromListing,
  sameTerms,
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
