# Modern Web Arayüzü ve Backend v2 Geliştirme Planı

**Tarih:** 2 Aralık 2026 (güncelleme: 6 Aralık 2026 — Faz A, Faz B ve Faz C tamamlandı; Faz D sunum aşamasına bırakıldı)
**Hedef:** Staj final sunumunda (İş 8) teknik ekibe **gerçek bir ürün kalitesinde** Full-Stack web uygulaması (React + TypeScript + FastAPI + PostgreSQL 17 + ML Gölge Mod + Docker) sunmak — mevcut veri toplama, ML dondurması (5 Ocak 2027), salt okunur güvenlik sınırları ve 2.721 testi **hiç bozmadan**.

- İlgili proje belgeleri: [proje_plani.md](../proje_plani.md) · [mimari.md](mimari.md) · [teknik.md](teknik.md) · [docker_teknik.md](docker_teknik.md) · [sunum_demo_rehberi.md](sunum_demo_rehberi.md)

---

## 1. Neden Bu Mimari? (Mevcut Güçlü Temel + Yeni Katman)

Projenin en zor ve en değerli mühendislik katmanları (scraper, otomatik güvenli keşif, PostgreSQL 17 ham SQL şeması, salt okunur `fiyat_takip_api` rolü, ön kayıtlı ML gölge modu, Docker teslim + Rollback ve CI) zaten hazır. Eksik kalan şey, bu güçlü backend ve veri mühendisliğini **modern bir web deneyimi ve sıkı frontend–backend sözleşmesiyle** vitrine çıkarmak.

### Temel Mimari: Tek Repo (`app/` + `web/`) + Same-Origin Gateway

```mermaid
flowchart LR
    B["Tarayıcı (http://127.0.0.1:8503)"] -->|"Tek port · Same-Origin (CORS yok)"| GW["Web Gateway (8501 · Python/Starlette)"]
    GW -->|"/* → Statik React/TS/Tailwind SPA"| DIST["web/dist (Multi-Stage Docker Build)"]
    GW -->|"/api/* · /health · /docs → HTTPX (sabit 127.0.0.1:8000)"| API["FastAPI Backend (127.0.0.1:8000)"]
    API -->|"fiyat_takip_api (REPEATABLE READ READ ONLY)"| DB[("PostgreSQL 17")]
    API -->|"Manifest + SHA-256 doğrulama"| SH["Gölge Tahmin Kayıtları"]
```

**Temel ilkeler:**
1. **Tek repo (`app/` + `web/`):** Frontend ve backend aynı commit/PR ve aynı CI'da test edilir; FastAPI OpenAPI şeması ile TypeScript tipleri arasında sürüm kayması yaşanmaz; `teslim.ps1` tek komutla hem DB, hem FastAPI, hem yeni Web sitesini açar.
2. **Sıfır güvenlik tavizi:** Mevcut `compose.yaml` servis yapısı (`db`, `api`, `ui`), `network_mode: service:api`, yalnız `127.0.0.1:8503` portu, `10001:10001` non-root, salt okunur dosya sistemi, Compose `secrets` ve `fiyat_takip_api` (SELECT-only) sınırı **%100 korunur**.
3. **Production'da sıfır Node.js runtime:** `Dockerfile` multi-stage olur — Node.js yalnız derleme aşamasında çalışır, üretim imajına yalnız küçücük statik `web/dist` dosyaları girer.
4. **ML dondurması korunur:** 5 Ocak 2027 kesin değerlendirmesine kadar `app/ml/` model, özellik ve paket sürümlerine dokunulmaz.

---

## 2. Başlangıç Öncesi Ortam Kontrolü ve Onaylanan Kararlar

Kullanıcı 3 Aralık'ta `winget install OpenJS.NodeJS.LTS` ile güncel LTS olan **Node.js 26** (`v26.14.0`, npm `11.21.3`) kurdu; plandaki Node 22 yerine 26 kullanılır (3 Aralık kararı). `web/package.json` `engines` alanı ve `.npmrc` `engine-strict` ayarı Node 26'yı zorunlu kılar; Faz C'deki CI ve Docker derleme aşaması da Node 26'ya sabitlenir.

### Onaylanan 4 Karar (2 Aralık 2026)

