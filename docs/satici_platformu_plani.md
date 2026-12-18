# Alıcı + Satıcı Karar Destek Platformu Planı (Claude Duet + Yerel Araç)

Son güncelleme: 18 Aralık 2026 (Faz 1–4 yol haritası onaylandı; araştırma raporları taşındı; Faz 1 PR-1 promptu hazır).

## 1. Amaç ve Kırmızı Çizgiler

Mevcut Trendyol ve Hepsiburada akıllı telefon fiyat takip sistemini, mevcut sözleşmeleri ve çalışan testleri bozmadan çift taraflı **Alıcı + Satıcı Karar Destek Platformu**na genişletmek:

1. **Endpoint düzenlemesi:** `app/api/main.py` içindeki uçları `APIRouter` ile sorumluluklara ayırmak ve geriye dönük uyumlu salt okunur REST alt kaynakları (`/offers`, `/history`, `/cimri-history`, `/statistics`, `/brands`, `/platforms`) ile yeni Satıcı uçlarını eklemek.
2. **Site içinden telefon ekleme:** Web arayüzündeki Satıcı kısmından **Marka + Model + Depolama (GB)** (+ isteğe bağlı 5G/4G ve `exclude_terms`) girilerek mevcut `discovery` / `collection` hattıyla yeni telefonun asenkron keşfi ve ilk fiyat çekimini başlatıp projeye dahil etmek.
3. **Satıcı fiyatlandırma & tahmin destek paneli:** Mevcut rakip teklif dağılımı, stok baskısı, 2026 Türkiye pazaryeri maliyet/stopaj başabaşı (`P_econ` ve `P_cash`), 7 günlük ≥%5 düşüş riski (`probability`) ve ileride 2. ML kantil bandıyla (P10–P50–P90 + CQR) açıklanabilir fiyat simülatörü, strateji bantları ve satıcı portföyü sunmak.

### Kırmızı Çizgiler ve 4 Proje Uyarlaması

- **Mevcut ML dondurması korunur:** `app/ml/` altındaki hiçbir dosya değiştirilmez; **5 Ocak 2027** kesin değerlendirme kapısı, `GET /api/v1/products/{product_key}/prediction`, `GET /api/v1/products/{product_key}/shadow-preview` ve yedek Streamlit (`app/ui/`) arayüzü olduğu gibi kalır.
- **Uygulanmış migration'lar dokunulmaz:** `001`–`005` migration dosyaları değiştirilmez; yeni tablolar Faz 3'te `006_seller_and_jobs.sql` ile eklenir.
- **Para birimi standardı (TRY kuruş tam sayı):** Araştırma raporlarındaki `NUMERIC(12,2)` yerine proje standardı olan **TRY kuruş tam sayı (`INTEGER`)** kullanılır (oranlar `NUMERIC(5,4)`).
- **Çift ortam uyumu (Windows 11 + Linux Docker):** Faz 3 worker alt süreç yönetimi hem Windows'ta (`CREATE_NEW_PROCESS_GROUP` + süreç ağacı temizliği) hem Linux/Docker'da (`start_new_session=True` + `os.killpg`) çalışacak biçimde yazılır; `pg_try_advisory_lock` ile mevcut `data/scrape.lock` birlikte çalışır.
- **Marka + Model + Depolama ile telefon ekleme:** Raporlardaki ham URL girişi yerine formda **Marka + Model + Depolama (GB)** (ve opsiyonel `network` / `exclude_terms`) alınır; mevcut `app/discovery` (`--target`) ve `app/collection` (`--prefix`) CLI altyapısına bağlanır.
- **3 rollü temiz güvenlik sınırı:** Mevcut salt okunur `fiyat_takip_api` rolü ve fiyat/katalog tabloları (`platforms`, `products`, `listings`, `collection_runs`, `listing_checks`, `market_history`) okuma uçlarında salt okunur kalır. Faz 3'te yazma işlemleri yalnızca yeni `seller_*` ve `scrape_jobs` / `idempotency_keys` tablolarına yetkili ayrı havuz/rol (`SELLER_DATABASE_URL`) ve `app/web_gateway.py` içinde yalnız izinli `/api/v1/seller/*` ile `/api/v1/jobs/*` yollarıyla sınırlandırılır.

