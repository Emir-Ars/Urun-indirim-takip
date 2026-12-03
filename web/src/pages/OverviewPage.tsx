import { PlaceholderPage } from "./PlaceholderPage";

export function OverviewPage() {
  return (
    <PlaceholderPage
      stepLabel="Faz B · Adım B.2"
      title="Piyasa Nabzı ve Katalog"
      description="Ana sayfa KPI şeridi, fırsat vitrini ve URL ile senkronize telefon kataloğu bir sonraki adımda eklenecek."
      plannedItems={[
        "Etkin telefon, teklif, tükendi, doğrulanamadı ve bayat sayılarını gösteren KPI şeridi",
        "En Çok Düşenler ve 30 Günlük Dibe En Yakınlar fırsat vitrini",
        "Filtrelenebilir katalog tablosu/kartları, karşılaştırma sepeti ve UTF-8 BOM CSV indirme",
      ]}
    />
  );
}