| # | Konu | Onaylanan Seçim |
|---|---|---|
| **K1** | Repo düzeni | **Tek repo (`web/` klasörü)** — tek CI, tek Docker teslimi, sıfır şema kayması |
| **K2** | Frontend yığını | **React 19 + TypeScript (strict) + Vite + Tailwind CSS + TanStack Query + Apache ECharts** (3 Aralık: TypeScript 5.9.3 — 7.x'i `typescript-eslint` ve `openapi-typescript` henüz desteklemiyor; React Router v8) |
| **K3** | Streamlit'in durumu | **Ana ekran yeni Web (`8503`), Streamlit yedek komut olarak kalır** (sunum sonrası kaldırılabilir) |
| **K4** | DB indeks migration'ı (`006`) | **Sunum öncesi ertelendi** (canlı DB'ye dokunmadan sıfır risk) |

---

## 3. Aşamalı Geliştirme Planı (Faz A → Faz D)

Her alt adım bağımsız uygulanacak; her adım öncesi kapsam açıklanacak, sonrasında test/derleme doğrulanıp ayrı kullanıcı onayıyla commit + push + yeşil CI alınacaktır.

---

### Faz A — Backend API v2 ve Frontend–Backend Sözleşmesi *(✅ Tamamlandı, 2–3 Aralık; `780bd5a`–`9d514ea`)*
*(Node.js kurmadan bile hemen başlanabilir. Canlı veritabanı şeması değişmez; mevcut tüm API uçları %100 geriye dönük uyumlu kalır.)*

#### Adım A.1 — Piyasa Nabzı, Toplu Karşılaştırma ve Gelişmiş Filtreleme API'si
- **Sorun:** Mevcut `/api/v1/products/summary` tüm ürünleri tek parça döndürüyor; arama, sıralama, sayfalama ve 2–4 ürünü karşılaştırma işini tarayıcı birden çok istek atarak yapmak zorunda kalıyor (N+1 istek); teslim bilgisi dosya sisteminden okunuyor.
- **Yapılacaklar (`app/api/main.py`, `app/api/models.py`, `app/api/schemas.py`, `app/database/read.py`):**
  1. `GET /api/v1/products/summary` ucuna isteğe bağlı sorgu parametreleri eklenir:
     - `q` (model/marka arama), `brand`, `storage_gb`, `state` (`offer`/`sold_out`/`unverified`/`no_history`), `platform` (`trendyol`/`hepsiburada`), `min_price`, `max_price`,
     - `sort` (`price_asc`, `price_desc`, `drop_pct`, `near_low_30d`, `name`),
     - `limit` & `offset` + yanıtta `total_count` ve `filtered_count`. *(Parametresiz çağrı eski sözleşmeyle tam uyumlu kalır.)*
  2. `GET /api/v1/overview`: Ana sayfa KPI'ları için tek salt okunur uç — toplam/etkin/teklifli/tükendi/doğrulanamadı/bayat sayıları, marka bazlı dağılım, platform fiyat liderliği (Trendyol vs Hepsiburada kaç üründe en ucuz), en çok düşen ilk 5 ve 30g dibe en yakın ilk 5 ürün, son tur özeti.
  3. `GET /api/v1/compare?keys=key1,key2,...` (2–4 ürün): Karşılaştırma ekranının 4 ayrı istek atmak yerine **tek istek + tek tutarlı DB işlemi** (`REPEATABLE READ`) ile 2–4 ürünün güncel fiyat, istatistik ve son 30/90 günlük serilerini alması.
  4. `GET /api/v1/delivery`: Docker teslim bilgisini (`captured_at`, `prepared_at`, `code_commit`, kısa `bundle_sha256`, `mode: "delivery" | "local"`) API'den döndüren uç — böylece web arayüzü hiçbir zaman sunucu dosya sistemini okumaz.
- **Doğrulama:** `tests/test_api.py`, `tests/test_database_read.py` yeni uç + sınır/geçersiz parametre testleri (`skipped = 0`), `black`, `flake8`.