İlgili belgeler: [Proje planı](../proje_plani.md#güncel-takip-tablosu) · [Çalışma kuralları](../AGENTS.md) · [Teknik rehber](teknik.md) · [Rapor 1 (Fiyat Motoru ve ML)](arastirma/satici_platformu/rapor_1_fiyat_motoru_ve_ml.md) · [Rapor 2 (Platform Mimarisi)](arastirma/satici_platformu/rapor_2_platform_mimarisi.md).

---

## 2. 4 Fazlı Yol Haritası ve İş Bölümü (Claude Duet ↔ Yerel Araç)

| Faz | Sorumlu | Kapsam | Çıkış / Doğrulama |
|---|---|---|---|
| **Faz 1 — API Düzenlemesi & REST Alt Kaynakları** | **Claude Duet (PR-1)** + Yerel inceleme | `app/api/main.py` → `app/api/routers/` (`system`, `products`, `predictions`) modülerleştirme; `app/api/outliers.py` (Hampel/MAD + `n<5` oran kuralı); `read_platform_lows_10d`; yeni `GET` uçları (`/offers`, `/history`, `/cimri-history`, `/statistics` [platform bazlı 10g dip + kıtlık oranı], `/brands`, `/platforms`); OpenAPI & `schema.ts`; testler | `pytest`, `black`, `flake8`, `export_openapi --check`, web tip/lint, CI yeşil |
| **Faz 2 — Satıcı Fiyat Motoru & Simülatör** | **Claude Duet (PR-2 & PR-3)** + Yerel inceleme | Saf Python `app/seller/pricing.py` (2026 TR çift başabaş `P_econ`/`P_cash` ve %1 stopaj, 3 strateji bandı, Buybox eşitleme yasağı, TL katkı kırılımı, 0–100 Güven Skoru, 40.000 TL kredi eşiği ve 10g kuralı uyarıları); `POST /api/v1/seller/pricing-simulations` ve `GET /api/v1/seller/products/{product_key}/advice`; React Satıcı Paneli (Fiyat Simülatörü, ECharts Rakip Strip Plot, 3 Bant Kartı, Doğal Sıklık Risk Kartı) | Python + Vitest testleri, OpenAPI, canlı yerel web (`8504`) ve Docker (`8503`) kabulü |
| **Faz 3 — Satıcı Portföyü & Asenkron Telefon Ekleme** | Yerel DB/migration + **Claude Duet PR'ları** | `006_seller_and_jobs.sql` (`seller_listings`, `scrape_jobs`, `idempotency_keys`, `price_recommendations`, `seller_alerts`); 3 rollü DB sınırı; Portföy CRUD + Uyarılar; `POST /api/v1/seller/onboarding-jobs` (`202 Accepted` + `Idempotency-Key` + `Location` + `Retry-After`) + `GET /api/v1/jobs/{id}` + `POST /api/v1/jobs/{id}/cancel`; `app/worker/` (`FOR UPDATE SKIP LOCKED` + `pg_try_advisory_lock` + `scrape.lock`, Windows/Linux uyumlu); `web_gateway.py` yazma desteği; React Portföy + "+ Telefon Ekle" Modalı ve TanStack Query v5 polling çubuğu | `_test` DB + Vitest + Docker `worker` servisi kabulü |
| **Faz 4 — Satıcıya Özel 2. ML Modeli (P10–P50–P90 + CQR)** | Araştırma/deney + ayrı PR | Mevcut `app/ml/`'e dokunmadan ayrı `app/ml_seller/` paketi: 7g göreli ileri minimum (`log(min/p_t)`) için Purged Walk-Forward CV (7g purge + embargo), Naive/Doğrusal QR vs LightGBM Quantile, CQR + Chernozhukov monoton sıralama, mevcut LR ile tutarlılık (`coherence_flag`) ve React ECharts Fan Chart | Offline CV raporu, Python/Vitest testleri |

---

## 3. Faz 1 (PR-1) Hazır Türkçe Claude Duet Promptu (API Modülerleştirme + Salt Okunur Alt Kaynaklar)

> Aşağıdaki metni olduğu gibi kopyalayıp Claude Duet'e yeni görev olarak verin.

```text
Bu görevde yalnızca Faz 1 / PR-1 kapsamını (FastAPI `APIRouter` modülerleştirmesi, yeni salt okunur REST alt kaynak uçları, OpenAPI sözleşmesi ve Python testleri) uygulayıp tek bir temiz PR açacaksın. Satıcı yazma uçları, migration'lar, fiyat simülatörü ve React UI sayfaları bu PR'da YAPILMAYACAK.

## Hedef
Mevcut 13 API ucunun URL'lerini, HTTP durum kodlarını ve JSON cevap sözleşmelerini %100 geriye dönük uyumlu koruyarak:
1. `app/api/main.py` içindeki uçları `app/api/routers/` altında sorumluluklara bölmek.
2. Mevcut ürün ve katalog verisinden beslenen yeni salt okunur REST alt kaynak uçlarını eklemek (`/offers`, `/history`, `/cimri-history`, `/statistics`, `/brands`, `/platforms`).
3. Teklifler için Hampel/MAD aykırı değer işaretlemesi (`app/api/outliers.py`) ve `statistics` için platform bazlı son 10 günlük dip + kıtlık oranı (`scarcity_ratio`) hesaplamasını eklemek.

## Yapılacaklar

### 1. Router Modülerleştirmesi (`app/api/routers/`)
- `app/api/routers/__init__.py` oluştur.
- `app/api/routers/deps.py` oluştur: `app/api/main.py` içindeki ortak tipleri ve yardımcıları (`Days`, `RunLimit`, `SearchText`, `BrandFilter`, `StorageFilter`, `StateFilter`, `PlatformFilter`, `PriceFilter`, `SortOrder`, `PageLimit`, `PageOffset`, `CompareKeys`, `ProductKey`, `PRODUCT_KEY_PATTERN`, `SECURITY_HEADERS`, `_request_id`, `error_response`, `ready_connection`, `parse_compare_keys`, `_log_server_error`) buraya taşı.
  - **Geriye dönük uyumluluk:** Mevcut testler `app.api.main` üzerinden `create_app`, `error_response`, `parse_compare_keys`, `ready_connection`, `SECURITY_HEADERS` vb. içe aktarabilir; `app/api/main.py` içinde bunları koru veya re-export et.
- `app/api/routers/system.py`: `/livez`, `/health`, `/api/v1/delivery`, `/api/v1/metrics`, `/api/v1/status`, `/api/v1/runs`.
- `app/api/routers/products.py`: mevcut `/api/v1/products`, `/api/v1/products/summary`, `/api/v1/overview`, `/api/v1/compare`, `/api/v1/products/{product_key}` uçları + aşağıdaki yeni salt okunur uçlar.
- `app/api/routers/predictions.py`: `/api/v1/products/{product_key}/prediction` ve `/api/v1/products/{product_key}/shadow-preview`.
- `app/api/main.py`: `create_app()` içinde `FastAPI(...)`, middleware (`security_and_timing`), exception handler'lar ve `include_router(...)` kalsın. `OPENAPI_TAGS` içine yeni kırılım uçları uygunsa `Ürünler` etiketini kullan (veya mevcut etiket düzenini bozma).

### 2. Aykırı Değer Yardımcı Modülü (`app/api/outliers.py`)
- Saf ve deterministik `detect_offer_outliers(offers, *, low_30d_kurus: int | None = None)` fonksiyonunu yaz.
- Yalnız `outcome == "offer"` ve `current_price is not None` olan aktif teklif fiyatları değerlendirilir; `sold_out`, `error` veya `outcome is None` satırları hesaplamaya girmez ve `is_outlier=False, outlier_reason=None` alır.
- Kurallar:
  - `n >= 5`: `med = median(prices)`, `mad = median(|x - med|)`, `sigma = max(1.4826 * mad, 0.02 * med)` (`MAD=0` koruması). Eğer `x < med - 2.5 * sigma` ise `is_outlier=True, outlier_reason="hampel_low"`.
  - `2 <= n < 5`: artan sıralı fiyatlarda en düşük teklif `x[0] < 0.85 * x[1]` veya (`low_30d_kurus is not None` ve `x[0] < 0.80 * low_30d_kurus`) ise `x[0]` değerine sahip teklif(ler) `is_outlier=True, outlier_reason="ratio_low"`.
  - `n <= 1`: aykırı işaretleme yapılmaz (`is_outlier=False, outlier_reason=None`).
- Elenen teklifler silinmez; yalnız bayraklanır. (`outlier_reason: Literal["hampel_low", "ratio_low"] | None`).

### 3. Salt Okunur SQL Yardımcısı (`app/database/read.py`)
- Yalnız mevcut 8 salt okunur nesneden (`platforms`, `products`, `listings`, `collection_runs`, `listing_checks`, `product_run_prices`, `market_history`, `schema_migrations`) `SELECT` yapan `_read_transaction` içinde yeni veri sınıfı `PlatformLow10d` ve fonksiyon `read_platform_lows_10d(conn, product_id: int, reference_at: datetime) -> tuple[PlatformLow10d, ...]` ekle:
  - İlgili `product_id` için `collection_runs.status = 'completed'`, `listing_checks.outcome = 'offer'`, `listing_checks.current_price IS NOT NULL` ve `listing_checks.checked_at` değeri `[reference_at - 10 gün, reference_at]` aralığında olan kayıtları platform bazında grupla (`platform`, `platform_name`, `low_10d_kurus`, `observations`, `period_started_at`, `period_ended_at`).
  - İstersen `read_product` yanına tek okuma işleminde hem `ProductSnapshot` hem `platform_lows_10d` döndüren yardımcı bir fonksiyon (`read_product_statistics`) da ekleyebilirsin; ancak **mevcut `read_product(...)` fonksiyonunun dönüş tipini ve SQL davranışını DEĞİŞTİRME**.

### 4. Yeni Salt Okunur REST Uçları (Tümü `GET`, ETag/304 ve `web_gateway.py` uyumlu, TRY kuruş tam sayı, UTC, Pydantic V2 strict `APIModel`)
Mevcut `app/api/schemas.py` ve `app/api/models.py` içinde şemaları ve dönüştürücüleri tanımla:
1. `GET /api/v1/products/{product_key}/offers?platform=&include_outliers=true`
   - Cevap şeması `ProductOffersResponse`: `product: Product`, `state: SummaryState`, `run_id: int | None`, `checked_at: UTCDateTime | None`, `best_offer: ListingResponse | None`, `offers: tuple[OfferWithOutlierResponse, ...]` (`ListingResponse` + `is_outlier: bool`, `outlier_reason: Literal["hampel_low", "ratio_low"] | None`), `total_count: Count`, `outlier_count: Count`, `generated_at: UTCDateTime`, `currency: Literal["TRY"] = "TRY"`.
   - `platform` sorgu parametresi (`PlatformFilter`) verilirse yalnız o platformun kontrolleri süzülür ve `detect_offer_outliers` o küme üzerinde çalışır; `platform` verilmezse teklifler **her platform için ayrı** aykırı kontrolünden geçirilir (`low_30d_kurus` referansı geçirilebilir).
   - `include_outliers=false` ise `offers` içinden `is_outlier=True` olanlar çıkarılır (ancak `outlier_count` toplam tespit edilen aykırı sayısını korur veya tutarlı biçimde açıkça belgelenir — `consistent_counts` doğrulayıcısını buna göre net yaz).
   - Ürün bulunamazsa `404 product_not_found`.
2. `GET /api/v1/products/{product_key}/history?days=30`
   - `days: Days = 30` (`1..366`).
   - Cevap şeması `ProductHistoryResponse`: `product: Product`, `days: int`, `points: tuple[HistoryResponse, ...]`, `generated_at: UTCDateTime`, `currency: Literal["TRY"] = "TRY"`.
   - Ürün bulunamazsa `404 product_not_found`.
3. `GET /api/v1/products/{product_key}/cimri-history?days=366`
   - `days: Days = 366` (`1..366`).
   - Cevap şeması `ProductCimriHistoryResponse`: `product: Product`, `days: int`, `points: tuple[MarketResponse, ...]`, `generated_at: UTCDateTime`, `currency: Literal["TRY"] = "TRY"`.
   - Ürün bulunamazsa `404 product_not_found`.
4. `GET /api/v1/products/{product_key}/statistics`
   - Cevap şeması `ProductStatisticsResponse`:
     - `product: Product`
     - `statistics: StatisticsResponse` (mevcut 30g hesap)
     - `platform_low_10d: tuple[PlatformLow10dResponse, ...]` (`platform`, `platform_name`, `low_10d_kurus: Price`, `observations: Count`, `period_started_at: UTCDateTime`, `period_ended_at: UTCDateTime`) — Fiyat Etiketi Yönetmeliği 10 gün kuralına uygun platform bazlı dip.
     - `offer_summary: OfferSummaryResponse` (`total_listings: Count`, `in_stock_count: Count`, `critical_stock_count: Count`, `sold_out_count: Count`, `error_count: Count`, `scarcity_ratio: Annotated[FiniteFloat, Field(ge=0, le=1)]`: `min(1.0, (sold_out + 0.5 * critical) / total)` eğer `total > 0` ise, yoksa `0.0`).
     - `generated_at: UTCDateTime`, `currency: Literal["TRY"] = "TRY"`.
   - Ürün bulunamazsa `404 product_not_found`.
5. `GET /api/v1/brands`
   - Cevap şeması `BrandsResponse`: `brands: tuple[BrandBreakdownItem, ...]` (`brand`, `products: Count`, `offers: Count`, `min_price: Price | None`, `max_price: Price | None`, `storages_gb: tuple[int, ...]`), `generated_at: UTCDateTime`, `currency: Literal["TRY"] = "TRY"`.
   - `read.read_products_summary(conn)` üzerinden hesaplanır; ürün sayısına göre azalan, eşitlikte `fold_text(brand)` sırasıyla döner.
6. `GET /api/v1/platforms`
   - Cevap şeması `PlatformsResponse`: `platforms: tuple[PlatformBreakdownItem, ...]` (`platform`, `platform_name`, `leader_products: Count`, `offered_products: Count`), `generated_at: UTCDateTime`, `currency: Literal["TRY"] = "TRY"`.
   - `read.read_products_summary(conn)` (ve gerekiyorsa platform adları) üzerinden hesaplanır.

### 5. OpenAPI Sözleşmesi ve TypeScript Tipleri
- `python tools/export_openapi.py` ile `web/openapi.json` dosyasını güncelle.
- `web/` klasöründe `npm run api:types` ile `web/src/api/schema.ts` dosyasını güncelle.

### 6. Testler
- `tests/test_api_subresources.py` (yeni test dosyası):
  - `detect_offer_outliers`: `n=0`, `n=1`, `n=2..4` (`ratio_low`), `n>=5` (`hampel_low`), `MAD=0` taban ölçeği koruması, `sold_out`/`error` tekliflerinin dışlanması.
  - Tüm yeni 6 uç için `200 OK`, bilinmeyen ürün için `404 product_not_found`, geçersiz parametrelerde `422 invalid_request`.
  - `/offers` için `platform` filtresi ve `include_outliers=false` davranışı.
  - `/statistics` için `platform_low_10d` ve `scarcity_ratio` doğrulaması.
  - Yeni uçlar için `ETag` ve `If-None-Match` ile `304 Not Modified` doğrulaması.
  - `/brands` ve `/platforms` sıralama/toplam tutarlılığı.
- `tests/test_web_gateway.py`: Yeni 6 yolun `API_PATH` deseninden geçtiğini ve ağ geçidinden iletildiğini doğrula.
- `tests/test_database_read.py`: DB test fixture'ları ile `read_platform_lows_10d` (10 gün penceresi içi/dışı ve tamamlanmamış tur ayrımı) için en az 1–2 odaklı test ekle.

## Kesin Yasaklar
- `app/ml/`, `config/`, `app/database/migrations/`, `app/ui/`, `app/web_gateway.py`, `docs/gecmis.md` ve `web/src/` (`web/src/api/schema.ts` hariç) dosyalarına DOKUNMA.
- Mevcut 13 ucun URL, durum kodu ve JSON cevap yapısını DEĞİŞTİRME.
- Canlı veritabanına bağlanma, internete/sitelere istek atma.
- Commit mesajında veya PR açıklamasında `Co-Authored-By` satırı veya herhangi bir yapay zekâ imzası (Claude, AI vb.) EKLEME. Yazar yalnız kullanıcıdır; Türkçe açık ve kısa commit/PR metni kullan.

## Zorunlu Doğrulama (PR öncesi hepsi geçmeli)
- `pytest -q` (DB env tanımlı değilse yalnız DB testleri atlanabilir; yazdığın DB dışı yeni testlerin hiçbiri atlanmamalı)
- `black --check app tests tools`
- `flake8 app tests tools`
- `python tools/export_openapi.py --check`
- `web/` içinde: `npm run api:types:check` ve `npm run typecheck`
```
