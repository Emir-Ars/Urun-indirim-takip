import { PlaceholderPage } from "./PlaceholderPage";

export function SystemPage() {
  return (
    <PlaceholderPage
      stepLabel="Faz B · Adım B.4"
      title="Sistem ve API Sağlığı"
      description="Canlı /health ve /livez durumu, son 20 toplama turu grafiği, API yanıt süreleri ve teslim bilgileri B.4 adımında eklenecek."
      plannedItems={[
        "Son 20 toplama turunun teklif/tükendi/hata dağılımı (ECharts)",
        "API istek metrikleri (/api/v1/metrics): ortalama/p95 gecikme ve 304 ETag isabet oranı",
        "Teslim kopyası bilgileri (/api/v1/delivery) ve salt okunur rol doğrulaması",
      ]}
    />
  );
}
