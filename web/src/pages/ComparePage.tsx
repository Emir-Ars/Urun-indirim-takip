import { PlaceholderPage } from "./PlaceholderPage";

export function ComparePage() {
  return (
    <PlaceholderPage
      stepLabel="Faz B · Adım B.4"
      title="Karşılaştırma Stüdyosu"
      description="2 ile 4 telefonu tek /api/v1/compare isteğiyle yan yana karşılaştırma ekranı B.4 adımında eklenecek."
      plannedItems={[
        "URL (?keys=a,b,c) ile paylaşılabilen 2–4 telefon seçici",
        "Güncel fiyat, 30g dip/zirve, değişkenlik ve kazanan platform özet kartları",
        "TL ve Baz=100 (Normalize) geçişli çoklu fiyat geçmişi grafiği",
      ]}
    />
  );
}
