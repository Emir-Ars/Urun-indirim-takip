# Alıcı + Satıcı Karar Destek Platformu Planı (Claude Duet + Yerel Araç)

Son güncelleme: 25 Aralık 2026 (Faz 1 PR #7 `894f1a4`, PR #8 `f4dd004`, Faz 2 PR #9 `3dd8b7f`, PR #10 `f6f0767`, PR #11 `3bedcfb` + canlı yerel web `127.0.0.1:8504/satici` kabulü tamamlandı; Faz 3'ün 4 adımlı planı onaylandı, Adım 3.1 `715c86c` + `84880f1` ile tamamlandı, Adım 3.2 `3a05489` ile, Adım 3.3 `88f07c4` ile tamamlandı, Adım 3.4 `2fe0867` ve Adım 3.5 (uyarı üretimi) `eb9dc9e` ile kod/CI olarak tamamlandı; Faz 3 canlı yerel web kabulü 25 Aralık'ta tamamlandı, kabulde bulunan iki eksik PR #12 `e1542d3` ile giderildi).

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
| **Faz 1 — API Düzenlemesi & REST Alt Kaynakları** | **Claude Duet (PR #7)** + Yerel inceleme | `app/api/main.py` → `app/api/routers/` (`system`, `products`, `predictions`) modülerleştirme; `app/api/outliers.py` (Hampel/MAD + `n<5` oran kuralı); `read_platform_lows_10d` / `read_product_statistics` / `read_platform_breakdown`; yeni `GET` uçları (`/offers`, `/history`, `/cimri-history`, `/statistics`, `/brands`, `/platforms`); OpenAPI & `schema.ts`; testler | ✅ Tamamlandı (PR #7, `894f1a4`, CI `50314569692` 4/4 yeşil; yerelde `3.132` Python + `88` Web testi geçti) |
| **Faz 2 — Satıcı Fiyat Motoru & Simülatör** | **Claude Duet (PR #9 ✅, PR #10 ✅, PR #11 ✅)** + Yerel kabul | **PR #9 (✅):** Saf Python `app/seller/pricing.py` (2026 TR çift başabaş `P_econ`/`P_cash` ve %1 stopaj, 3 strateji bandı, Buybox eşitleme yasağı, kuruş katkı kırılımı, 0–100 Güven Skoru, 40.000 TL kredi eşiği ve 10g kuralı uyarıları) + `GET /api/v1/seller/overview` ve `GET /api/v1/seller/products/{product_key}/pricing-advice` (`web_gateway.py` değişmeden) + 10g dip penceresi düzeltmesi. **PR #10 (✅):** React `/satici` Paneli (Fiyat Simülatörü, ECharts Rakip Strip Plot, 3 Bant Kartı, Doğal Sıklık Risk Kartı). **PR #11 (✅):** `app/api/shadow_preview.py` dosya imzalı (`st_size`+`st_mtime_ns`) ve `threading.Lock` korumalı bellek önbelleği + `*99 TL` metin düzeltmesi | ✅ Canlı yerel web kabulü tamamlandı (`3dd8b7f`, `f6f0767`, `3bedcfb`; `main` CI `50773695393` 4/4 yeşil; `3.276 passed, 1 skipped`, `web/` 6/6 `108` test ve `127.0.0.1:8504/satici` doğrulandı; isteğe bağlı Docker `8503` kabulü ayrı) |
| **Faz 3 — Satıcı Portföyü & Asenkron Telefon Ekleme** | **Adım 3.1–3.5 Yerel** (22 Aralık kararı) | [Bölüm 5](#5-faz-3--onaylanan-4-adımlı-uygulama-planı-21-aralık-2026): Adım 3.1 (`006_seller_and_jobs.sql`, 3. rol `fiyat_takip_seller`, teslim uyumu), Adım 3.2 (portföy/uyarı/iş API + `web_gateway.py` izinli yazma), Adım 3.3 (`app/worker/` asenkron telefon ekleme), Adım 3.4 (React Portföyüm + "+ Telefon Ekle" modalı), Adım 3.5 (uyarı üretimi) | Onaylandı (21 Aralık), Adım 3.1–3.3 tamamlandı, Adım 3.4 ve 3.5 kod/CI (22 Aralık) ve canlı yerel web kabulü (25 Aralık) tamamlandı; `_test` DB + canlı DB `migrate` + Vitest + Docker `worker` servisi / yerel web kabulü |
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

---

## 4. Faz 2 (PR-2) Hazır Türkçe Claude Duet Promptu (Backend Fiyat Öneri Motoru + Satıcı API)

> Aşağıdaki metni olduğu gibi kopyalayıp Claude Duet'e yeni görev olarak verin.

```text
Bu görevde yalnızca Faz 2 / PR-2 kapsamını (Saf Python Satıcı Fiyat Öneri Motoru, salt okunur Satıcı API uçları, OpenAPI sözleşmesi ve Python testleri) uygulayıp tek bir temiz PR açacaksın. React UI bileşenleri (PR-3), DB migration'ları / yazma uçları ve `app/web_gateway.py` değişiklikleri (Faz 3) bu PR'da YAPILMAYACAK.

## Hedef
Mevcut salt okunur sözleşmeyi ve `app/web_gateway.py` `GET` kısıtını hiç bozmadan (hem yerel web `8504` hem Docker `8503` üzerinde `ETag / 304` ile anında çalışacak şekilde):
1. `app/seller/pricing.py` içinde deterministik, test edilebilir **Satıcı Fiyat Öneri & Çift Başabaş Motoru**nu kurmak.
2. `app/api/routers/seller.py` altında `GET /api/v1/seller/overview` ve `GET /api/v1/seller/products/{product_key}/pricing-advice` uçlarını eklemek.
3. `app/api/shadow_preview.py` içine toplu okuma yardımcısı (`preview_for_products`) eklemek ve `/statistics` + satıcı 10 günlük dip penceresini ürünün son tamamlanan tur zamanına sabitlemek (eski Docker teslim paketlerinde pencerenin boş düşmesini önlemek için).

## Yapılacaklar

### 1. Saf Python Fiyat Öneri Motoru (`app/seller/__init__.py` ve `app/seller/pricing.py`)
- **Bütün parasal tutarlar TRY kuruş tam sayı (`int`)**, oranlar `float` (`0.0..1.0`) olacak; kuruş yuvarlamalarında `math.ceil` / `round` tutarlı ve deterministik kullanılacak.
- **Varsayılan 2026 Türkiye pazaryeri tarifeleri (`PLATFORM_TARIFFS`):**
  - `trendyol`: `commission_rate=0.07`, `commission_includes_vat=True`, `shipping_kurus=9834`, `service_fee_kurus=1319` (`is_same_day_ship=True` ise `599`).
  - `hepsiburada`: `commission_rate=0.07`, `commission_includes_vat=True`, `shipping_kurus=9834`, `service_fee_kurus=1140`.
  - Diğer/genel platform varsayılanı: `commission_rate=0.07`, `commission_includes_vat=True`, `shipping_kurus=9834`, `service_fee_kurus=1200`.
  - Kullanıcı/istek parametreleri bu varsayılanları tek tek geçersiz kılabilir (`commission_rate`, `commission_includes_vat`, `shipping_kurus`, `service_fee_kurus`, `is_same_day_ship`, `return_risk_rate`, `min_net_margin`).
- **2026 TR Çift Başabaş ve Kâr Hesabı (`VAT_RATE = 0.20`, `%1 e-ticaret stopajı WITHHOLDING_RATE = 0.01`):**
  - `r_eff = commission_rate` (eğer `commission_includes_vat` ise), aksi halde `commission_rate * (1 + VAT_RATE)`.
  - `fixed_costs = cost_kurus + round((1.0 + return_risk_rate) * (shipping_kurus + service_fee_kurus))` (KDV dahil alış maliyeti `cost_kurus` verilmişse).
  - Ekonomik başabaş: `denom_econ = 1.0 - r_eff - min_net_margin`; `P_floor_econ = math.ceil(fixed_costs / denom_econ)`.
  - Nakit hakediş başabaşı: `denom_cash = 1.0 - r_eff - (WITHHOLDING_RATE / (1.0 + VAT_RATE)) - min_net_margin`; `P_floor_cash = math.ceil(fixed_costs / denom_cash)`.
  - Güvenlik sınırı: `denom_cash <= 0.05` ise açık `ValueError` fırlat (API'de `422 invalid_request` döner).
  - Verilen herhangi bir fiyat `P` (kuruş) için `calculate_economics(price_kurus, ...)` hesapla:
    - `commission_kurus = round(P * r_eff)`
    - `withholding_kurus = round((P / (1.0 + VAT_RATE)) * WITHHOLDING_RATE)`
    - `net_payout_kurus = P - commission_kurus - shipping_kurus - service_fee_kurus - withholding_kurus`
    - KDV hariç net kâr ve marj: `revenue_ex_vat = P / (1.0 + VAT_RATE)`, `cost_ex_vat = cost_kurus / (1.0 + VAT_RATE)`, `ops_ex_vat = ((1.0 + return_risk_rate) * (shipping_kurus + service_fee_kurus) + P * r_eff) / (1.0 + VAT_RATE)`, `net_profit_ex_vat_kurus = round(revenue_ex_vat - cost_ex_vat - ops_ex_vat)`, `net_margin_pct = net_profit_ex_vat_kurus / revenue_ex_vat`, `cash_surplus_kurus = net_payout_kurus - cost_kurus`.
  - Eğer `cost_kurus is None` ise taban (`p_floor_econ_kurus`, `p_floor_cash_kurus`) ve kâr/marj/nakit fazlası alanları `None` döner ve `cost_missing` uyarısı üretilir.
- **Aykırı değer temizliği ve piyasa özeti:**
  - Mevcut `app/api/outliers.py -> detect_offer_outliers` fonksiyonunu doğrudan kullan (`platform` verilmişse o platformun sayfaları, verilmemişse her platform ayrı küme olarak temizlenir).
  - Temiz aktif rakiplerden (`outcome == "offer"` ve `current_price is not None` ve `not is_outlier`) artan sıralı `p1`, `p2`, `p_med` hesaplanır.
  - Kıtlık oranı: `s_eff = min(1.0, (sold_out_count + 0.5 * critical_stock_count) / total_listings)` (toplam `0` ise `0.0`).
  - 30 günlük oynaklık: `sigma_30d = (volatility_30d / 100.0)` (yoksa `0.0`).
  - Gölge düşüş olasılığı `p_drop` (`preview` durumundaysa `forecast["probability"]`, yoksa `0.0`; `has_drop_signal = probability is not None`).
- **3 Strateji Bandı (`fast`, `balanced`, `margin`):**
  - Katsayılar:
    - `fast`: `(w1=0.70, w2=0.20, w3=0.10, delta_sc=0.020, lambda_risk=0.60, kappa_vol=0.30, delta_pos=-0.004, undercut_kurus=1000)`
    - `balanced`: `(w1=0.45, w2=0.30, w3=0.25, delta_sc=0.030, lambda_risk=0.45, kappa_vol=0.15, delta_pos=0.000, undercut_kurus=0)`
    - `margin`: `(w1=0.20, w2=0.30, w3=0.50, delta_sc=0.045, lambda_risk=0.20, kappa_vol=0.00, delta_pos=0.012, undercut_kurus=0)`
  - Çapa `p_anchor` (ve `p1`/`p2`/`p_med` kenar durumları):
    - `n_clean == 0`: aktif temiz rakip yok → geçmiş referansa (`low_30d`, `high_30d`, `target_price`) düş ve `no_active_competitors` uyarısı ver.
    - `n_clean == 1`: `hist_ref = low_30d or p1`; `p_anchor = 0.60 * p1 + 0.40 * hist_ref` (`p2 = p1`, `p_med = p1`) ve `single_competitor` uyarısı ver.
    - `n_clean >= 2`: `p2 = clean[1]`, `p_med = median(clean)`; `p_anchor = w1 * p1 + w2 * p2 + w3 * p_med`.
  - Kuruş katkı kırılımı (`ContributionBreakdown`):
    - `anchor_kurus = round(p_anchor)`
    - `scarcity_premium_kurus = round(p_anchor * delta_sc * s_eff)`
    - `drop_risk_adjustment_kurus = -round(p_anchor * lambda_risk * (p_drop * 0.05))` (`p_drop` yoksa `0`)
    - `volatility_buffer_kurus = -round(p_anchor * kappa_vol * sigma_30d)`
    - `gap_recovery_kurus`: yalnız `balanced` ve `margin` modlarında ve `n_clean >= 2` ve `(p2 - p1) > 0.015 * p1` ise `round(0.25 * (p2 - p1))`, yoksa `0`
    - `positioning_kurus = round(p_anchor * delta_pos) - undercut_kurus`
    - `raw_kurus = max(100, anchor_kurus + scarcity_premium_kurus + drop_risk_adjustment_kurus + volatility_buffer_kurus + gap_recovery_kurus + positioning_kurus)`
  - Güvenlik duvarı ve yuvarlama:
    - Piyasa tavanı `p_cap`: `high_30d` varsa `min(round(1.02 * high_30d), round(1.08 * p_med))` (`s_eff >= 0.70` ise `round(1.05 * high_30d)`), yoksa `round(1.08 * p_med)`.
    - Sert taban `p_floor`: `p_floor_cash` varsa uygulanır (`p_floor > p_cap` olsa bile taban baskındır).
    - `clamped = min(raw_kurus, p_cap)` ve varsa `clamped = max(clamped, p_floor)`.
    - Psikolojik yuvarlama (`*99` TL = `9900` kuruş sonu): `rounded = (clamped // 10000) * 10000 - 100` eğer `(clamped % 10000) <= 1000` ise, aksi halde `(clamped // 10000) * 10000 + 9900` (veya `clamped` sınırını aşmayacak en yakın `*99` TL; taban `p_floor` altına düşerse `p_floor` üstündeki en yakın `*99` TL ya da `math.ceil(p_floor / 100) * 100`'e yukarı).
    - **Rekabet Kurumu / Buybox birebir eşitleme yasağı:** Temiz `p1` varsa ve `abs(price - p1) < 1000` (10 TL) ise: `fast` için `p1 - 1000` (taban `p_floor` izin veriyorsa, yoksa `max(p_floor, p1 + 1000)`), `balanced` ve `margin` için `p1 + 1000` uygula.
    - Monotoniklik: `fast <= balanced <= margin` (ve hepsi `>= p_floor`).
  - Önerilen ana bant varsayılan olarak `"balanced"` (kuruş cinsinden `recommended_price_kurus` ve kısa Türkçe gerekçe metni).
- **0–100 Güven Skoru (`confidence_score` & `confidence_level`):**
  - `c_n = min(1.0, log(1 + n_clean) / log(9))`
  - `c_fresh = exp(-price_age_hours / 24.0)` (yaş yoksa `0.0`)
  - `c_disp = max(0.2, min(1.0, 1.0 - (cv_offers / 0.15)))` (`n_clean < 2` ise `0.2`)
  - `c_plat = 1.0` (2 aktif platform varsa, 1 ise `0.65`, 0 ise `0.0`)
  - `c_hist = min(1.0, history_days / 30.0)`
  - `score = round(100 * (0.30*c_n + 0.25*c_fresh + 0.15*c_disp + 0.15*c_plat + 0.15*c_hist))` (`>=75`: `"high"`, `>=45`: `"medium"`, `<45`: `"low"`).
- **Deterministik Uyarı Kodları (`SellerWarning` — `code`, `severity: Literal["info","warning","critical"]`, `message`):**
  - `cost_missing` (`info`): Maliyet girilmediği için başabaş koruması devre dışıdır.
  - `price_war_below_floor` (`critical`): En ucuz temiz rakip nakit tabanınızın altında.
  - `target_below_floor` (`critical`): Girilen hedef fiyat nakit tabanınızın altında.
  - `high_drop_risk` (`warning`): 7 günde ≥%5 piyasa düşüş riski yüksek (`p_drop >= 0.50`).
  - `single_competitor` (`warning`): Yalnız tek temiz rakip bulundu; fiyat geçmişi ağırlığı artırıldı.
  - `no_active_competitors` (`warning`): Stokta temiz rakip teklifi yok; öneri geçmiş verilere dayandı.
  - `high_scarcity` (`info`): Rakip arz daralıyor (`s_eff >= 0.70`); marj koruma fırsatı.
  - `cross_platform_gap` (`info`): Trendyol ve Hepsiburada en ucuz fiyatları arasında %3'ten büyük makas var.
  - `credit_threshold_40k` (`info`): `not is_refurbished` ve öneri (`balanced`) `40_000_00 < P <= 41_600_00` aralığında ve (`p_floor is None` veya `p_floor <= 39_999_00`) ise *"39.999 TL ile tüketici kredisi vade üst sınırı 3 aydan 12 aya çıkabilir."*
  - `ten_day_rule_reference` (`warning`): Seçili platformun (veya en düşük platformun) son 10 günlük dibi mevcutsa ve öneri/hedef kıyaslanıyorsa Ticaret Bakanlığı 10 gün kuralı referans bilgisini ver (indirim ilanı yapılıyorsa bu fiyatın altı baz alınmalı).
  - `stale_data` (`warning`): Veri yaşı 18 saatten eski.
- **Pazar Konumu ve Doğal Sıklık:**
  - `evaluation_price = target_price_kurus or recommended_price_kurus` için temiz aktif rakipler içinde sıra (`rank`), toplam temiz rakip (`total_active_competitors`), bizden ucuz rakip sayısı (`cheaper_count`), en ucuza fark (`diff_vs_min_kurus`, `diff_vs_min_pct`).
  - Doğal sıklık: `probability` varsa `out_of_10 = round(probability * 10)` (*"Benzer 10 durumun yaklaşık X'inde piyasa dibi 7 günde %5+ düştü"*, `is_shadow_preview=True`).

### 2. Toplu Gölge Ön İzleme (`app/api/shadow_preview.py`)
- `preview_for_products(products, config=None, now=None) -> dict[int, dict]` fonksiyonunu ekle:
  - Klasör yoksa veya hiç kayıt yoksa tek seferde tüm ürünler için `unavailable` (`shadow_record_missing`) döndür.
  - `_completed_records` bir kez okunur ve `source_snapshot`/`build_series` çağrıları `snapshot_sha256` bazında önbelleklenir (60 ürün için diski 60 kez okumaz).
  - Mevcut `preview_for(product, config=None, now=None)` davranışı değişmeden korunur; `numpy`/`sklearn`/`lightgbm`/`pickle` yüklenmez.

### 3. 10 Günlük Dip İyileştirmesi ve Satıcı Salt Okunur SQL (`app/database/read.py`, `app/api/routers/products.py`)
- `read_product_statistics(conn, product_key: str, reference_at: datetime | None = None)`: `reference_at is None` ise ürünün son tamamlanan tur zamanını (`snapshot.current.last_checked_at or snapshot.current.run_finished_at`) esas al (`snapshot.current is None` veya zaman yoksa `platform_lows_10d = ()`). Böylece `/api/v1/products/{product_key}/statistics` ve satıcı ucu eski teslim paketlerinde de tutarlı 10 günlük dip döndürür.
- `read_seller_overview_inputs(conn) -> tuple[ProductSnapshotLite, ...]` veya `read_seller_overview(conn)` ekle: Yalnız mevcut 8 salt okunur nesneden `_read_transaction` içinde `SELECT` yaparak bütün etkin ürünlerin özet satırını, son tur tekliflerini (`listing_checks` + `listings` + `platforms`), `low_30d`/`high_30d` kapsam bilgisini ve son tur platform 10g dibini tek işlemde verimli biçimde oku.

### 4. Yeni Satıcı Router'ı, Şemalar ve API Uçları
- `app/api/main.py`: `OPENAPI_TAGS` içine `"Satıcı"` etiketini ekle ve `app/api/routers/seller.py` router'ını bağla.
- `app/api/schemas.py` & `app/api/models.py`: Strict `APIModel` şemaları ve dönüştürücüler (`currency: Literal["TRY"] = "TRY"`, parasal alanlar TRY kuruş tam sayı, UTC zamanlar).
- **Uç 1:** `GET /api/v1/seller/overview` (`SellerOverviewResponse`):
  - Her etkin ürün için: `product`, `state`, `market_min_kurus`, `market_median_kurus`, `recommended_balanced_kurus`, `recommended_fast_kurus`, `recommended_margin_kurus`, `scarcity_ratio`, `active_competitor_count`, `outlier_count`, `drop_probability` (gölge ön izlemeden, `showable=False` veya kayıt/manifest hatasında 503 fırlatmak yerine `None` ve `shadow_state` ile güvenli düşüş yapar!), `natural_frequency_out_of_10`, `confidence_score`, `confidence_level`, `platform_low_10d`, `warning_codes`, `is_stale`, `checked_at`.
  - Ayrıca toplam özet sayıları (`total_products`, `ready_advice_count`, `high_drop_risk_count`, `high_scarcity_count`, `stale_count`).
- **Uç 2:** `GET /api/v1/seller/products/{product_key}/pricing-advice` (`SellerPricingAdviceResponse`):
  - İsteğe bağlı sorgu parametreleri (hepsi doğrulanmış ve güvenli sınırlı):
    - `platform: PlatformFilter = None`
    - `target_price_kurus: PriceFilter = None`
    - `cost_inc_vat_kurus: PriceFilter = None`
    - `shipping_inc_vat_kurus: Annotated[int | None, Query(ge=0, le=10_000_000)] = None`
    - `service_fee_inc_vat_kurus: Annotated[int | None, Query(ge=0, le=10_000_000)] = None`
    - `commission_rate: Annotated[float | None, Query(ge=0.0, le=0.5)] = None`
    - `commission_includes_vat: bool = True`
    - `is_same_day_ship: bool = False`
    - `return_risk_rate: Annotated[float, Query(ge=0.0, le=0.3)] = 0.0`
    - `min_net_margin: Annotated[float, Query(ge=0.0, le=0.5)] = 0.0`
    - `is_refurbished: bool = False`
  - Ürün yoksa `404 product_not_found`; geçersiz marj/komisyon toplamında (`ValueError`) `422 invalid_request`.
  - Gölge ön izleme okumasında dosya/manifest hatası olursa (`shadow_display.READ_ERRORS`) satıcı fiyat danışmanını çökertmek yerine `shadow_preview.state = "unavailable"` olarak güvenli düşüş yap.
  - Yanıtta: `product`, `state`, `applied_tariff` (kullanılan platform, komisyon, kargo, hizmet bedeli, stopaj oranı), `market_summary` (`p1`, `p2`, `p_med`, `low_30d`, `high_30d`, `volatility_30d`, `scarcity_ratio`, `clean_count`, `outlier_count`, `platform_low_10d`), `offers` (Hampel/MAD bayraklı `OfferWithOutlierResponse` listesi), `breakeven` (`floor_econ_kurus`, `floor_cash_kurus`, `target_economics`), `bands` (`fast`, `balanced`, `margin` — her birinde `recommended_price_kurus`, `diff_vs_target_kurus`, `economics`, `breakdown`, `position`, `rationale`), `recommended_strategy: Literal["balanced"] = "balanced"`, `confidence`, `risk_signal` (`state`, `probability`, `baseline_probability`, `baseline_diff`, `natural_frequency_out_of_10`, `anchor_day`, `target_start`, `target_end`, `is_shadow_preview: bool`, `reasons`), `warnings`, `generated_at`, `currency`.

### 5. OpenAPI Sözleşmesi ve TypeScript Tipleri
- `python tools/export_openapi.py` ile `web/openapi.json` dosyasını güncelle.
- `web/` klasöründe `npm run api:types` ile `web/src/api/schema.ts` dosyasını güncelle.

### 6. Testler
- `tests/test_seller_pricing.py` (yeni):
  - 2026 TR çift başabaş (`P_econ` vs `P_cash`, %1 stopaj ayrımı, `commission_includes_vat=True/False`, `is_same_day_ship=True/False`, `cost_kurus=None`, aşırı yüksek marjda `ValueError`).
  - Hampel/MAD temizliği sonrası 3 bant hesabı, katkı kırılımı, psikolojik `*99` TL yuvarlama, Buybox birebir eşitleme yasağı (`|P - p1| >= 1000`), monotoniklik (`fast <= balanced <= margin`).
  - Kenar durumları: `n=0`, `n=1`, `p1 < floor` zarar savaşı, `s_eff >= 0.70` kıtlık, çapraz platform makası, `40.000 TL` kredi eşiği uyarısı (`not is_refurbished` vs `is_refurbished`), 10 gün kuralı uyarısı, bayat veri.
  - Güven skoru aralıkları (`0..100`) ve doğal sıklık yuvarlaması.
- `tests/test_api_seller.py` (yeni):
  - `GET /api/v1/seller/overview` ve `GET /api/v1/seller/products/{product_key}/pricing-advice` (`200 OK`, `404`, `422` geçersiz marj/komisyon, sorgu parametresi geçersiz kılma, `ETag`/`304`, gölge kayıt yok/bozuk iken güvenli düşüş).
  - Subprocess testinde `app.seller.pricing` ve `create_app()` çağrısının `numpy`, `sklearn`, `lightgbm` ve `pickle.load`/`loads` yüklemediğini doğrula.
- `tests/test_web_gateway.py`: Yeni 2 satıcı `GET` yolunun ağ geçidinden geçtiğini ve `POST` isteğinin hâlâ `405` döndüğünü doğrula.
- `tests/test_api_subresources.py` / `tests/test_database_read.py`: 10 günlük dip penceresinin son tamamlanan tur zamanına göre çalıştığını doğrula.

## Kesin Yasaklar
- `app/ml/`, `config/`, `app/database/migrations/`, `app/ui/`, `app/web_gateway.py`, `docs/gecmis.md` ve `web/src/` (`web/src/api/schema.ts` hariç) dosyalarına DOKUNMA.
- Mevcut tüm `GET` uçlarının URL, durum kodu ve JSON sözleşmesini BOZMA.
- Canlı veritabanına bağlanma, internete/sitelere istek atma.
- Commit mesajında veya PR açıklamasında `Co-Authored-By` satırı veya herhangi bir yapay zekâ imzası (Claude, AI vb.) EKLEME. Yazar yalnız kullanıcıdır; Türkçe açık ve kısa commit/PR metni kullan.

## Zorunlu Doğrulama (PR öncesi hepsi geçmeli)
- `pytest -q` (DB env tanımlı değilse yalnız DB testleri atlanabilir; yazdığın DB dışı yeni testlerin hiçbiri atlanmamalı)
- `black --check app tests tools`
- `flake8 app tests tools`
- `python tools/export_openapi.py --check`
- `web/` içinde: `npm run api:types:check` ve `npm run typecheck`
```

---

## 5. Faz 3 — Onaylanan 4 Adımlı Uygulama Planı (21 Aralık 2026)

Faz 2 (`app/seller/pricing.py`, satıcı `GET` uçları, `/satici` paneli, PR #11 önbellek + `*99 TL` düzeltmesi ve `127.0.0.1:8504/satici` canlı kabulü) tamamlandıktan sonra Faz 3 için onaylanan kesin uygulama sırası ve iki mimari karar aşağıdadır. Kırmızı çizgiler (`app/ml/` dondurması, 5 Ocak 2027 kesin değerlendirme kapısı, `001`–`005` migration dokunulmazlığı, TRY kuruş tam sayı standardı ve `fiyat_takip_api` salt okunurluğu) aynen korunur.

### Onaylanan 2 Mimari Karar
1. **Teslim paketi (`app/delivery`) ve haftalık yedek:** `006` tabloları teslim şema doğrulamasında izinli tanınır; ancak dışarı verilen teslim paketinde (`Export`) satıcının kişisel alış maliyetleri ve iş kuyruğu **taşınmaz** (boş gelir). Mevcut 8 piyasa tablosu ve haftalık yedek doğrulaması aynen sürer.
2. **Siteden "+ Telefon Ekle" ve `config/discovery.json`:** Girilen `Marka + Model + Depolama` hedefi `config/discovery.json` içinde yoksa worker mevcut `discovery --target` → `collection --prefix` (katalog eşitlemesi dahil) hattını çalıştırır ve hedefi kilit altında atomik olarak ekler. 22 Aralık: arama önizleme olarak ayarın geçici kopyasıyla yapılır; katalog ve hedef ancak istenen kapasite kesin bulununca yazılır; otomatik Git commit yapmaz (katalog değişikliği kullanıcı kontrolünde kalır).

### Adımlar

| Adım | Nerede / PR | Kapsam ve Dosyalar | Doğrulama |
|---|---|---|---|
| **Adım 3.1** | **Yerel** (canlı DB + `migrations/`) | `app/database/migrations/006_seller_and_jobs.sql` (`seller_listings`, `scrape_jobs`, `idempotency_keys`, `price_recommendations`, `seller_alerts` — TRY kuruş `integer`, `products(product_id)` FK, kısmi tekil indeksler); `app/database/connection.py` (`SELLER_DATABASE_URL`); 3. rol `fiyat_takip_seller` / `fiyat_takip_seller_test` (mevcut fiyat/tur tablolarına yazamaz, `fiyat_takip_api` salt okunur kalır); `app/delivery/database.py` şema doğrulama uyumu; `tests/test_database.py` ve `tests/test_delivery*.py`. Zamanlanmış 22:00 turunun `pending migration` kilidine takılmaması için aynı adımda hem `_test` hem canlı `fiyat_takip` veritabanına kontrollü `migrate` uygulanır | `_test` DB ile tam `pytest`, `black`, `flake8`, `doc_check`, canlı DB `migrate` + CI yeşil |
| **Adım 3.2** | **Yerel** (22 Aralık kararı) | `app/database/seller_store.py` (ham SQL CRUD, `version` / `If-Match` yarış koruması, soft delete, 3 durumlu atomik `idempotency_keys`, `scrape_jobs` kuyruklama/listeleme/iptal); `app/api/routers/portfolio.py` + `app/api/routers/jobs.py` (`GET/POST/PATCH/DELETE /api/v1/seller/listings`, `GET/PATCH /api/v1/seller/alerts`, `POST /api/v1/seller/onboarding-jobs` [`202 Accepted` + `Idempotency-Key` + `Location` + `Retry-After`], `GET /api/v1/jobs`, `GET /api/v1/jobs/{id}`, `POST /api/v1/jobs/{id}/cancel`); `app/web_gateway.py` yalnız izinli satıcı/iş yollarına yazma ve başlık aktarımı (`SELLER_DATABASE_URL` yoksa mevcut salt okunur uçlar bozulmadan çalışır) ve yazma isteklerinde `Host`/`Origin` denetimi; aynı telefonun aktif işi varsa o iş döner, telefon katalogdaysa `409`; OpenAPI + `schema.ts` + testler | `_test` DB `pytest`, `black`, `flake8`, `export_openapi --check`, `web/` tip kontrolü + CI yeşil |
| **Adım 3.3** | **Yerel** (22 Aralık kararı) | `app/worker/` (Redis/Celery olmadan saf PostgreSQL `FOR UPDATE SKIP LOCKED`, worker'ın tek ve havuzsuz bağlantısında `pg_try_advisory_lock`, `data/scrape.lock` uyumu; zamanlanmış tur/gölge/keşif saatlerinden önce çekilme; kısa transaction + heartbeat + bayat iş kurtarma *sweeper*; Windows `CREATE_NEW_PROCESS_GROUP` + süreç ağacı temizliği ve Linux `start_new_session` + `os.killpg` uyumu; pipe deadlock'suz geçici dosyaya log); `onboard_product` (`config/discovery.json` atomik ekleme → `discovery --target` → `catalog_sync` → `collection --prefix`) ve `refresh_product`; işbirlikçi iptal + testler | Birim + `_test` DB worker testleri, `black`, `flake8` + CI yeşil |
| **Adım 3.4** | **Yerel** (22 Aralık kararı) | `/satici` sayfasında **Portföyüm** (kayıtlı maliyet/hedef/strateji, düzenle/sil, simülatörden tek tıkla "Portföye Kaydet", uyarı kapatma) + **"+ Telefon Ekle" modalı** (`Marka + Model + Depolama GB` + opsiyonel `network` / `exclude_terms`) + TanStack Query v5 canlı ilerleme çubuğu ve iptal düğmesi + Vitest testleri; `scripts/yerel_web.ps1` worker'ı siteyle birlikte açar ve kapatır (`app.worker --supervised`) | `web/` 6/6 + `build`, CI yeşil ve canlı yerel web (`127.0.0.1:8504/satici`) kabulü |
| **Adım 3.5** | **Yerel** (22 Aralık kararı) | Uyarı üretimi: `app/seller/alerts.py` (saf kurallar) + `app/worker/alerts.py` (yeni turda veya portföy değişince, siteye istek atmadan) + `seller_store.sync_alerts`; dört uyarı (`price_war_below_floor`, `target_below_floor`, `competitor_below_target` %3/%2, `high_scarcity`), sitede tutarlı açıklama. Yeni migration yok; düşüş riski uyarısı 5 Ocak 2027 sonrasına bırakıldı. Ayrıntı: [teknik rehber](teknik.md#portföy-uyarıları) | `_test` DB + Vitest + CI yeşil ve canlı yerel web kabulü |
