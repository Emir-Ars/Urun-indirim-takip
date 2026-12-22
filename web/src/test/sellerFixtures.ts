/**
 * Satıcı paneli testleri için sözleşmeye uygun örnek API cevapları.
 */

import type {
  JobResponse,
  OfferWithOutlierResponse,
  SellerBandResponse,
  SellerEconomicsResponse,
  SellerListingResponse,
  SellerOverviewResponse,
  SellerPricingAdviceResponse,
} from "../api/types";

export const SELLER_PRODUCT = {
  product_id: 7,
  product_key: "apple_iphone_16_128",
  brand: "Apple",
  model: "iPhone 16",
  storage_gb: 128,
  active: true,
};

export const SECOND_PRODUCT = {
  product_id: 8,
  product_key: "samsung_galaxy_s25_256",
  brand: "Samsung",
  model: "Galaxy S25",
  storage_gb: 256,
  active: true,
};

export function makeOffer(
  overrides: Partial<OfferWithOutlierResponse> = {},
): OfferWithOutlierResponse {
  return {
    run_id: 90,
    listing_id: "ty-1",
    product_id: 7,
    platform: "trendyol",
    platform_name: "Trendyol",
    platform_active: true,
    url: "https://www.trendyol.com/apple/iphone-16-p-1",
    offer_url: null,
    color: "Siyah",
    listing_active: true,
    checked_at: "2026-12-21T07:10:00Z",
    outcome: "offer",
    current_price: 5_000_000,
    original_price: null,
    seller_name: "Satıcı A",
    seller_rating: 9.5,
    seller_rating_scale: 10,
    stock_status: "Stokta Var",
    error_code: null,
    is_outlier: false,
    outlier_reason: null,
    ...overrides,
  };
}

function economics(
  priceKurus: number,
  withCost: boolean,
): SellerEconomicsResponse {
  return {
    price_kurus: priceKurus,
    commission_kurus: Math.round(priceKurus * 0.07),
    shipping_kurus: 9834,
    service_fee_kurus: 1319,
    withholding_kurus: Math.round(priceKurus * 0.0083),
    net_payout_kurus: Math.round(priceKurus * 0.92) - 11153,
    net_profit_ex_vat_kurus: withCost ? 210_000 : null,
    net_margin_pct: withCost ? 0.05 : null,
    cash_surplus_kurus: withCost ? 260_000 : null,
  };
}

function band(
  strategy: SellerBandResponse["strategy"],
  priceKurus: number,
  rank: number,
  withCost: boolean,
): SellerBandResponse {
  return {
    strategy,
    recommended_price_kurus: priceKurus,
    diff_vs_target_kurus: null,
    economics: economics(priceKurus, withCost),
    breakdown: {
      anchor_kurus: 4_980_000,
      scarcity_premium_kurus: 25_000,
      drop_risk_adjustment_kurus: -15_000,
      volatility_buffer_kurus: 8_000,
      gap_recovery_kurus: 0,
      positioning_kurus: -1_100,
      raw_kurus: priceKurus - 99,
    },
    position: {
      price_kurus: priceKurus,
      rank,
      total_active_competitors: 4,
      cheaper_count: rank - 1,
      diff_vs_min_kurus: priceKurus - 4_950_000,
      diff_vs_min_pct: (priceKurus - 4_950_000) / 4_950_000,
    },
    rationale: `${strategy} gerekçesi: medyana yakın durur.`,
  };
}

