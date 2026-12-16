# Gölge Mod Ön İzleme Planı (Claude Duet + Yerel Araç)

Son güncelleme: 16 Aralık 2026 (PR-1 + PR-2 merge edildi, canlı yerel web kabulü tamamlandı; Docker gerçek veri kabulü 22:00 Tur 158 sonrası).

## 1. Amaç ve Kırmızı Çizgiler

Staj sunumu veya teslimi **5 Ocak 2027** kesin değerlendirme tarihinden önce yapılırsa, web arayüzünde **"Tahmin gösterimi kapalı"** kutusu göstermek yerine dondurulmuş `R2 + Platt` modelinin gerçek günlük gölge tahminini **açıkça "Gölge Mod · Ön İzleme" etiketiyle** gösterebilmek.

Değişmeyecek kırmızı çizgiler:

- **`app/ml/` altındaki hiçbir dosya değiştirilmez** (`shadow_display.py`, `shadow_evaluation.py`, `shadow.py`, `shadow_records.py`, `models.py` dahil).
- **`config/`, `migrations/` ve `docs/gecmis.md`** PR kapsamında değiştirilmez.
- Resmî `GET /api/v1/products/{product_key}/prediction` ucu, **5 Ocak 2027** kesin değerlendirme kapısı, `python -m app.ml shadow-display` CLI komutu ve yedek Streamlit (`app/ui/`) arayüzü olduğu gibi korunur.
- İstek sırasında `numpy`, `sklearn`, `lightgbm` ve `pickle` yüklenmez; model yeniden eğitilmez ve yeni tahmin üretilmez, yalnızca değişmez resmi `tahmin_*` kayıtları okunur.
- Veri kalitesi yetersiz olan (`showable: false`) ürünlerde olasılık yine gizlenir; yalnızca gerekçeler döndürülür.