#### Adım A.2 — HTTP Önbellekleme (`ETag`), Metrik Özeti ve OpenAPI Sözleşme Otomasyonu
- **Sorun:** Fiyat verileri günde 2 kez değişiyor; modern web arayüzünün sayfa geçişlerinde aynı veriyi tekrar tekrar JSON olarak indirmesi gereksiz. Ayrıca frontend TypeScript tiplerinin backend Pydantic şemasından kopmaması için otomatik sözleşme denetimi gerekiyor.
- **Yapılacaklar (`app/api/caching.py`, `app/api/metrics.py`, `tools/export_openapi.py`; 2 Aralık kararıyla üç alt adım):**
  1. **A.2.1 — Zayıf `ETag` / `If-None-Match` (`304 Not Modified`):** Başarılı `GET /api/v1/*` JSON yanıtlarında, istek anına bağlı `generated_at` ve `price_age_seconds` alanları çıkarılmış içeriğin SHA-256 özetinden zayıf `ETag` (`W/"…"`) ve `Cache-Control: no-cache` (tarayıcı her seferinde tazeliği sorar, veri değişmediyse gövdesiz `304` alır). Bu alanlar her istekte değiştiği için bayt eşliği iddia eden güçlü ETag kullanılmaz. Hata, `/health` ve `/livez` cevapları `no-store` kalır; sunucu tarafında önbellek yoktur, her istek veritabanını okur.
  2. **A.2.2 — Uygulama içi salt okunur metrik özeti (`GET /api/v1/metrics`):** Süreç açılışından beri toplam istek sayısı, `2xx`/`3xx`/`4xx`/`5xx` dağılımı, uç şablonu bazında son 500 isteğin ortalama ve `p95` yanıt süresi (ms), `304` isabet oranı (sır/IP/parametre/ürün anahtarı tutmaz, bellek içi sabit boyutlu halka tampon; metrik ucu kendini saymaz).
  3. **A.2.3 — OpenAPI Sözleşme Aracı (`tools/export_openapi.py`):** `create_app().openapi()` şemasını deterministik olarak `web/openapi.json` dosyasına yazar; `--check` modunda karşılaştırır. Denetim CI `test` işine şimdiden eklenir; backend şeması değişip frontend güncellenmezse CI kırılır.
  - **Dev CORS kaldırıldı (2 Aralık kararı):** API'ye CORS eklenmez. Faz B'de Vite geliştirme sunucusunun `server.proxy` ayarı `/api`, `/health`, `/livez` isteklerini `127.0.0.1:8000`'e iletir; geliştirme de Faz C'deki gateway gibi tek kaynaktan (same-origin) çalışır.
- **Doğrulama:** `ETag` `200 → 304` ve veri değişince yeni `ETag`, metrik ve sözleşme aracı testleri + tüm Python test paketi.

---

### Faz B — Modern Web Frontend (`web/`: React + TypeScript + Tailwind + ECharts) *(✅ Tamamlandı, 3 Aralık; `7c731e2`–`607fad2`)*
*(Ön koşul: Node.js 26 LTS — kuruldu, 3 Aralık.)*

