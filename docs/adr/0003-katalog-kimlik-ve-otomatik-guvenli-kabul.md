# ADR-0003: Kimlik Doğrulama Sözleşmesi ve Haftalık Keşifte Otomatik Güvenli Kabul

- **Durum:** Kabul edildi ve uygulanıyor
- **Tarih:** 2026-09-27 (otomatik güvenli kabul: 2026-10-14 / 2026-10-19; Trendyol renk seçici kuralı: 2026-10-22)
- **İlgili Belgeler:** [Mimari Özeti](../mimari.md) · [Teknik Rehber — Kimlik Kuralları](../teknik.md#kimlik-kuralları) · [Proje Planı](../../proje_plani.md#3-ürün-kapsamı-ve-kimlik-kuralları)

## Bağlam

Trendyol ve Hepsiburada'da satıcıların girdiği ürün başlıkları ve özellik
alanları tutarsızdır: aksesuarlar, yenilenmiş ("Yenilio Outlet") cihazlar, yurt
dışı sürümler, yanlış kapasite etiketleri veya farklı model adları (ör. iPhone
16e sayfalarının "iPhone 16" filtresinde çıkması) aynı arama sonuçlarında yer
alır. Başlangıçta yeni keşif adaylarının tarayıcıda tek tek elle doğrulanması
günler alıyor, ancak zayıf bir otomatik kabul kuralı da yanlış ürünü kataloğa
sokarak sessiz fiyat bozulması yaratabiliyordu.

## Karar

1. **Tek ürün tanımı:** Ürün = `marka + tam model + depolama kapasitesi`.
   RAM ve garanti türü ürünü bölmez. Yeni telefon Python kodu değişmeden
   `config/discovery.json` üzerinden eklenir.
2. **Ortak kimlik motoru:** Keşif ve scraper aynı doğrulama kuralını
   (`app/scraper/parsing.py → identify`) kullanır. Başlık ile yapısal kapasite
   çelişiyorsa, dışlanan ifade (`exclude_terms`, yenilenmiş, ikinci el, yurt
   dışı, aksesuar) varsa veya açık 5G hedefte yapısal ağ açık 4G/4.5G diyorsa
   sayfa reddedilir.
3. **Otomatik güvenli kabul:** Pazar 14:00 haftalık keşfi, aynı ürün koduna
   bağlı tam kimlik kanıtı (model, marka, kapasite, renk, yeni telefon
   kategorisi, `NewCondition`, gerekiyorsa ağ) bulunan adayları atomik olarak
   `config/catalog.json` dosyasına ekler. Eksik veya çelişkili adaylar
   gerekçeleriyle raporlanır ve dışarıda bırakılır.
4. **Değişmez bağlar ve emeklilik kaydı:** Katalog kimlikleri yeniden
   kullanılmaz, görülmeyen kayıtlar silinmez, pasif kayıt kendiliğinden
   açılmaz. Kalıcı kaldırılan bağlantının eski ürün bağı `config/discovery.json`
   `retired_listing_bindings` alanında korunur; başka ürüne taşınamaz.
5. **Canlı kanıt şartı:** Kimlik kuralı değişiklikleri yalnız canlıda görülen
   gerçek bir örnekle ve regresyon testiyle yapılır.

## Değerlendirilen Alternatifler

- **Her adayı tarayıcıda elle doğrulama:** Sürdürülebilir değil; 14 Ekim
  kararıyla rutin iş olmaktan çıkarıldı.
- **Pazaryeri arama filtrelerine güvenme:** Satıcı girişli model/garanti
  alanları güvenilmez olduğu için filtreler yalnız arama daraltma amaçlı
  kullanılır; kimliği her zaman bizim ortak kontrolümüz belirler.
- **Süre dolunca otomatik kabul veya şüpheli adayı uyarı ile ekleme:** Yanlış
  eşleşme bir kez veritabanına girerse hem fiyat grafiğini hem ML etiketlerini
  zehirler; elendi.

## Sonuçlar ve Kanıtlar

- **Artılar:** Haftalık keşif insan müdahalesi olmadan güvenli biçimde yeni
  doğrulanmış sayfalar ekler; reddedilen adaylar denetlenebilir gerekçelerle
  raporda görünür.
- **Bedeller:** Eksik yapısal alan taşıyan bazı geçerli sayfalar muhafazakâr
  biçimde dışarıda kalabilir; katalog tüm pazaryerinin eksiksiz listesi değil,
  doğrulanmış takip kümesidir.
