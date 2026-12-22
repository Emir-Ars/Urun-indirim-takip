# Sistem Mimarisi Özeti

Bu belge, **Akıllı Telefon İndirim Takip ve Tahmin Sistemi**'nin mimarisini,
veri akışını, güvenlik katmanlarını, kalıcı mühendislik kararlarını ve bilinen
sınırlarını teknik ekip ile portföy inceleyicileri için tek sayfada özetler.

- Güncel kapsam sayıları ve model ölçümleri: [README.md](../README.md#-güncel-kapsam)
- Ayrıntılı komutlar, sözleşmeler ve hata kodları: [docs/teknik.md](teknik.md) · [docs/ml_teknik.md](ml_teknik.md) · [docs/docker_teknik.md](docker_teknik.md)
- Kalıcı kararlar ve açık işler: [proje_plani.md](../proje_plani.md)
- Uygulama ve CI geçmişi: [docs/gecmis.md](gecmis.md)

## 1. İki Ortamlı Sistem Sınırı

Sistem birbirinden yalıtılmış iki çalışma ortamından oluşur:

1. **Canlı Windows Kaynak Sistemi (yazma + zamanlama):** Trendyol ve
   Hepsiburada'dan fiyat/stok toplar (10:00 ve 22:00), haftalık keşifle
   kataloğu günceller (Pazar 14:00), günlük gölge tahmini kaydeder (11:00) ve
   PostgreSQL 17 (`fiyat_takip`) veritabanını besler.
2. **Docker Teslim Kopyası (salt okunur sunum):** Kaynak sistemden `Export`
   ile alınan SHA-256 doğrulamalı veri + model + gölge kayıt paketini ayrı bir
   PostgreSQL + FastAPI + web ağ geçidi (React arayüzü) yığınına yükler ve
   yalnız `http://127.0.0.1:8503` üzerinden sunar. Dış internete çıkmaz, scraping
   yapmaz ve canlı veritabanına dokunmaz.

## 2. Uçtan Uca Veri Akışı

```mermaid
flowchart TB
    subgraph kaynak["Canlı Windows Kaynak Sistemi"]
        D["config/discovery.json (hedefler)"] --> K["app/discovery (haftalık keşif)"]
        K -->|"Otomatik güvenli kabul"| C["config/catalog.json (doğrulanmış katalog)"]
        C --> T["app/collection (10:00 / 22:00 tur)"]
        T -->|"app/scraper/http.py (curl_cffi + scrape.lock)"| P["Trendyol / Hepsiburada"]
        T -->|"Tek yazma kanalı"| DB[("PostgreSQL 17 (fiyat_takip)")]
        J["app/worker (telefon ekleme işleri)"] -->|"Alt süreç: tek hedef"| K
        J -->|"Alt süreç: --prefix"| T
        CM["app/market_history (bir defalık Cimri)"] -->|"Ayrı tablo: market_history"| DB
        DB -->|"Salt okunur snapshot (fiyat_takip_api)"| ML["app/ml (11:00 gölge tahmin)"]
        ML -->|"Değişmez JSONL + SHA-256 manifest"| SH["data/ml/golge/"]
    end

    subgraph sunum["Yerel veya Docker Teslim Sunumu (Salt Okunur)"]
        DB -->|"Export → Prepare (şema + SHA-256)"| DDB[("Docker PostgreSQL 17")]
        SH -->|"Paket içinde salt okunur"| API["FastAPI (127.0.0.1:8000)"]
        DDB -->|"fiyat_takip_api (REPEATABLE READ READ ONLY)"| API
        API -->|"İzinli yol ve yöntemler (HTTPX, sabit hedef)"| GW["Web ağ geçidi · app/web_gateway.py"]
        GW -->|"web/dist + CSP · Docker'da 127.0.0.1:8503"| UI["React web arayüzü (tarayıcı)"]
    end
```

Kullanıcı arayüzde ürün seçtiğinde veya filtrelediğinde **hiçbir zaman canlı
scraping veya model eğitimi çalışmaz**; arayüz yalnızca önceden toplanmış
veritabanı kayıtlarını ve manifestle doğrulanmış tahmin kayıtlarını salt okunur
API üzerinden okur.

## 3. Modül ve Sorumluluk Sınırları

Her paket tek bir sorumluluğa sahiptir; katmanlar arası yasaklı geçişler
otomatik testlerle (`tests/test_http.py`, `tests/test_api_client.py`,
`tests/test_web_gateway.py`, `tests/test_api.py`) korunur.

| Katman | Paket / Dosya | Sorumluluk | Yasaklı / Korunan Sınır |
|---|---|---|---|
| HTTP istemcisi | `app/scraper/http.py` | Pazaryeri HTTP'si (`curl_cffi`, `chrome120`), alan adı izin listesi, 3 sn aralık, 8 MB yanıt sınırı, yönlendirme/bütçe kontrolü | Başka hiçbir `app/` modülü pazaryerine HTTP isteği atamaz; proxy/engel aşımı yoktur |
| Scraper | `app/scraper/` | `fetch(listing) -> PriceObservation`; ortak kimlik doğrulaması (`parsing.py`), TRY kuruş tam sayı, UTC zaman, Pydantic V2 strict | SQL, dosya yazma veya ML içermez; her site kendi modülündedir |
| Keşif | `app/discovery/` | Hedeflerden aday toplama, kimlik kanıtıyla otomatik güvenli kabul, atomik `catalog.json` yazımı | Fiyat/stok turu yapmaz; mevcut pasif kaydı kendiliğinden açmaz |
| Toplama | `app/collection/` | Katalogla scraper ve DB'yi bağlar; `data/scrape.lock` kilidi, tur sonu `network` tekrar denemesi, `runs.jsonl` özet kaydı | Aynı anda iki canlı süreç siteye çıkamaz |
| İş kuyruğu worker'ı | `app/worker/` | Kuyruktaki telefon ekleme/yenileme işini alır; keşif ve toplama komutlarını alt süreçte sırayla çalıştırır, ilerleme ve sonucu yazar. Yeni turda veya portföy değişince satıcı uyarılarını eşitler | Siteye kendisi istek atmaz; yalnız `fiyat_takip_seller` rolüyle `scrape_jobs` ve `seller_alerts` yazar; zamanlanmış tur saatlerine yakın iş başlatmaz. Yerel web betiği siteyle birlikte açar |
| Veritabanı | `app/database/` | Numaralı değişmez SQL migration'lar (`001..006`), `psycopg` 3 ham SQL, `CHECK` ve kısmi benzersizlik kısıtları, `read.py` / `ml_data.py` | ORM yoktur; uygulanmış migration dosyası tek bayt bile değiştirilmez |
| Cimri geçmişi | `app/market_history/` | Bir defalık 1 yıllık Cimri geçmişi aktarımı (`market_history` tablosu) | Kendi fiyat serisiyle (`listing_checks`) birleştirilmez; düzenli çekim yoktur |
| Yerel API | `app/api/` | FastAPI (`127.0.0.1:8000`), 1–4 bağlantılık havuz, `/livez`, `/health`, ürün/özet/geçmiş/tur/tahmin uçları, satıcı portföyü ve iş kuyruğu uçları, `X-Request-ID`, güvenlik başlıkları | Piyasa verisi yalnız `fiyat_takip_api` (SELECT) rolüyle, `REPEATABLE READ READ ONLY` okunur. Yazma yalnız `006` tablolarına, ayrı havuz ve `fiyat_takip_seller` rolüyle; her istekte rol + şema denetimi |
| Web arayüzü | `web/`, `app/web_gateway.py` | React 19 + TypeScript uygulaması (Genel Bakış, telefon detayı, Karşılaştır, Sistem), ECharts grafikleri, UTF-8 BOM CSV indirme; ağ geçidi derlenmiş dosyaları CSP ile sunar ve API isteklerini iletir | Veritabanına bağlanmaz; ağ geçidi yalnız sabit `http://127.0.0.1:8000` hedefine gider, yönlendirme izlemez; yazma yalnız satıcı/iş yollarında ve yerel sayfadan (`Host`/`Origin`) kabul edilir |
| Yedek ekran | `app/ui/` | Streamlit uygulaması (bu bilgisayarda 8501), Altair grafikleri | Docker'da çalıştırılmaz; `api_client.py` yalnız sabit `http://127.0.0.1:8000` hedefine gider |
| ML & Gölge Mod | `app/ml/` | Veri görüntüsü (`snapshot`), `y_sabit`/`y_izlenen` etiketleme, ortak girdiler, ileri yürüyen bölme, dondurulmuş `R2 + Platt` gölge kaydı ve değerlendirme, SVG güvenilirlik grafiği | 5 Ocak 2027 kesin değerlendirmesine kadar model, özellik ve ML paketleri dondurulmuştur; gerçek olasılık gösterimi kapalıdır |
| Docker Teslim | `app/delivery/`, `compose.yaml`, `Dockerfile`, `scripts/teslim.ps1` | Paket `Export` / `verify` / `Prepare` / `Start` / `Stop` / `Rollback`, ayrı DB ve parola yönetimi | Canlı `pgpass.conf` ve canlı DB'ye yazma yasağı sürer |
| İşletim Araçları | `tools/` | Salt okunur sağlık (`ops_health.py`), ML model kartı (`ml_model_card.py`), gölge sağlık (`ml_shadow_health.py`), belge (`doc_check.py`) ve yapay Docker kabulü (`docker_check.py`) | Canlı iş yürütmez (yalnız `live_scraper_check.py` kilitli hedefli okuma yapar) |

## 4. Güvenlik ve Veri Bütünlüğü Katmanları

- **Veritabanı rol izolasyonu:** API ve ML okuma yolları yalnız `SELECT`
  yetkili `fiyat_takip_api` rolünü kullanır. Bağlantı `default_transaction_read_only=on`
  ile açılır; API her istekte (`validate_readiness`) rolün süper kullanıcı,
  yazma veya nesne oluşturma yetkisi olmadığını, sekiz temel tablo/görünümün
  mevcut olduğunu doğrular ve sorguyu `REPEATABLE READ READ ONLY` + `statement_timeout = 5s`
  (ML veri okumasında `60s`) içinde çalıştırır.
- **Sır ve parola koruması:** Canlı ve test parolaları yalnız
  `%APPDATA%\postgresql\pgpass.conf` dosyasındadır. Docker teslim kopyasında
  yalnız o kopyaya özel parolalar yerel gizli dosyalarda üretilip Compose
  `secrets` ile bağlanır; API konteyner içinde `0600` izinli geçici `PGPASSFILE`
  kullanır. Parolalar imaja, Git'e, paket manifestine, bağlantı adresine veya
  API hata/log çıktılarına yazılmaz.
- **Konteyner ve ağ yalıtımı:** Docker'da yalnız `127.0.0.1:8503 → 8501`
  yayımlanır; `db` ve `api` dış porta açılmaz. `ui` servisi (web ağ geçidi)
  `network_mode: service:api` ile API ağ alanını paylaşır, böylece ağ geçidinin
  sabit `http://127.0.0.1:8000` hedefi bozulmaz ve tarayıcı tek kaynakla
  konuşur (CORS gerekmez). `api` ve `ui`
  `10001:10001` kullanıcısı, salt okunur kök dosya sistemi, `noexec,nosuid,nodev`
  `/tmp`, `cap_drop: [ALL]`, `no-new-privileges:true`, `init: true` ve bellek/PID
  sınırlarıyla çalışır.
- **Fiyat karşılaştırma ve kimlik dürüstlüğü:** İki tur arasındaki fiyat değişimi
  yalnız **cevap veren sayfa kümesi eşleştiğinde** (`comparable_with_previous`)
  hesaplanır; okuma hatası veya sonradan eklenen ucuz bir sayfa sahte fiyat
  düşüşü üretmez. Tek bir satıcıda bozuk fiyat görülürse sayfa atlanmaz, `parse`
  hatası verilir.
- **ML ön kayıt ve veri sızıntısı koruması:** Tüm değerlendirme eşikleri sonuç
  görülmeden ön kayıt altına alınmıştır. Dondurulan `R2 + Platt` modeli yalnız
  manifest SHA-256 ve birebir kütüphane sürüm kontrolü geçerse yüklenir; saklı
  test tek kez açılmıştır. Gölge tahminler değişmez dosyalara yazılır ve gösterim
  kapısı yalnız 5 Ocak 2027 kesin raporuyla açılabilir.

## 5. Mimari Karar Kayıtları (ADR)

Projenin temel mühendislik seçimleri, elenen alternatifleri ve sonuçlarıyla
birlikte kısa ADR kayıtlarında belgelenmiştir:

| No | Karar | Belge |
|---|---|---|
| ADR-0001 | Tek pazaryeri HTTP katmanı (`curl_cffi`) ve yerel API istemcisi istisnası | [0001-tek-http-katmani-curl-cffi.md](adr/0001-tek-http-katmani-curl-cffi.md) |
| ADR-0002 | ORM yerine ham SQL + numaralı migration ve salt okunur API rolü | [0002-ham-sql-ve-salt-okunur-api-rolu.md](adr/0002-ham-sql-ve-salt-okunur-api-rolu.md) |
| ADR-0003 | Kimlik doğrulama sözleşmesi ve haftalık keşifte otomatik güvenli kabul | [0003-katalog-kimlik-ve-otomatik-guvenli-kabul.md](adr/0003-katalog-kimlik-ve-otomatik-guvenli-kabul.md) |
| ADR-0004 | ML'de `y_sabit` sabit kapsam hedefi ve Cimri / kendi seri ayrımı | [0004-ml-y-sabit-kapsam-ve-cimri-ayrimi.md](adr/0004-ml-y-sabit-kapsam-ve-cimri-ayrimi.md) |
| ADR-0005 | Gölge mod, dondurulmuş `R2 + Platt` ve 5 Ocak 2027 gösterim kapısı | [0005-golge-mod-ve-bes-ocak-gosterim-kapisi.md](adr/0005-golge-mod-ve-bes-ocak-gosterim-kapisi.md) |
| ADR-0006 | Docker tesliminde ağ paylaşımı (`service:api`), Compose secrets ve kopya yalıtımı | [0006-docker-teslim-ag-yalitimi-ve-secrets.md](adr/0006-docker-teslim-ag-yalitimi-ve-secrets.md) |
| ADR-0007 | React web arayüzü ve tek kaynaklı web ağ geçidi | [0007-modern-web-spa-ve-gateway-mimarisi.md](adr/0007-modern-web-spa-ve-gateway-mimarisi.md) |

## 6. Bilinen Sınırlar ve Kapsam Dışılıklar

- **Bulut toplama kapalıdır:** GitHub Actions bulut makinelerinde Trendyol
  HTTP 403 / Cloudflare engeli döndürdüğünden toplama kullanıcının yerel
  Windows makinesinde kalır; engel aşma (proxy, adres döndürme, tarayıcı
  otomasyonu) uygulanmaz.
- **Katalog tüm pazaryerini garanti etmez:** Keşif sonucu `complete` yalnız
  kullanılan arama kaynaklarının tarandığını gösterir; Hepsiburada araması
  zaman zaman kısmi kalabilir.
- **Yerel, tek kullanıcılı sunum:** API ve arayüz `127.0.0.1` üzerinde tek
  kullanıcı için tasarlanmıştır; kimlik doğrulama ve oran sınırlandırma
  (SlowAPI) dış erişim açılmadan önce ayrıca tasarlanacaktır.
- **İkinci fiziksel bilgisayar kabulü:** Docker teslimi kaynak makinede temiz
  klasör/yalıtılmış ağ ve GitHub Actions yapay kabul (kurulum + paket geçişi +
  geri alma) ile doğrulanmıştır; ikinci fiziksel bilgisayarda ilk kurulum ve
  ağsız kullanım doğrulanmamış teslim sınırıdır.
- **Cimri kullanım uygunluğu:** Bir defalık eğitim verisi olarak alınan Cimri
  geçmişinin resmî kullanım izni doğrulanamamıştır; düzenli Cimri toplaması
  yapılmaz ve seri kendi ölçümlerimizle birleştirilmez.

Ayrıntılı sınır listesi: [docs/teknik.md — Bilinen sınırlar](teknik.md#bilinen-sınırlar).
