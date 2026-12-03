import { Link, useParams } from "react-router";

import { PlaceholderPage } from "./PlaceholderPage";

export function ProductDetailPage() {
  const { productKey } = useParams();

  return (
    <PlaceholderPage
      stepLabel="Faz B · Adım B.3"
      title="Telefon Detayı"
      description="Seçili telefonun en ucuz teklifi, platform karşılaştırması, ECharts fiyat geçmişi grafikleri ve bağımsız tahmin kartı B.3 adımında eklenecek."
      plannedItems={[
        "İki kolonlu hero alanı: güncel fiyat, TL/% fark, 30g dip–zirve konum çubuğu ve Trendyol vs Hepsiburada özeti",
        "Kendi fiyat geçmişimiz ve ayrı Cimri 1 yıllık piyasa geçmişi (Apache ECharts)",
        "Bağımsız tahmin kartı (5 Ocak 2027 gölge mod kapısı) ve satıcı/sayfa tablosu",
      ]}
      extra={
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border-subtle pt-4 text-sm">
          <span className="text-ink-muted">
            Ürün anahtarı:{" "}
            <code className="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-xs text-ink">
              {productKey ?? "—"}
            </code>
          </span>
          <Link to="/" className="font-medium text-accent hover:underline">
            Genel Bakışa Dön
          </Link>
        </div>
      }
    />
  );
}
