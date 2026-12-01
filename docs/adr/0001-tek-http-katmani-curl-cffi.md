# ADR-0001: Tek Pazaryeri HTTP Katmanı (`curl_cffi`) ve Yerel API İstemcisi İstisnası

- **Durum:** Kabul edildi ve uygulanıyor
- **Tarih:** 2026-09-23 (yerel istemci istisnası: 2026-10-09)
- **İlgili Belgeler:** [Mimari Özeti](../mimari.md) · [Teknik Rehber](../teknik.md) · [Proje Planı](../../proje_plani.md#mimari)

## Bağlam

Trendyol ve Hepsiburada sayfaları standart Python HTTP istemcilerine karşı TLS
parmak izi ve bot korumaları uygular. Öte yandan projede birden fazla modül
(scraper, keşif, bir defalık Cimri alımı, canlı kontrol araçları) dış HTTP
isteği yapabilir; bu isteklerin dağınık biçimde farklı kütüphanelerle atılması
hız sınırı, yönlendirme güvenliği, yanıt boyutu ve ortak süreç kilidi
denetimlerini kırılgan hâle getirir.

## Karar

1. Tüm pazaryeri HTTP istekleri **yalnız** `app/scraper/http.py` içindeki
   `PageClient` üzerinden ve `curl_cffi` (`impersonate="chrome120"`) ile
   yapılır.
2. HTTP katmanı tek noktadan şu güvenlik ve naziklik sınırlarını uygular:
   izinli alan adları, yönlendirme doğrulaması, 3 saniye istek aralığı,
   zaman aşımı, sınırlı tekrar denemesi, 8 MB yanıt gövdesi sınırı ve istek
   bütçesi.
3. `HTTP 401/403/418/429` yanıtları `blocked` kabul edilir; tekrar denenmez,
   veri uydurulmaz ve engel aşma yöntemleri (vekil sunucu, adres döndürme,
   tarayıcı otomasyonu) kullanılmaz.
4. Siteye giden tüm süreçler ortak dosya kilidini (`data/scrape.lock`) paylaşır.
5. **Tek istisna:** `app/ui/api_client.py` yerel Streamlit arayüzünü yerel
   FastAPI sunucusuna bağlamak için `httpx` kullanır; ancak yalnız sabit
   `http://127.0.0.1:8000` adresine gider, yönlendirme izlemez, ortam
   proxy'lerini yok sayar ve zaman aşımı uygular.

## Değerlendirilen Alternatifler

- **Playwright / Selenium (başsız tarayıcı):** Kurulum ve bellek maliyeti
  yüksek, 392 sayfalık periyodik turlarda yavaş ve engel aşma yaklaşımına
  yakındır; elendi.
- **`requests` veya genel `httpx` kullanımı:** Pazaryerlerinde TLS parmak izi
  nedeniyle engellenme riski yüksek ve her modülde farklı ayar sapması
  doğurur; elendi.
- **GitHub Actions bulut makinelerinden toplama:** 6 Ekim ve 22 Ekim
  denemelerinde Trendyol bulut IP'lerine `HTTP 403` döndürdü; engel aşılmadığı
  için toplama yerel Windows makinesinde bırakıldı.

## Sonuçlar ve Kanıtlar

- **Artılar:** Tüm dış ağ politikası tek dosyada denetlenir; SSRF, aşırı
  istek ve eşzamanlı çalışma riski azaltılır. `tests/test_http.py` ve
  `tests/test_api_client.py` bu sözleşmeyi otomatik olarak denetler.
- **Bedeller:** Dış toplama kullanıcının yerel ev internetine bağlıdır; yeni
  bir pazaryeri eklendiğinde izinli alan adı listesi ve yeni scraper modülü
  kontrollü biçimde güncellenmelidir.
