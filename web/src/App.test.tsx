import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import App from "./App";

describe("App", () => {
  it("Türkçe başlığı gösterir", () => {
    render(<App />);
    expect(
      screen.getByRole("heading", { level: 1, name: "Telefon Fiyat Takibi" }),
    ).toBeInTheDocument();
  });
});
