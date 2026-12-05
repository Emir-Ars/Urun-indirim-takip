import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { ListingResponse } from "../../api/types";
import { ListingsTable } from "./ListingsTable";
import { OFFER_LINK_NOTE } from "./productHelpers";

const BASE: ListingResponse = {
  run_id: 133,
  listing_id: "hepsiburada_hbcv00004x9zch",
  product_id: 1,
  platform: "hepsiburada",
  platform_name: "Hepsiburada",
  platform_active: true,
  url: "https://www.hepsiburada.com/apple-iphone-15-128-gb-siyah-p-HBCV00004X9ZCH",
  offer_url:
    "https://www.hepsiburada.com/apple-iphone-15-128-gb-siyah-p-HBCV00004X9ZCH?magaza=CEP+FIRSAT",
  color: "Siyah",
  listing_active: true,
  checked_at: "2026-12-04T07:00:16Z",
  outcome: "offer",
  current_price: 5599900,
  original_price: null,
  seller_name: "CEP FIRSAT",
  seller_rating: 9.7,
  seller_rating_scale: 10,
  stock_status: "Stokta Var",
  error_code: null,
};

describe("ListingsTable", () => {
  it("bağlantının ölçüm anındaki satıcıyı açtığını açıklar", () => {
    render(
      <ListingsTable
        productKey="apple_iphone_15_128gb"
        bestListingId={BASE.listing_id}
        checks={[
          BASE,
          {
            ...BASE,
            listing_id: "hepsiburada_hbcv00004x9zct",
            url: "https://www.hepsiburada.com/x-p-HBCV00004X9ZCT",
            offer_url: null,
            outcome: "sold_out",
            current_price: null,
            seller_name: null,
            stock_status: "Tükendi",
          },
        ]}
      />,
    );

    expect(
      screen.getByText(/Kontrol saatinde ölçülen satıcıyı açar/),
    ).toHaveTextContent(OFFER_LINK_NOTE);

    const sellerLink = screen.getByRole("link", {
      name: /hepsiburada_hbcv00004x9zch/,
    });
    expect(sellerLink).toHaveAttribute("href", BASE.offer_url);
    expect(sellerLink).toHaveAttribute(
      "title",
      `Ölçülen satıcı: CEP FIRSAT · 04.12.2026 10:00 (İstanbul). ${OFFER_LINK_NOTE}`,
    );

    const pageLink = screen.getByRole("link", {
      name: /hepsiburada_hbcv00004x9zct/,
    });
    expect(pageLink).toHaveAttribute(
      "title",
      "Pazaryeri ürün sayfası açılır; o anki varsayılan satıcı görünür.",
    );
  });
});