İlgili belgeler: [Proje planı](../proje_plani.md#güncel-takip-tablosu) · [Çalışma kuralları](../AGENTS.md) · [Gösterim onayı](ml_teknik.md#tahmin-gösterim-onayı-python--m-appml-shadow-display) · [OpenAPI sözleşmesi](teknik.md#openapi-sözleşmesi-webopenapijson) · [Sunum ve demo rehberi](sunum_demo_rehberi.md) · [Teslim rehberi](teslim.md).

---

## 2. Mimari Kararlar (Neden Böyle?)

### Ayrı salt okunur API ucu: `GET /api/v1/products/{product_key}/shadow-preview`

- Resmî `/prediction` ucunun sözleşmesi (`closed` iken asla olasılık dönmeme; `tests/test_prediction.py` ve `tools/docker_check.py` kabul güvenceleri) bozulmaz.
- `app/web_gateway.py` içindeki `API_PATH = re.compile(r"/api/v1(?:/[A-Za-z0-9_-]+)+")` kuralı bu yolu zaten yalnızca `GET` ile kabul eder; ek yönlendirme veya saldırı yüzeyi açılmaz.

### Yeni salt okunur modül: `app/api/shadow_preview.py`

- Dışa açık fonksiyon: `preview_for(product, config=None, now=None)`.
- `app.ml.shadow_records` (`load_config`, `resolve_path`, `RECORD_PREFIX`, `read_shadow_outputs`, `parse_utc`), `app.ml.shadow_display.source_snapshot` ve `app.ml.series.build_series` yardımcıları kullanılarak değişmez `tahmin_*` klasörleri ve eşleşen `goruntuler/*/snapshot.json` dosyaları (hem yerel `veri_*` hem Docker `goruntuler/{sha256}/snapshot.json` düzeninde) okunur.
- **En son kayıtlı başlangıç günü (`max anchor_day`):** Canlı sitede 00:00–11:00 arası kartın boş kalmaması ve Docker teslim kopyasının sunumdan 1–2 gün önce paketlendiğinde de çalışabilmesi için ürünün resmî kayıtlardaki en son başlangıç günü seçilir. Kartta `anchor_day`, akşam turu saati ve `recorded_at` zamanı açıkça gösterilir.
- **Veri kalitesi kuralı korunur:**
  - `row["showable"]` değeri `False` ise olasılık döndürülmez: `state = "insufficient_data"`, `forecast = None` ve `reasons` (`history_below_30`, `recent_missing_over_30_percent`, `family_not_in_training`).
  - `row["showable"]` değeri `True` ise: `state = "preview"`, `reasons = ()` ve `forecast` dolu döner (`probability`, `baseline_probability` (`r0`), `baseline_diff` (`probability - r0`), `model_name`, `anchor_day`, `anchor_at`, `reference_price_kurus`, `target_start`, `target_end`, `recorded_at`, `listing_count`).
  - Ürünün hiç gölge kaydı yoksa veya kayıt dizini bulunmuyorsa `state = "unavailable"` (`reasons = ("shadow_record_missing",)`), `forecast = None`.
  - Bozuk manifest veya SHA-256 uyuşmazlığında mevcut `/prediction` deseniyle HTTP `503` (`prediction_unavailable`) döndürülür.

### Web arayüzü: `web/src/features/product/PredictionCard.tsx`

- Önce her zamanki gibi resmî `usePrediction(productKey)` çağrılır.
- Resmî durum `"available"` ise (5 Ocak 2027 sonrası onaylı hâl) mevcut resmî kart gösterilir ve `shadow-preview` isteği **hiç atılmaz**.
- Resmî durum `"closed"` ise `useShadowPreview(productKey, { enabled: true })` devreye girer:
  - Kartın üstünde açıkça ayrışan **"Gölge Mod · Ön İzleme"** rozeti ve *"Resmî gösterim onayı 5 Ocak 2027 kesin değerlendirmesine kadar kapalıdır; aşağıda dondurulmuş R2 + Platt modelinin kayıtlı son gölge tahmini ön izleme olarak sunulur."* bilgilendirme notu yer alır.
  - `state === "preview"` iken: 7 günlük düşüş olasılığı + ilerleme çubuğu, sabit taban oran `R0` ve `R0 farkı` (`+X,X puan` / `−X,X puan`), referans 22:00 fiyatı (`anchor_day`), kapsam (`N sayfa`), hedef 7 gün penceresi (`target_start – target_end`), model adı ve kayıt saati gösterilir.
  - `state === "insufficient_data"` iken: olasılık gizli kalır, Türkçe gerekçeler (`formatPredictionReasons`) gösterilir.
  - `state === "unavailable"` veya istek hatasında: mevcut kapalı kart görünümüne güvenli düşüş yapılır; fiyat ve grafik ekranını asla durdurmaz.

---

## 3. İş Bölümü ve Çalışma Sırası (Claude Duet ↔ Yerel Araç)

| Adım | Sorumlu | Kapsam | Çıkış / Doğrulama |
|---|---|---|---|
| **Adım 1** | Yerel Araç | Plan ve bekleyen kapanış belgeleri (`9994fe6`) | ✅ Tamamlandı (`9994fe6`) |
| **Adım 2** | **Claude Duet (PR-1)** | Backend + OpenAPI + Python testleri (`app/api/shadow_preview.py`, `schemas.py`, `main.py`, `openapi.json`, `schema.ts`, `test_shadow_preview.py`, `test_web_gateway.py`) | ✅ Tamamlandı (PR #5, `b7e57be`, CI `49749553722` 4/4 yeşil) |
| **Adım 3** | **Yerel Araç** | PR-1 incelemesi, squash-merge, yerel doğrulama ve gerçek gölge verisi testi | ✅ Tamamlandı |
| **Adım 4** | **Claude Duet (PR-2)** | React web arayüzü + Vitest testleri (`web/src/api/`, `format.ts`, `PredictionCard.tsx` + testler) | ✅ Tamamlandı (PR #6, `0d81ded`, CI `49793944672` 4/4 yeşil) |
| **Adım 5** | **Yerel Araç** | PR-2 incelemesi, squash-merge, yerel `web/` doğrulamaları (6/6, 88 test) ve canlı yerel web (`127.0.0.1:8504`) kabulü (`showable: true`/`false` + `/prediction` = `closed`) | ✅ Tamamlandı (16 Aralık) |
| **Adım 6** | **Yerel Araç** | Belge kapanışı (tamamlandı) ve 22:00 Tur 158 katalog-DB eşitlemesi sonrası taze `Export → Prepare → Start` ile Docker (`127.0.0.1:8503`) gerçek veri kabulü | ⏳ Docker kabulü Tur 158 sonrası bekliyor (`app/delivery/export.py` gölge kayıtlarını pakete dahil eder) |

---

## 4. Claude Duet PR-1 Hazır Türkçe Promptu (Backend + OpenAPI)

> Aşağıdaki metni olduğu gibi kopyalayıp Claude Duet'e yeni görev olarak verin.

```text
Bu görevde yalnızca PR-1'i (Backend salt okunur gölge ön izleme ucu, OpenAPI sözleşmesi ve Python testleri) uygulayıp tek bir temiz PR açacaksın. Web arayüzü bileşenlerini (PredictionCard.tsx vb.) bu PR'da DEĞİŞTİRME; onlar PR-2'de yapılacak.

## Hedef
5 Ocak 2027 kesin değerlendirme kapısı ve `app/ml/` altındaki kodlar hiç değiştirilmeden, web arayüzünün ön izleme modunda okuyabileceği ayrı bir salt okunur API ucu ekle:
`GET /api/v1/products/{product_key}/shadow-preview`

## Yapılacaklar
1. `app/api/shadow_preview.py` (yeni modül):
   - `preview_for(product, config=None, now=None)` fonksiyonunu yaz.
   - `app.ml.shadow_records` (`load_config`, `resolve_path`, `RECORD_PREFIX`, `read_shadow_outputs`, `parse_utc`), `app.ml.shadow_display.source_snapshot` ve `app.ml.series.build_series` yardımcılarını kullan.
   - `records_dir` altında tamamlanmış `tahmin_*` klasörlerini oku; klasör veya kayıt yoksa `state="unavailable"`, `reasons=("shadow_record_missing",)`, `forecast=None` döndür.
   - İlgili ürünün (`product_id`) resmî kayıtlardaki en son `anchor_day` satırını seç (hem yerel `goruntuler/veri_*/snapshot.json` hem Docker `goruntuler/{sha256}/snapshot.json` yapısını `source_snapshot` ile destekle).
   - Kayıtlı satırın `product_key`, `snapshot_captured_at`, `anchor_at`, `features`, `reasons` ve `missing_days_14` bütünlüğünü kontrol et; uyuşmazlık/bozulma varsa `shadow_display.READ_ERRORS` kapsamındaki hataları fırlat ki API `503 prediction_unavailable` döndürsün.
   - `row["showable"]` `False` ise olasılık DÖNDÜRME: `state="insufficient_data"`, `reasons=tuple(sorted(row["reasons"]))`, `forecast=None`.
   - `row["showable"]` `True` ise: `state="preview"`, `reasons=()`, `forecast` içinde `probability` (seçilen model olasılığı), `baseline_probability` (`r0`), `baseline_diff` (`probability - r0`), `model_name`, `anchor_day`, `anchor_at`, `reference_price_kurus`, `target_start`, `target_end`, `recorded_at`, `listing_count` döndür.
   - İstek sırasında `numpy`, `sklearn`, `lightgbm` veya `pickle` kesinlikle yüklenmemeli.

2. `app/api/schemas.py` ve `app/api/main.py`:
   - `ShadowPreviewForecastResponse` ve `ShadowPreviewResponse` (Pydantic `APIModel`, `state: Literal["preview", "insufficient_data", "unavailable"]`, `reasons`, `forecast`, `generated_at` ve tutarlılık doğrulayıcısı) ekle.
   - `app/api/main.py` içinde `GET /api/v1/products/{product_key}/shadow-preview` ucunu ekle (`read.read_product_identity` ile 404 kontrolü, hata durumunda `503 prediction_unavailable`).
   - Mevcut `/api/v1/products/{product_key}/prediction` ucunu ve şemalarını DEĞİŞTİRME.

3. OpenAPI sözleşmesi ve üretilmiş TS tipleri:
   - `.venv/bin/python` (veya ortamdaki Python) ile `python tools/export_openapi.py` çalıştırıp `web/openapi.json` dosyasını güncelle.
   - `web/` klasöründe `npm run api:types` çalıştırıp `web/src/api/schema.ts` dosyasını güncelle.

4. Testler:
   - `tests/test_shadow_preview.py` (yeni):
     - `showable=True` için en son kayıtlı `anchor_day`'i, `baseline_probability`, `baseline_diff`, `reference_price_kurus`, `listing_count` ve pencere tarihlerini doğrula (hem yerel `veri_*` hem Docker `goruntuler/{sha256}` düzeni dahil).
     - `showable=False` (`history_below_30`, `recent_missing_over_30_percent`, `family_not_in_training`) için `state="insufficient_data"` ve `forecast is None` olduğunu (olasılık sızmadığını) doğrula.
     - Kayıt/klasör yokken `state="unavailable"` ve `shadow_record_missing` gerekçesini doğrula.
     - Bozuk manifest/SHA uyuşmazlığında `503 prediction_unavailable` döndüğünü doğrula.
     - Bir subprocess testinde `preview_for` ve `create_app` çağrısının `numpy`, `sklearn`, `lightgbm` ve `pickle.load`/`loads` kullanmadığını doğrula.
   - `tests/test_web_gateway.py`: `/api/v1/products/apple_iphone_15_128gb/shadow-preview` yolunun ağ geçidi izin kuralından geçtiğini doğrula.

## Kesin Yasaklar
- `app/ml/`, `config/`, `migrations/`, `docs/gecmis.md` ve `app/ui/` dosyalarına DOKUNMA.
- `web/src/` altında `web/src/api/schema.ts` dışında başka dosya DEĞİŞTİRME.
- Canlı veritabanına bağlanma, internete/sitelere istek atma.
- Commit mesajında veya PR açıklamasında `Co-Authored-By` satırı veya herhangi bir yapay zekâ imzası (Claude, AI vb.) EKLEME. Yazar yalnız kullanıcıdır; Türkçe açık ve kısa commit/PR metni kullan.

## Zorunlu Doğrulama (PR öncesi hepsi geçmeli)
- `pytest -q` (DB env tanımlı değilse yalnız DB testleri atlanabilir; yazdığın yeni testlerin hiçbiri atlanmamalı)
- `black --check app tests tools`
- `flake8 app tests tools`
- `python tools/export_openapi.py --check`
- `web/` içinde: `npm run api:types:check` ve `npm run typecheck`
```

---

## 5. Claude Duet PR-2 Hazır Türkçe Promptu (Web Arayüzü + Vitest)

> **Ön koşul:** PR-1 incelenip `main`'e merge edilmiş olmalıdır. Aşağıdaki metni olduğu gibi kopyalayıp Claude Duet'e yeni görev olarak verin.

```text
PR-1 `main`'e merge edildi ve `/api/v1/products/{product_key}/shadow-preview` ucu OpenAPI sözleşmesinde (`web/openapi.json` ve `web/src/api/schema.ts`) hazır. Bu görevde yalnızca PR-2'yi (React web arayüzü ve Vitest testleri) uygulayıp tek bir temiz PR açacaksın.

## Hedef
Resmî tahmin gösterimi kapalıyken (`prediction.state === "closed"`), ürün detay sayfasındaki `PredictionCard` bileşeninde kullanıcının gölge modelin kayıtlı son tahminini **"Gölge Mod · Ön İzleme"** etiketiyle şeffaf biçimde görebilmesini sağla. Resmî gösterim açıldığında (`prediction.state === "available"`, yani 5 Ocak 2027 sonrası) mevcut resmî kart davranışı aynen korunmalı ve `shadow-preview` isteği hiç atılmamalıdır.

## Yapılacaklar
1. API istemcisi ve sorgu kancası (`web/src/api/`):
   - `web/src/api/types.ts` (veya mevcut tip dosyası) ve `web/src/api/endpoints.ts`: `getShadowPreview(productKey, options)` ekle (`/api/v1/products/${encodeURIComponent(key)}/shadow-preview`, mevcut `getPrediction` doğrulama/hata kalıbıyla birebir uyumlu).
   - `web/src/api/queries.ts`: `queryKeys.shadowPreview(productKey)` ve `useShadowPreview(productKey, { enabled })` ekle.
   - `web/src/api/index.ts`: yeni tip, endpoint ve hook dışa aktarımlarını ekle.

2. Biçimleme yardımcıları (`web/src/lib/format.ts`):
   - `PREDICTION_REASONS` içine `shadow_record_missing` Türkçe açıklamasını ekle.
   - `baseline_probability` ve `baseline_diff` API'de `0–1` aralığında oran/oran farkıdır; ekranda yüzde ve puan için `100` ile çarpılır (ör. `baseline_diff = 0.127` → `+12,7 puan`, `-0.037` → `−3,7 puan`; `probability`/`baseline_probability` → `%22,9`/`%10,2`). Mevcut Türkçe sayı biçimleme düzeniyle tutarlı yardımcıyı ekle/güncelle ve bu dönüşümü birim testle sına (varsa mevcut format test dosyasında, yoksa `PredictionCard.test.tsx` içinde).

3. `web/src/features/product/PredictionCard.tsx`:
   - Resmî `usePrediction(productKey, { enabled })` her zamanki gibi çalışır.
   - `useShadowPreview(productKey, { enabled: enabled && prediction.data?.state === "closed" })` yalnız resmî durum `"closed"` olduğunda çağrılır (`available` iken ek ağ isteği yok).
   - Resmî durum `"closed"` ve ön izleme:
     - Yükleniyorsa kartta sade yükleme iskeleti göster.
     - `shadowPreview.data?.state === "preview"` ve `forecast` doluysa:
       - Üstte açıkça ayrışan **"Gölge Mod · Ön İzleme"** rozetini ve *"Resmî gösterim onayı 5 Ocak 2027 kesin değerlendirmesine kadar kapalıdır; aşağıda dondurulmuş R2 + Platt modelinin kayıtlı son gölge tahmini ön izleme olarak sunulur."* notunu aynen kullan.
       - 7 gün içinde en az %5 düşüş olasılığı + ilerleme çubuğu, sabit taban oran `R0` ve `R0 farkı` (ör. `Sabit oran R0: %10,2 · Fark: +12,7 puan`), referans 22:00 fiyatı (`anchor_day`), kapsam (`N sayfa`), hedef 7 gün penceresi (`target_start – target_end`), model adı ve kayıt zamanı (`recorded_at`) göster; ayrıca "eski kayıt" uyarısı veya gün eşiği EKLEME.
     - `shadowPreview.data?.state === "insufficient_data"` ise: olasılık GÖSTERME; "Gölge Mod · Ön İzleme" bağlamıyla ürünün neden hariç tutulduğunu (`formatPredictionReasons`) göster.
     - `shadowPreview.data?.state === "unavailable"` veya ön izleme isteği hata verirse: mevcut `"closed"` (Gösterim Kapalı · 5 Ocak 2027 Kesin Değerlendirme Kapısı) görünümüne güvenli düşüş yap; fiyat ve grafik ekranını asla durdurma.

4. Testler:
   - `web/src/api/client.test.ts`: `getShadowPreview` yol ve `productKey` parametre sınırlarını test et.
   - `web/src/features/product/PredictionCard.test.tsx` (yeni):
     - `prediction.state === "available"` iken resmî kartın gösterildiğini ve `shadow-preview` çağrılmadığını doğrula.
     - `prediction.state === "closed"` + `shadowPreview.state === "preview"` iken "Gölge Mod · Ön İzleme" rozeti, olasılık, R0/R0 farkı, referans 22:00 fiyatı ve hedef pencerenin göründüğünü doğrula.
     - `prediction.state === "closed"` + `shadowPreview.state === "insufficient_data"` iken olasılığın gizlendiğini ve gerekçenin göründüğünü doğrula.
     - `prediction.state === "closed"` + `shadowPreview` hata/unavailable iken kapalı kartın güvenli düştüğünü doğrula.

## Kesin Yasaklar
- `app/`, `config/`, `migrations/`, `docs/gecmis.md`, `web/openapi.json` ve `web/src/api/schema.ts` dosyalarına DOKUNMA (`web/openapi.json` ve `web/src/api/schema.ts` otomatik üretilir, elle düzenlenmez).
- Commit mesajında veya PR açıklamasında `Co-Authored-By` satırı veya herhangi bir yapay zekâ imzası (Claude, AI vb.) EKLEME. Yazar yalnız kullanıcıdır; Türkçe açık ve kısa commit/PR metni kullan.

## Zorunlu Doğrulama (`web/` klasöründe hepsi geçmeli)
- `npm run api:types:check`
- `npm run typecheck`
- `npm run lint`
- `npm run format:check`
- `npm test`
- `npm run build`
```

---

## 6. Yerel Doğrulama ve Kapanış Kontrol Listesi

### Her PR incelemesinde (Yerel Araç)

1. `git fetch origin` sonrası PR farkında yasak dosya yok (`app/ml/`, `config/`, `migrations/`, `docs/gecmis.md`, `app/ui/`).
2. Commit ve PR metninde `Co-Authored-By` veya yapay zekâ imzası yok.
3. GitHub Actions (`https://api.github.com/repos/Emir-Ars/Urun-indirim-takip/actions/runs`) aynı SHA'da 4/4 yeşil.
4. Squash-merge ve yerel `git pull` sonrası yerel test/biçim denetimleri yeşil:
   - PR-1 sonrası: `.venv\Scripts\python.exe -m pytest -q`, `black --check app tests tools`, `flake8 app tests tools`, `.venv\Scripts\python.exe tools/export_openapi.py --check`.
   - PR-2 sonrası: `web/` klasöründe `npm.cmd run api:types:check`, `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd run format:check`, `npm.cmd test`, `npm.cmd run build`.

### Canlı yerel web (`127.0.0.1:8504`) ve Docker (`127.0.0.1:8503`) kabulü

- Canlı yerel web sitesinde (`powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\yerel_web.ps1`):
  - `showable: true` bir üründe **"Gölge Mod · Ön İzleme"** rozeti, olasılık, R0/R0 farkı, referans 22:00 fiyatı ve hedef pencere doğru görünür.
  - `showable: false` bir üründe (`recent_missing_over_30_percent` vb.) olasılık gizli kalır ve Türkçe gerekçe görünür.
  - `GET http://127.0.0.1:8000/api/v1/products/<urun>/prediction` çağrısı hâlâ `state: "closed"` döner.
- Docker teslim kopyasında (`127.0.0.1:8503`) taze `Export → Prepare → Start` sonrası kontrol yapılır: gölge kayıt klasörleri pakette varsa aynı ön izleme ve kapalı resmî `/prediction` durumu, pakette yoksa ön izleme `unavailable` → kapalı karta güvenli düşüş doğrulanır (bu durum kabulde kontrol edilip kullanıcıya raporlanır; paket değişikliği ayrı karar ister).
- Kapanışta `docs/teknik.md`, `docs/sunum_demo_rehberi.md`, `proje_plani.md`, `docs/gecmis.md` ve `DEVAM.md` güncellenir; commit/push yalnız kullanıcı açıkça onayladığında yapılır.