export function makeAdvice(
  options: {
    withCost?: boolean;
    withTarget?: boolean;
    riskState?: "preview" | "insufficient_data" | "unavailable";
    noBands?: boolean;
    product?: typeof SELLER_PRODUCT;
  } = {},
): SellerPricingAdviceResponse {
  const withCost = options.withCost ?? false;
  const riskState = options.riskState ?? "preview";
  return {
    product: options.product ?? SELLER_PRODUCT,
    state: "offer",
    applied_tariff: {
      platform: null,
      tariff_key: "default",
      commission_rate: 0.07,
      commission_includes_vat: true,
      effective_commission_rate: 0.07,
      shipping_inc_vat_kurus: 9834,
      service_fee_inc_vat_kurus: 1200,
      is_same_day_ship: false,
      return_risk_rate: 0,
      min_net_margin: 0,
      vat_rate: 0.2,
      withholding_rate: 0.01,
    },
    market_summary: {
      platform: null,
      p1_kurus: 4_950_000,
      p2_kurus: 5_000_000,
      p_med_kurus: 5_050_000,
      low_30d_kurus: 4_800_000,
      high_30d_kurus: 5_400_000,
      volatility_30d: 1.4,
      scarcity_ratio: 0.4,
      clean_count: 3,
      outlier_count: 1,
      platform_low_10d: [
        {
          platform: "trendyol",
          platform_name: "Trendyol",
          low_10d_kurus: 4_850_000,
          observations: 12,
          period_started_at: "2026-12-11T07:00:00Z",
          period_ended_at: "2026-12-21T07:10:00Z",
        },
        {
          platform: "hepsiburada",
          platform_name: "Hepsiburada",
          low_10d_kurus: 4_900_000,
          observations: 9,
          period_started_at: "2026-12-11T07:00:00Z",
          period_ended_at: "2026-12-21T07:10:00Z",
        },
      ],
    },
    offers: [
      makeOffer({ listing_id: "ty-1", current_price: 4_950_000 }),
      makeOffer({
        listing_id: "ty-2",
        current_price: 5_100_000,
        seller_name: "Satıcı B",
      }),
      makeOffer({
        listing_id: "hb-1",
        platform: "hepsiburada",
        platform_name: "Hepsiburada",
        current_price: 5_000_000,
        seller_name: "HB Mağaza",
        color: "Beyaz",
      }),
      makeOffer({
        listing_id: "hb-2",
        platform: "hepsiburada",
        platform_name: "Hepsiburada",
        current_price: 3_900_000,
        seller_name: "Ucuzcu",
        is_outlier: true,
        outlier_reason: "ratio_low",
      }),
      makeOffer({
        listing_id: "hb-3",
        platform: "hepsiburada",
        platform_name: "Hepsiburada",
        outcome: "sold_out",
        current_price: null,
        seller_name: null,
      }),
    ],
    breakeven: {
      floor_econ_kurus: withCost ? 4_700_000 : null,
      floor_cash_kurus: withCost ? 4_650_000 : null,
      target_economics: options.withTarget
        ? economics(5_299_999, withCost)
        : null,
    },
    bands: options.noBands
      ? null
      : {
          fast: band("fast", 4_989_999, 2, withCost),
          balanced: band("balanced", 5_049_999, 3, withCost),
          margin: band("margin", 5_199_999, 4, withCost),
        },
    recommended_strategy: "balanced",
    confidence: {
      score: 72,
      level: "medium",
      c_n: 0.63,
      c_fresh: 0.9,
      c_disp: 0.8,
      c_plat: 1,
      c_hist: 1,
    },
    risk_signal:
      riskState === "preview"
        ? {
            state: "preview",
            reasons: [],
            probability: 0.34,
            baseline_probability: 0.13,
            baseline_diff: 0.21,
            natural_frequency_out_of_10: 3,
            natural_frequency_text:
              "Benzer 10 durumun yaklaşık 3'inde piyasa dibi 7 günde %5+ düştü (gölge ön izleme).",
            anchor_day: "2026-12-20",
            target_start: "2026-12-21",
            target_end: "2026-12-27",
            is_shadow_preview: true,
          }
        : {
            state: riskState,
            reasons:
              riskState === "insufficient_data"
                ? ["history_below_30"]
                : ["shadow_read_error"],
            probability: null,
            baseline_probability: null,
            baseline_diff: null,
            natural_frequency_out_of_10: null,
            natural_frequency_text: null,
            anchor_day: null,
            target_start: null,
            target_end: null,
            is_shadow_preview: true,
          },
    warnings: [
      {
        code: "ten_day_rule_reference",
        severity: "info",
        message: "10 günlük en düşük fiyat Trendyol'da 48.500,00 TL.",
      },
      {
        code: "credit_threshold_40k",
        severity: "info",
        message: "Fiyat 40.000 TL üzerinde; taksit sınırı uygulanabilir.",
      },
      ...(withCost
        ? [
            {
              code: "price_war_below_floor" as const,
              severity: "critical" as const,
              message: "En ucuz rakip nakit tabanınızın altında satıyor.",
            },
          ]
        : [
            {
              code: "cost_missing" as const,
              severity: "info" as const,
              message: "Maliyet girilmedi; kâr hesaplanmadı.",
            },
          ]),
    ],
    generated_at: "2026-12-21T07:30:00Z",
    currency: "TRY",
  };
}