#### Adım B.1 — `web/` Proje İskeleti, Tasarım Sistemi ve Tip Güvenli API Katmanı
- **Alt adımlar (3 Aralık kararı):** B.1.1 iskelet ve araçlar (Vite, React, TypeScript, Tailwind, ESLint, Prettier, Vitest; tam sürümlü `package-lock.json`, Vite `server.proxy`), B.1.2 tip güvenli API katmanı, B.1.3 biçimleme, tasarım sistemi ve sayfa düzeni (yer tutucu yollar). `Ctrl+K` hızlı arama B.3'e (detay sayfası o zaman var), CSV indirme B.2'ye (ilk kullanan katalog tablosu) taşındı. Para biçimi Streamlit ile aynı, kuruşlu (`57.249,00 TL`).
- **Yapılacaklar (`web/`):**
  - Vite 8 + React 19 + TypeScript 5.9 (`strict: true`), Tailwind CSS v4, React Router v8, TanStack Query v5, Lucide ikon seti, Vitest + Testing Library.
  - **Sözleşme güvenceli API istemcisi (`web/src/api/`):** OpenAPI şemasından üretilen `types.ts` + merkezi `apiFetch` (hata kodu ayrıştırma, `X-Request-ID` yakalama, zaman aşımı, otomatik 30 sn arka plan yenileme). Geliştirmede API'ye Vite `server.proxy` ile aynı kaynaktan gidilir (CORS yok).
  - **Tazelik:** `304` cevabında tarayıcı ilk gövdeyi yeniden kullandığından fiyat yaşı `price_age_seconds` alanından değil, `checked_at` zamanı ile istemci saatinden hesaplanır.
  - **Türkçe biçimleme ve alan yardımcıları (`web/src/lib/format.ts`):** Kuruş → `57.249,00 TL` (Streamlit ile aynı), `%` fark rozeti, İstanbul zaman dilimi, göreli zaman ("3 saat önce"). UTF-8 BOM CSV dışa aktarma B.2'de.
  - **Modern tasarım sistemi & layout:**
    - Temiz fintech/fiyat-analitiği estetiği (`tabular-nums` sayısal hizalama, yumuşak kart sınırları, yüksek kontrast),
    - **Açık / Koyu (Light / Dark) tema** anahtarı (`localStorage` kalıcılığı),
    - Üst navigasyon çubuğu (**Global Hızlı Arama `Ctrl+K`** B.3'te),
    - Canlı API bağlantı noktası göstergesi (`/livez` / `/health`) ve veri aktarım rozeti.
- **Doğrulama:** `npm run typecheck`, `npm run lint`, `npm run test`, `npm run build` + yerel `uvicorn` + `vite dev` ile canlı önizleme.

#### Adım B.2 — Ana Sayfa: Piyasa Nabzı, Fırsatlar ve Katalog Keşfi (`/`)
- **Yapılacaklar:**
  - **Üst KPI şeridi:** Etkin telefon, teklifli/tükendi/doğrulanamadı/bayat sayıları, Trendyol vs Hepsiburada en ucuz fiyat liderliği oranı.
  - **Fırsat vitrini:** *En Çok Düşenler* (yalnız `comparable_with_previous=true`) ve *30 Günlük Dibe En Yakınlar* kartları.
  - **İnteraktif Katalog Tablosu & Kart Görünümü:**
    - URL query parametreleriyle senkronize filtreler (`/?brand=Apple&sort=price_asc&q=Pro`),
    - Marka, depolama, fiyat aralığı, durum, sıralama kontrolleri,
    - Satır/kart içi 30g fiyat aralığı mini konum çubuğu, platform rozeti, karşılaştırma sepeti (`Karşılaştır (2/4)` yüzen çubuğu),
    - Tek tıkla Katalog Özeti CSV indirme ve iskelet (skeleton) yükleme ekranları.

#### Adım B.3 — Telefon Detay Sayfası (`/telefon/:productKey`)
- **Yapılacaklar:**
  - **Hero alanı (2 kolonlu):**
    - Sol: Marka/model/kapasite başlığı, büyük `tabular-nums` en ucuz fiyat, önceki karşılaştırılabilir tura göre TL + `%` fark rozeti, 30g dip–zirve konum çubuğu, "Satıcıya Git" birincil aksiyon düğmesi, "Karşılaştırmaya Ekle" düğmesi.
    - Sağ: **Trendyol vs Hepsiburada En Ucuz Karşılaştırma Kartı** (iki platformun en ucuz teklifi, aradaki TL/% fark, satıcı adı ve puanı).
  - **İnteraktif Fiyat Geçmişi Grafikleri (Apache ECharts):**
    - **Kendi Fiyat Geçmişimiz (7g / 14g / 30g / 90g / Tümü):** Dikey crosshair tooltip, yakınlaştırma (`dataZoom`), 30g dip ve kapsam zirvesi kesikli referans çizgileri, kısmi kapsam günleri için belirgin elmas işaretçisi ve açıklaması, CSV indir.
    - **Cimri 1 Yıllık Piyasa Geçmişi (Ayrı kart — 30g / 90g / 180g / 366g):** Kendi ölçümlerimizle neden birleştirilmediğini açıklayan şeffaf bilgi rozeti, eksik gün boşluklarının dürüst gösterimi, CSV indir.
  - **Bağımsız Tahmin Kartı (`/api/v1/products/{key}/prediction`):**
    - Fiyat ekranını engellemeden bağımsız yüklenir,
    - Kapalıyken: *Dondurulmuş `R2 + Platt` · Gölge Mod · 5 Ocak 2027 Kesin Değerlendirme Kapısı* şeffaf durum kartı,
    - Açıldığında (5 Ocak sonrası kapı geçilirse): olasılık göstergesi, referans 22:00 fiyatı ve kapsam açıklaması.
  - **Sayfalar / Satıcılar Tablosu:** Fiyata göre sıralı, en ucuz teklif vurgulu, üstü çizili fiyat, satıcı puanı, stok durumu rozeti, son kontrol zamanı ve CSV indir.

#### Adım B.4 — Karşılaştırma Stüdyosu (`/karsilastir`) ve Sistem & API Sağlık Paneli (`/sistem`)
- **Yapılacaklar:**
  - **Karşılaştırma Stüdyosu (`/karsilastir`):**
    - 2–4 telefon seçici (`?keys=a,b,c`), tek `/api/v1/compare` isteği,
    - Yan yana özet kartları (güncel fiyat, 30g dip, zirve, değişkenlik, kazanan platform),
    - **TL / Baz=100 (Normalize)** geçişli çoklu ECharts çizgi grafiği.
  - **Sistem, İşletim ve API Paneli (`/sistem`):**
    - Canlı `/health` + `/livez` durumu,
    - **Son 20 Toplama Turu Grafiği (ECharts stacked bar):** Teklif / Tükendi / Hata kırılımı + hata kodu dağılımı,
    - **Canlı API Performans Kartı (`/api/v1/metrics`):** İstek sayısı, ortalama/`p95` gecikme, `304` ETag isabet oranı, `X-Request-ID` örneği,
    - **Teslim ve Sürüm Kartı (`/api/v1/delivery`):** Veri aktarım zamanı, commit SHA, kısa `bundle_sha256`, salt okunur rol (`fiyat_takip_api`) güvenlik rozetleri ve **Swagger UI (`/docs`)** kısayolu.

---

### Faz C — Web Gateway, Multi-Stage Docker Teslimi ve CI Entegrasyonu *(✅ Tamamlandı, 4 Aralık; `8dc0556`–`4044aaa`)*

#### Adım C.1 — Güvenli Web Gateway (`app/web_gateway.py`) ve Sözleşme Testleri
- **Yapılacaklar:**
  - `app/web_gateway.py` (Docker'da konteyner içi `8501`, bu bilgisayardaki yerel denemede `127.0.0.1:8504` portunda Uvicorn ile çalışır; 4 Aralık kararı):
    - `/api/v1/*`, `/health`, `/livez`, `/docs`, `/redoc`, `/openapi.json` yollarını iç ağdaki sabit `http://127.0.0.1:8000` adresine `httpx.AsyncClient` ile iletir (yönlendirme kapalı, ortam proxy'leri kapalı, zaman aşımı ve güvenlik başlıkları korunur; `ETag` / `If-None-Match` / `X-Request-ID` başlıklarını geçirir),
    - Diğer tüm `GET` yollarında `web/dist` altındaki statik dosyayı sunar; dosya yoksa SPA yönlendirmesi için `index.html` döner (path traversal korumalı, salt okunur),
    - `/_web/health` hafif sağlık ucu (`200 ok`).
  - `tests/test_http.py` ve `tests/test_web_gateway.py`: Sabit `127.0.0.1:8000` hedefi, path traversal reddi ve başlık aktarımı test edilir.

#### Adım C.2 — Multi-Stage `Dockerfile`, `compose.yaml`, `app/delivery` ve Yapay Docker Kabulü
- **Yapılacaklar:**
  - `Dockerfile`:
    - Stage 1 (`FROM node:26.14.0-bookworm-slim@sha256:...`; 3 Aralık kararıyla Node 26): `web/package.json` + `web/package-lock.json` ile `npm ci --ignore-scripts` → `npm run build` → `dist/`.
    - Stage 2 (mevcut `python:3.13.15-slim-bookworm@sha256:...`): `COPY --from=web-builder --chown=10001:10001 /src/web/dist /app/web_dist`.
  - `compose.yaml`: `ui` servisi `uvicorn app.web_gateway:create_gateway --factory --host 0.0.0.0 --port 8501` komutuyla ve `/_web/health` healthcheck'iyle çalışır (`network_mode: service:api`, `127.0.0.1:8503:8501`, non-root, read-only rootfs, bellek/PID sınırları korunur). Mevcut Streamlit kodu yedek komut olarak kalır.
  - `app/delivery/bundle.py`: `code_sha256` hesabına `web/` kaynak dosyaları ve `package-lock.json` eklenir.
  - `tools/docker_check.py` & `tests/support/docker_probe.py`: Gerçek konteynerde hem SPA HTML (`/`), hem proxy üzerinden `/api/v1/overview`, `/api/v1/products/summary`, `/api/v1/compare`, `/api/v1/delivery`, hem de ikinci paket **upgrade + Rollback** doğrulanır.

#### Adım C.3 — GitHub Actions CI (`frontend` + Sözleşme Denetimi)
- **Durum (4 Aralık kararı):** C.2.2'ye katıldı; ayrı adım olarak yapılmaz.
- **Yapılacaklar (`.github/workflows/ci.yml`):**
  - Yeni `frontend` işi (SHA sabitli `actions/setup-node`, Node 26): `npm ci`, `npm run typecheck`, `npm run lint`, `npm run test`, `npm run build`,
  - Backend OpenAPI şeması ↔ `web/openapi.json` denetimi (`tools/export_openapi.py --check`) A.2.3'te `test` işine eklendi; burada frontend `types.ts` üretiminin bu dosyayla eşleşmesi denetlenir,
  - Mevcut `Docker teslim kabulü (yapay veri)` işi yeni multi-stage web imajını uçtan uca sınar.

---

### Faz D — Sunum Hakimiyeti, Belgeler ve Canlı Prova (İş 8 Final) *(Beklemede — 6 Aralık kararıyla sunum hazırlığına bırakıldı; görsel cila yalnız provada sorun çıkarsa ele alınır)*

#### Adım D.1 — Staj Sunumu İçin Hakimiyet ve Soru-Cevap Hazırlığı
- Kod değişikliği yok: ML boru hattı (`Cimri` eğitimi, zaman bölmesi + purge, `R2 + Platt` seçimi, saklı test, `y_sabit`, gölge mod ve 5 Ocak 2027 kapısı) ile yeni Full-Stack mimarinin (React ↔ Gateway ↔ FastAPI ↔ PostgreSQL `SELECT` rolü) teknik ekip sorularına karşı net anlatım pratiği.

#### Adım D.2 — Belge Güncellemesi ve Gerçek Veri Canlı Docker Provası
- `docs/mimari.md`, `docs/adr/0007-modern-web-spa-ve-gateway-mimarisi.md`, `docs/docker_teknik.md`, `docs/sunum_demo_rehberi.md` ve `README.md` (`≤ 15 KB`) güncellenir; `tools/doc_check.py` ile doğrulanır. (4 Aralık: ilk sürümleri C.2.2'de yazıldı; D.2'de görsel cila ve gerçek veri provasına göre yalnız gözden geçirilir.)
- Kullanıcının terminalinde taze `Export` → `Prepare` → `Start -Open` ile yeni modern web sitesi gerçek verilerle `http://127.0.0.1:8503` üzerinde uçtan uca prova edilir.

---

## 4. Tahmini Takvim (3 Haftalık Sunum Öncesi Plan)

| Dönem | Hedef |
|---|---|
| **2–4 Aralık** | **Faz A** (Backend API v2: A.1, A.2) + Node.js LTS kurulumu (26 kuruldu) + İş 8 sunum tarihini öğrenme |
| **5–10 Aralık** | **Faz B** (Modern React Web: B.1 iskelet → B.2 ana sayfa → B.3 detay/grafikler → B.4 karşılaştırma/sistem) + 6 Aralık haftalık kontrol & 404 temizliği |
| **11–14 Aralık** | **Faz C** (Web Gateway, Multi-Stage Docker, CI `frontend` işi ve yapay upgrade/rollback kabulü) |
| **15–20 Aralık** | **Faz D** (Gerçek veriyle Docker provası, görsel ince cila, belge güncellemesi, ML + mimari soru-cevap hakimiyeti) |
| **21–31 Aralık** | İş 8 final slaytları ve sunum provası |

---

## 5. Doğrulama ve Korunacak Kırmızı Çizgiler

- **Değişmeyecekler:** `app/ml/` dondurması (5 Ocak 2027), `001..005` SQL migration'ları, `app/scraper/http.py` tek pazaryeri HTTP sözleşmesi, canlı `fiyat_takip` veritabanına yazma yasağı, zamanlanmış görev saatleri (10:00, 11:00, 22:00, Pazar 14:00).
- **Her adımda doğrulama:**
  - Python: `pytest -q` (`skipped = 0`), `black --check`, `flake8`, `tools/doc_check.py`.
  - Frontend (Faz B sonrası): `npm run typecheck`, `npm run lint`, `npm run test`, `npm run build`.
  - Docker (Faz C sonrası): `tools/docker_check.py` + GitHub Actions CI yeşil.
- **Her commit/push için ayrı açık onay** ve yazar yalnız `Emir-Ars`.