export function makeOverview(): SellerOverviewResponse {
  return {
    items: [
      {
        product: SECOND_PRODUCT,
        state: "sold_out",
        market_min_kurus: null,
        market_median_kurus: null,
        recommended_fast_kurus: null,
        recommended_balanced_kurus: null,
        recommended_margin_kurus: null,
        scarcity_ratio: 0.85,
        active_competitor_count: 0,
        outlier_count: 0,
        drop_probability: null,
        shadow_state: "insufficient_data",
        shadow_reasons: ["history_below_30"],
        natural_frequency_out_of_10: null,
        confidence_score: 20,
        confidence_level: "low",
        platform_low_10d: null,
        warning_codes: ["no_active_competitors", "stale_data"],
        is_stale: true,
        checked_at: "2026-12-19T07:00:00Z",
      },
      {
        product: SELLER_PRODUCT,
        state: "offer",
        market_min_kurus: 4_950_000,
        market_median_kurus: 5_050_000,
        recommended_fast_kurus: 4_989_999,
        recommended_balanced_kurus: 5_049_999,
        recommended_margin_kurus: 5_199_999,
        scarcity_ratio: 0.4,
        active_competitor_count: 4,
        outlier_count: 1,
        drop_probability: 0.62,
        shadow_state: "preview",
        shadow_reasons: [],
        natural_frequency_out_of_10: 6,
        confidence_score: 72,
        confidence_level: "medium",
        platform_low_10d: 4_850_000,
        warning_codes: ["high_drop_risk", "credit_threshold_40k"],
        is_stale: false,
        checked_at: "2026-12-21T07:10:00Z",
      },
    ],
    totals: {
      total_products: 2,
      ready_advice_count: 1,
      high_drop_risk_count: 1,
      high_scarcity_count: 1,
      stale_count: 1,
    },
    generated_at: "2026-12-21T07:30:00Z",
    currency: "TRY",
  };
}

export function makeListing(
  overrides: Partial<SellerListingResponse> = {},
): SellerListingResponse {
  return {
    id: 1,
    version: 1,
    product: SELLER_PRODUCT,
    platform: null,
    target_price_kurus: 5_100_000,
    cost_inc_vat_kurus: null,
    commission_rate_override: null,
    commission_includes_vat: true,
    shipping_inc_vat_kurus: 9834,
    service_fee_inc_vat_kurus: 1200,
    is_same_day_ship: false,
    return_risk_rate: 0,
    min_net_margin: 0,
    strategy_mode: "balanced",
    is_refurbished: false,
    created_at: "2026-12-22T08:00:00Z",
    updated_at: "2026-12-22T08:00:00Z",
    ...overrides,
  };
}

export function makeJob(overrides: Partial<JobResponse> = {}): JobResponse {
  return {
    id: "0f8fad5b-d9cb-469f-a165-70867728950e",
    job_type: "onboard_product",
    status: "queued",
    stage: "queued",
    progress_pct: 0,
    attempt: 0,
    max_attempts: 3,
    cancel_requested: false,
    target: {
      brand: "Oppo",
      model: "Reno 12",
      storage_gb: 256,
      network: null,
      exclude_terms: [],
    },
    result: null,
    error: null,
    created_at: "2026-12-22T09:59:50Z",
    started_at: null,
    completed_at: null,
    ...overrides,
  };
}
