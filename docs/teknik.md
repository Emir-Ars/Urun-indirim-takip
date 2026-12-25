# Teknik rehber

Bu belge, [README](../README.md)'de tanıtılan sistemin başvuru rehberidir:
dosyaların görevleri, komutlar, keşif ve fiyat okuma kuralları, veritabanı,
API ve ekran sözleşmeleri, hata kodları ve bilinen sınırlar. Yalnız sistemin
**bugünkü davranışını** anlatır; tarihli oturum kaydı tutmaz.

- Kararlar, aşama durumu ve açık kararlar: [proje_plani.md](../proje_plani.md)
- ML teknik rehberi (veri denetimi, model, gölge tahmin, gösterim onayı): [ml_teknik.md](ml_teknik.md)
- Docker teslim teknik rehberi (imaj, paket, kabul, gösterim bakımı): [docker_teknik.md](docker_teknik.md)
- Teslim kullanıcısı: [teslim.md](teslim.md)
- Adım adım geçmiş (tarih, commit, CI): [gecmis.md](gecmis.md)
- 20 Ekim 2026'ya kadarki ayrıntılı oturum kayıtları: [arsiv/](arsiv/)

## İçindekiler

- [Dosyalar ve sorumlulukları](#dosyalar-ve-sorumlulukları)
- [Komutlar](#komutlar)
- [Yeni telefon ekleme: bütün kurallar](#yeni-telefon-ekleme-bütün-kurallar)
- [Eklenti yükleyicilerinin sözleşmesi](#eklenti-yükleyicilerinin-sözleşmesi)
- [Keşif nasıl çalışır](#keşif-nasıl-çalışır)
- [Fiyat okuma nasıl çalışır](#fiyat-okuma-nasıl-çalışır)
- [Kimlik kuralları](#kimlik-kuralları)
- [Veritabanı (PostgreSQL)](#veritabanı-postgresql)
- [Cimri geçmişi (bir defalık alım ve aktarım)](#cimri-geçmişi-bir-defalık-alım-ve-aktarım)
- [Yerel API: kurulum ve okuma hesabı](#yerel-api-kurulum-ve-okuma-hesabı)
- [Salt okunur veritabanı okumaları](#salt-okunur-veritabanı-okumaları)
- [Fiyat istatistikleri](#fiyat-istatistikleri)
- [Salt okunur FastAPI](#salt-okunur-fastapi)
- [Kuyruk işleri: worker süreci](#kuyruk-işleri-worker-süreci)
- [Yerel API istemcisi](#yerel-api-istemcisi)
- [Web ağ geçidi](#web-ağ-geçidi)
- [Streamlit ekranı](#streamlit-ekranı)
- [SQL–API–Streamlit bağımsız denetimi](#sqlapistreamlit-bağımsız-denetimi)
- [ML veri denetimi](ml_teknik.md#ml-veri-denetimi)
- [ML hazırlığı](ml_teknik.md#ml-hazırlığı)
- [Gölge mod tahmin kaydı](ml_teknik.md#gölge-mod-tahmin-kaydı-python--m-appml-shadow-predict)
- [Günlük gölge görevi](ml_teknik.md#günlük-gölge-çalışması-python--m-appml-shadow-daily)
- [Gölge değerlendirmesi](ml_teknik.md#gölge-değerlendirmesi-python--m-appml-shadow-evaluate)
- [Güvenilirlik grafiği](ml_teknik.md#güvenilirlik-grafiği-python--m-appml-reliability-chart)
- [Tahmin gösterim onayı](ml_teknik.md#tahmin-gösterim-onayı-python--m-appml-shadow-display)
- [Gölge işletiminde kontrol komutları](ml_teknik.md#gölge-işletiminde-kontrol-komutları)
- [Gölge kayıtlarının kontrol sırası](ml_teknik.md#gölge-kayıtlarının-kontrol-sırası)
- [Tatil dönemi tur kontrolü](ml_teknik.md#tatil-dönemi-tur-kontrolü)
- [Docker: imaj ve Compose temeli](docker_teknik.md#docker-imaj-ve-compose-temeli)
- [Docker: paket ve veritabanı aktarımı](docker_teknik.md#docker-paket-ve-veritabanı-aktarımı)
- [Docker: tek komutla kullanım ve kabul](docker_teknik.md#docker-tek-komutla-kullanım)
- [Docker kabul senaryoları](docker_teknik.md#docker-kabul-senaryoları)
- [Docker servis bağlantısı ve gösterim bakımı](docker_teknik.md#docker-servis-bağlantısı-ve-gösterim-bakımı)
- [Haftalık yedek](#haftalık-yedek)
- [Testler ne kanıtlar, ne kanıtlamaz](#testler-ne-kanıtlar-ne-kanıtlamaz)
- [Bilinen sınırlar](#bilinen-sınırlar)

## Dosyalar ve sorumlulukları

### Proje kökü ve belgeler

[README](../README.md) kapsamı, [plan](../proje_plani.md) kararları,
[geçmiş](gecmis.md) commit/CI'ı, [AGENTS.md](../AGENTS.md) kuralları tutar.
`pyproject.toml` paket ve denetim ayarlarını tanımlar.
[ML teknik rehberi](ml_teknik.md) · [Docker teknik rehberi](docker_teknik.md) ·
[Teslim rehberi](teslim.md) · [Arşiv envanteri](arsiv/teknik_2026-11-23.md#dosyalar-ve-sorumlulukları)

### Ayarlar: `config/` (kod değil, veri)

| Dosya | Sorumluluk |
|---|---|
| `discovery.json` | Hedefler, sınırlar, kaldırılmış bağlantı bağları |
| `catalog.json` | Keşfin ürettiği katalog |
| `runtime.json` | Zaman aşımı, tekrar ve 3 sn istek aralığı |
| `market_history.json` | [Cimri eşleştirmeleri](#eşleştirme-dosyası) |
| `shadow.json` | [Gölge başlangıcı, model SHA'sı ve yollar](ml_teknik.md#gölge-mod-tahmin-kaydı-python--m-appml-shadow-predict) |

### Ortak parçalar: `app/`

`contracts.py` veri, `settings.py` ayar, `scrape_lock.py` kilit,
`console.py` log, `price_statistics.py` istatistik katmanıdır.
`web_gateway.py` web arayüzünü ve yerel API'yi tek adresten sunar
([Web ağ geçidi](#web-ağ-geçidi)).
Yol ayarları `CATALOG_PATH`, `DISCOVERY_PATH`, `RUNTIME_PATH`,
`SCRAPE_LOCK_PATH`, `LOG_DIR`, `DISCOVERY_REPORT_DIR` ile seçilebilir.

### Cimri geçmişi: `app/market_history/`

Alım, kimlik ve ağsız doğrulama. [Cimri komutları](#cimri-geçmişi-bir-defalık-alım-ve-aktarım)

### Fiyat okuma: `app/scraper/`

`http.py` pazaryeri HTTP'sini `curl_cffi` ve `impersonate="chrome120"`
ile sınırlar. 8 MB üstü reddedilir. 401/403/418/429 `blocked` olur.
`parsing.py` kimlik ve kuruş hesabını, `base.py`
`fetch(listing) -> PriceObservation` sözleşmesini sağlar.
[Fiyat okuma](#fiyat-okuma-nasıl-çalışır)

### Keşif: `app/discovery/`

Adaptörler kanıt toplar. `acceptance.py` kabulü, `service.py` yazımı
yönetir (`DiscoveryWriteError`). `targets.py` istenen telefonu hedefe
çevirir ve `config/discovery.json` dosyasına ekler. [Keşif](#keşif-nasıl-çalışır)

### Veritabanı: `app/database/`

`connection.py` UTC oturumu, 10 sn bağlantı ve 30 sn kilit sınırı
sağlar. Migration, katalog, tur ve Cimri yazımı burada yürür.
`read.py` ve `ml_data.py` salt okunurdur. [DB sözleşmesi](#veritabanı-postgresql)

### Fiyat toplama turu: `app/collection/`

Scraper ve DB'yi [toplama komutuyla](#toplama-turu-python--m-appcollection)
bağlar (`--prefix ÖN_EK`, `--scheduled`).

### Yerel API: `app/api/`

FastAPI, 1–4 salt okunur bağlantı ve [cevap sözleşmesi](#salt-okunur-fastapi).

### İş kuyruğu worker'ı: `app/worker/`

`service.py` döngüsü `queue.py` ile işi alır, `jobs.py` adımlarını
`process.py` süreçlerinde çalıştırır; `schedule.py` tur saatlerini korur.
`alerts.py` portföyü denetler; uyarı kuralları `app/seller/alerts.py` içindedir.
[Worker](#kuyruk-işleri-worker-süreci)

### Yerel istemci ve ekran: `app/ui/`

Sabit yerel HTTPX istemcisi, Streamlit ekranı ve biçimleme.
[İstemci](#yerel-api-istemcisi) · [Ekran](#streamlit-ekranı)

### ML hazırlığı: `app/ml/`

Görüntü, etiket, girdi, eğitim ve gölge komutları.
[ML kanıt zinciri ve komutlar](ml_teknik.md#ml-hazırlığı)

### Web sözleşmesi: `web/`

React 19 + TypeScript 5.9 + Vite 8 + Tailwind CSS 4 web arayüzü; bu
bilgisayarda [ağ geçidiyle](#web-ağ-geçidi) 8504'te, Docker teslim kopyasında
8503'te açılır. Streamlit bu bilgisayarda yedek ekrandır. Node.js 26 gerekir; `package.json`
`engines` ve `.npmrc` `engine-strict` başka ana sürümde kurulumu reddeder.
Paketler tam sürümle `package-lock.json`'da sabittir; kurulum `npm ci`,
`node_modules/` ve `dist/` Git dışıdır. `openapi.json` API şemasının sözleşme
kopyasıdır; elle düzenlenmez, [`tools/export_openapi.py`](#openapi-sözleşmesi-webopenapijson)
üretir. Docker derlemesi yalnız derleme girdilerini (`package.json`,
`package-lock.json`, `.npmrc`, `index.html`, `tsconfig.json`,
`vite.config.ts`, `src/`, `public/`) kullanır; teslim imajına yalnız
derlenmiş `dist/` girer ([Docker web derlemesi](docker_teknik.md#web-arayüzü-derlemesi)).

`web` klasöründe: `npm run dev` (`127.0.0.1:5173`; `/api`, `/health`,
`/livez`, `/docs`, `/openapi.json` istekleri `127.0.0.1:8000`'deki API'ye
iletilir, API'de CORS yoktur), `npm run typecheck`, `npm run lint`
(ESLint, tip bilgili, uyarı da hata sayılır), `npm run format:check`
(Prettier, LF), `npm test` (Vitest + jsdom) ve `npm run build`
(tip denetimi + `dist/`). Web kaynakları `.gitattributes` ile LF saklanır.

### Kurulum ve zamanlayıcı: `scripts/`

`*_kur.ps1` görevleri kurar (`-Kaldir` siler), `api_okuma_rolu.sql`
SELECT rolünü, `satici_rolu.sql` satıcı/iş kuyruğu rolünü hazırlar. `yerel_web.ps1` canlı veritabanıyla yerel API'yi (`8000`),
web ağ geçidini (`8504`) ve worker'ı tek komutla açar (`-KisayolOlustur` masaüstü kısayolu ekler).
`teslim.ps1` [Docker paket ve servis girişidir](docker_teknik.md#docker-tek-komutla-kullanım).

### Testler ve CI

`conftest.py` gerçek HTTP'yi ve canlı DB adreslerini engeller. Ortak
fixture ve örnekler `tests/support/` ve `tests/fixtures/` altındadır.
Testler birbirini içe aktarmaz. [Test DB kuralları](#test-ortamı-ve-sınırı)

`ci.yml` PostgreSQL 17.11 `C.UTF-8` testleri, `doc_check.py` belge/BOM
denetimi, `export_openapi.py --check` OpenAPI sözleşme denetimi, ayrı
`frontend` işinde Node 26.14.0 ile `npm ci`, `api:types:check`
(`schema.ts` ↔ `web/openapi.json`), tip denetimi, lint, biçim, Vitest ve
derleme, bilgi amaçlı `pip-audit`/`ruff`/`mypy` statik taraması ve yapay
Docker kabulünü (`report.json` + hata anında maskeli `failure.log` ve
`compose_logs.txt`) yürütür.
Tur dışı elle `bulut-deneme.yml` girişi `tools/live_scraper_check.py
samsung_galaxy_a55_128gb` kullanır. Yerel commit öncesi denetimler için
isteğe bağlı `.pre-commit-config.yaml` bulunur.

### Canlı kontrol ve denetim araçları: `tools/`

Kullanıcı proje kökünde `.venv\Scripts\python.exe tools\<araç>.py`
çalıştırır. Canlı iş tur/keşif dışında, DB denetimi salt okunurdur.

| Araç | Sorumluluk |
|---|---|
| `live_scraper_check.py` | Ürün ön eki ve `--listing-id` kesişimindeki etkin sayfaları kontrol eder. `--list` kimlik, ürün numarası ve adresi ağsız listeler. Eşleşme yoksa 2, canlı kontrolde kilit meşgulse 3. Sayfa ve adaptör hataları sonuç JSON'unda `errors` alanına yazılır. |
| `ops_health.py` | API okuma rolüyle zamanlanmış turları, sürekli hata veren etkin sayfaları, katalog kapsamını, son keşfi ve yerel görev loglarını Markdown ve JSON olarak özetler. |
| `ml_model_card.py`, `ml_shadow_health.py` | Dondurulmuş R2 modelinin kartı ve birikimli gölge raporlarının tarih sıralı karşılaştırması. Her araç Markdown ve SVG üretir. |
| `live_discovery_check.py` | Kataloğa yazmadan `data/discovery_report.json` üretir. `--trace` kararları, `--save-responses KLASOR` tek hedefin ham kanıtını yazar. |
| `ui_preview.py`, `api_ui_check.py` | Ağsız ekran ve bağımsız SQL–API denetimi |
| `ml_data_check.py`, `ml_label_check.py` | Sıkı sayım (`--snapshot` ağsız tekrar) ve etiket doğrulama |
| `docker_check.py`, `docker_entrypoint.py`, `docker_lock.py` | Yapay kabul, imaj girişi ve wheel kilidi (`input`, `lock`) |
| `doc_check.py` | Belge boyut bütçesi, aktif yerel Markdown bağlantıları ve `.ps1` UTF-8 BOM denetimi |
| `export_openapi.py` | API şemasını `web/openapi.json` sözleşmesine yazar; `--check` dosyaya dokunmadan karşılaştırır (eksik/farklıysa çıkış 1). [Kurallar](#openapi-sözleşmesi-webopenapijson) |

### Haftalık sağlık raporlarını okuma

Proje kökünden her çalışma için yeni bir çıktı klasörü seçin.

```powershell
.venv\Scripts\python.exe -m tools.ops_health --runs 3 --output-dir artifacts\haftalik_01
.venv\Scripts\python.exe -m tools.ml_model_card --output-dir artifacts\model_karti_01
.venv\Scripts\python.exe -m tools.ml_shadow_health --output-dir artifacts\golge_egilimi_01
.venv\Scripts\python.exe -m tools.live_scraper_check --list
```

İşletim raporunda 0 temiz sonuç, 2 inceleme uyarısı, 1 okuma/yazma hatasıdır.
Son N tamamlanmış çevrimiçi zamanlanmış turun her birinde HTTP 404, kimlik,
ayrıştırma, geçersiz alan adı veya engelleme hatası alan etkin sayfalar listelenir.
Çevrimiçi sayılmak için turda en az bir teklif, stoksuz sonuç veya
HTTP/kimlik/ayrıştırma/engelleme hatası bulunmalıdır; yalnız `network` alan tur
seriyi bozmaz, sayfanın teklif/stoksuz ya da başka hata aldığı tur bozar. Her
uyarıda ürün (`product_key`, ad), kesintisiz serinin ilk turu
(`first_failed_run_id`, `first_failed_at`), ardışık tur sayısı
(`consecutive_runs`, N ile kesilmez), son N turun hata kodları ve ürünün son
çevrimiçi turda teklif/stoksuz veren etkin sayfa sayısı
(`remaining_healthy_listings`) yazılır; 0 ise rapor "ürün okunamıyor" der
(`product_unreadable`). Sorgu `app/database/runs.py`
`find_persistent_listing_alerts` ile tur sonu uyarısıyla ortaktır; otomatik
pasife alma yoktur. Son keşifte görülmeme bilgisi ek bağlamdır. Son keşifte
tekrar görünen pasif sayfalar (`files.reappeared_passive_listings`) yalnız bilgi
satırıdır; tek başına incelemeye (çıkış 2) çevirmez. Yeterli sayıda çevrimiçi tur yoksa rapor inceleme ister.
Alarmdaki kimliği önce `--list --listing-id KİMLİK` ile doğrulayın. Canlı
kontrol için görev saatleri dışında aynı komutu `--list` seçeneğini kaldırarak
çalıştırın ve sonuçtaki `errors` ile `production_result` alanlarına bakın.

Tur sayımı İstanbul'da bugün hariç son 7 ve 14 günü, 10:00 ve 22:00
dilimleri üzerinden inceler. Aynı dilimde iki tamamlanmış tur eksik dilimi
kapatmaz. Gecikme, ilgili dilimin başlangıcından itibaren geçen tam dakikadır.
Telafi olasılığı için zamanlayıcı loguyla karşılaştırılır. Log kapanışları
son 14 kapanmış günde, yarım keşif dosyaları ve disk kullanımı dizinin tamamında incelenir.

ML araçları varsayılan olarak `config/shadow.json` okur. Model kartı, ön
kayıtlı manifest ve `model.json` parmak izlerini doğrular. Gölge raporu
her değerlendirme klasörünün mevcut bütünlük denetimini kullanır. Eksik veya
uyuşmayan kanıt çıkış 1 verir. Başarıda çıkış 0'dır. `report.md` içindeki
eksik değerler çizgiyle gösterilir. AP ve Brier her değerlendirme tarihine
kadar birikmiş asıl gruba aittir. Kesin değerlendirme ve gösterim kararı
[ML teknik rehberindeki kurallara](ml_teknik.md) bağlıdır.

## Komutlar

Windows ve PowerShell, Python sanal ortamı `.venv`:

```powershell
# Kurulum: mevcut kod + test araçları + API/arayüz + ML kütüphaneleri
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev,web,ml]"

# Otomatik testler (internete çıkmaz; veritabanı testleri TEST_DATABASE_URL ister)
.venv\Scripts\python.exe -m pytest -q

# Veritabanı şeması: bekleyen migration'ları uygula / durumu göster
.venv\Scripts\python.exe -m app.database migrate
.venv\Scripts\python.exe -m app.database status

# Katalogu veritabanına eşitle (önce deneme; keşif kataloğu değiştirdikten sonra)
.venv\Scripts\python.exe -m app.database sync-catalog --dry-run
.venv\Scripts\python.exe -m app.database sync-catalog

# Fiyat toplama turu: sitelere istek atar ve sonuçları veritabanına yazar
.venv\Scripts\python.exe -m app.collection --prefix poco_   # yalnız POCO bağlantıları
.venv\Scripts\python.exe -m app.collection                  # bütün etkin sayfalar (~31 dk)

# Zamanlanmış tur: görevi kur (tekrar çalıştırmak yeniden kurar), hemen bir kez
# başlat, son/sonraki çalışmayı göster, kaldır. Loglar: data\logs\tur_*.log
powershell -ExecutionPolicy Bypass -File scripts\zamanlayici_kur.ps1
Start-ScheduledTask -TaskPath '\FiyatTakip\' -TaskName 'FiyatToplamaTuru'
Get-ScheduledTaskInfo -TaskPath '\FiyatTakip\' -TaskName 'FiyatToplamaTuru'
powershell -ExecutionPolicy Bypass -File scripts\zamanlayici_kur.ps1 -Kaldir

# Biçim ve kalite kontrolü (CI'daki gibi)
.venv\Scripts\python.exe -m black --check app tests tools
.venv\Scripts\python.exe -m flake8 app tests tools

# Keşif: önce kataloğu değiştirmeden rapor
.venv\Scripts\python.exe -m app.discovery --dry-run --target apple_iphone_15

# Keşif: doğrulanan yeni sayfaları kataloğa ekle
.venv\Scripts\python.exe -m app.discovery --target apple_iphone_15
# --report DOSYA: raporu ortak dosya yerine buraya yazar, ekrana yalnız özet basar

# Zamanlanmış keşfin komutu (elle de çalışır): katalog yazılmaz; log data\logs\kesif_*.log,
# rapor data\discovery\kesif_*.json (aynı tarih-saat damgası)
.venv\Scripts\python.exe -m app.discovery --scheduled --dry-run --target apple_iphone_15

# İncelenen önizleme raporunu siteye gitmeden kataloğa ekle
.venv\Scripts\python.exe -m app.discovery --apply-report data\discovery\kesif_<tarih-saat>.json

# Zamanlanmış keşfin otomatik kabul modu (kurulu haftalık görev bunu çalıştırır)
.venv\Scripts\python.exe -m app.discovery --scheduled --auto-accept

# Haftalık keşfi Görev Zamanlayıcı'ya kur (her Pazar 14:00): seçeneksiz önizleme
# modu, -OtomatikKabul ile otomatik kabul modu (bugün kurulu olan); -Kaldir siler
powershell -ExecutionPolicy Bypass -File scripts\kesif_zamanlayici_kur.ps1
powershell -ExecutionPolicy Bypass -File scripts\kesif_zamanlayici_kur.ps1 -OtomatikKabul

# Keşif tanılaması: rapor + her kararın izi (katalog değişmez)
.venv\Scripts\python.exe tools\live_discovery_check.py apple_iphone_15 --trace

# Adres kimliği incelemesi için tek hedefin ham yanıtları (yeni klasör gerekir)
.venv\Scripts\python.exe tools\live_discovery_check.py apple_iphone_15 --save-responses data\kimlik_iphone15_20261006

# Canlı fiyat kontrolü: katalogdaki bütün sayfalar (veya yalnız bir ön ek)
.venv\Scripts\python.exe tools\live_scraper_check.py
.venv\Scripts\python.exe tools\live_scraper_check.py apple_iphone_15_128
.venv\Scripts\python.exe tools\live_scraper_check.py samsung_ | Out-File -Encoding utf8 data\scraper_samsung.json
```

Ham keşif kaydında her platform/hedef alt klasörüne HTML/JSON dosyaları ve
`index.json` yazılır. Index, ilk istenen adresi, zamanı, dosya adını veya okuma
hatasını ve o ana kadarki gerçek istek sayısını tutar; yönlendirme son adresini
tutmaz. Başarılı yanıt ayrıştırmadan önce kaydedilir, böylece bozuk JSON da
incelenebilir. HTTP hata gövdeleri kaydedilmez. `report.json` seçilen klasörde
olur; mevcut standart rapor korunur. `--save-responses` karar izini de basar,
ek HTTP isteği göndermez, bütçeyi veya kilidi değiştirmez. Hedef verilmezse ya
da klasör zaten varsa tarama başlamaz (kod 2); kilit meşgulse kod 3. Disk hatası
çalışmayı keser. Canlı kontrolü kullanıcı tur saatleri dışında çalıştırır;
kanıt dosyaları `data/` altında tutulur ve Git'e gönderilmez.

Türkçe karakterlerin terminalde doğru görünmesi için oturum başında bir kez
`[Console]::OutputEncoding = [Text.Encoding]::UTF8` çalıştırın. Keşif hedef
başına yaklaşık 1,5 dakika sürer (istekler arası 3 sn bekleme); 24 etkin hedefin
tamamı yaklaşık 35 dakikadır (5 Ekim 2026 ölçümü: 34 dk). Elle çalıştırılan keşif raporu her çalışmada
(dry-run dahil) `data/discovery_report.json` dosyasının üzerine yazılır; saklamak
istediğiniz raporu kopyalayın. `--scheduled` ise her çalışmada tarihli yeni bir
dosya yazar (`data/discovery/kesif_<tarih-saat>.json`) ve hiçbirinin üzerine
yazmaz. Her iki modda da komutun sonunda stderr'e tek satırlık özet ile rapor
yolu yazılır; stdout elle çalıştırmada yalnız rapor JSON'u kalır.

`--target` verilmezse bütün etkin hedefler taranır. Eski taslaklar
`_eski_taslaklar/` klasörüne taşındığı için Black/Flake8 CI'daki gibi bütün
klasörde çalıştırılabilir (yukarıdaki biçim komutları).

Gerçek dosyalara dokunmadan denemek için ortam değişkeni kullanılabilir:

```powershell
$env:CATALOG_PATH = "data/deneme_katalog.json"   # kataloğun kopyası
$env:DISCOVERY_PATH = "data/deneme_hedef.json"   # geçici hedefler
# deneme bitince (ya da yeni bir terminal açın):
Remove-Item Env:CATALOG_PATH, Env:DISCOVERY_PATH
```

**Dikkat:** Bu değişkenler o terminal kapanana kadar geçerlidir. Toplama turu
(`python -m app.collection`) ile `sync-catalog` `CATALOG_PATH`'i de okur
(`DISCOVERY_PATH` yalnız keşfi etkiler). Deneme
kataloğu tanımlıyken tur veya eşitleme çalıştırılırsa deneme kayıtları gerçek
veritabanına yazılır ve silinmez (kayıt silinmez kuralı); sonra gerçek katalog
aynı kimliği başka bir telefona verirse eşitleme çakışmayla durur. Zamanlanmış
tur kendi ortamında çalıştığı için etkilenmez.

## Yeni telefon ekleme: bütün kurallar

`config/discovery.json` içine marka ve **tam** model yazılır; adres girilmez:

```json
{
  "targets": [
    {"key": "apple_iphone_17_pro", "brand": "Apple", "model": "iPhone 17 Pro"},
    {"key": "samsung_galaxy_s25", "brand": "Samsung", "model": "Galaxy S25"},
    {"key": "poco_x6_pro", "brand": "POCO", "model": "X6 Pro"},
    {
      "key": "xiaomi_redmi_note_14_pro_4g",
      "brand": "Xiaomi",
      "model": "Redmi Note 14 Pro",
      "network": "4G",
      "exclude_terms": ["5G"]
    },
    {"key": "xiaomi_redmi_note_14_pro_5g", "brand": "Xiaomi", "model": "Redmi Note 14 Pro 5G"}
  ],
  "max_search_pages": 20,
  "max_product_pages": 100,
  "max_requests": 200
}
```

- `model` alanına marka yazılmaz; ürün adı `marka + model + kapasite` olarak
  oluşur ("Xiaomi 14T Pro 512 GB"). `key` biçimi `marka_model`dir.
- `model: "iPhone 16"` → iPhone 16 Pro, Plus, 16e **kapsanmaz**; bunlar ayrı
  hedeftir. Aynı şekilde Galaxy S25 hedefi S25 Edge, S25+, S25 FE ve S25
  Ultra'yı kapsamaz.
- **Marka, sitedeki marka etiketidir.** POCO iki sitede de "POCO" markasıyla
  listelenir; `brand: "Xiaomi"` ile hiçbir POCO sayfası bulunmaz. Galaxy A55 /
  A54 gibi yalnız 5G'si olan modellerde adına "5G" yazılmaz; yazılırsa
  başlığında 5G geçmeyen doğru sayfalar kaçar.
- **`exclude_terms`** (isteğe bağlı): Aynı adı taşıyan farklı telefonları
  başlıktan ayırır. Terim bütün sözcük olarak aranır: "5G" ifadesi "Note 14
  Pro 5G" içinde bulunur; "5 GB RAM" ve 4G telefonların "4.5G" yazımı içinde
  bulunmaz. Genel bir "5G ayrı model" kuralı bilinçli olarak yoktur.
- **`network`** (isteğe bağlı, `"4G"` veya `"5G"`): Başlığı ağ türünü
  söylemeyen modeller için. Sayfanın yapısal "Mobil Bağlantı Hızı" değeri
  hedefle çelişirse (ör. 4G hedefine 5G sayfa) sayfa reddedilir; değer "4.5G"
  ise 4G sayılır; alan boşsa sayfa **geçer**, çünkü satıcılar bu alanı çoğu
  zaman doldurmaz. 4G hedefi bu yüzden `exclude_terms: ["5G"]` ile birlikte
  kullanılır: başlıkta veya özellikte 5G yazan sayfa dışlanır, gerisi 4G
  sayılır. Karar 27 Eylül 2026'da kullanıcıyla verildi; bilinen sınırı
  aşağıdadır.
- **`storages_gb`** (isteğe bağlı, ör. `[256, 512]`): Hedefin yeni ürün
  açabileceği depolamalar; pozitif ve tekrarsız tam sayı. Alan yoksa ya da boşsa
  sınır yoktur, bulunan her depolama eklenir. Sınır yalnız yeni ürünü engeller:
  katalogdaki ürüne listede olmasa da yeni sayfa eklenir. "Telefon Ekle" ile
  açılan hedef yalnız istenen depolamayla sınırlıdır.
- Hedeflerin güncel listesi `config/discovery.json` içindedir; tarihli kapsam
  sayıları [README Güncel kapsam](../README.md#-güncel-kapsam) tablosundadır.
  POCO X5 Pro iki sitede de satılmadığı için `active: false` bırakılmıştır.

## Eklenti yükleyicilerinin sözleşmesi

Eklenti, bir pazaryerini okuyan platform sınıfıdır. İki yükleyici aynı anahtar
biçimini (`[a-z][a-z0-9_]*`) ve soyut olmayan taban sınıfı şartını denetler;
geçersiz anahtar için modül içe aktarılmaz. Görevleri farklıdır:

| Yükleyici | Sonuç ve hata davranışı |
|---|---|
| `create_scraper` | `BaseScraper` nesnesini verilen hosts/runtime ile kurar. Yükleme veya kurulum hatası `FetchError("plugin", ...)` olur; asıl hata `__cause__` içinde korunur. Toplama ilgili sayfaya `error/plugin` yazar, diğer sayfalarla devam eder. |
| `_adapter` | `BaseDiscovery` sınıfını döndürür; nesneyi keşfin `run` akışı target/config/runtime ile kurar. Modül yoksa `ImportError`, sınıf eksik/yanlış/soyutsa `ValueError` yükselir; hatalı adaptör keşfi durdurur. |

Keşifte `OSError`, `ValueError` ve `ImportError` komutta açıklamalı hata ve
çıkış 1 üretir. Yükleme/kurma sırasındaki beklenmeyen `RuntimeError` veya
`TypeError` elle çalıştırmada yukarı iletilir (komut satırında ayrıntılı hata
çıktısı); zamanlanmış giriş ayrıntıyı loga yazar ve çıkış 1 döndürür. İlk
adaptör daha önce tamamlandıysa kapanmıştır; sonuçlandırma yapılmadığı için
katalog ve önceki rapor korunur, yeni sonuç raporu yazılmaz. Ortak kilit
bırakılır; sonraki keşif başlayabilir.

Ctrl+C (`KeyboardInterrupt`) olağan eklenti hatasına çevrilmez. Keşfin elle
ve zamanlanmış girişlerinde yukarı iletilir; kilit yine bırakılır.
Zamanlanmış keşif logunda başlangıç kalır, normal `Çıkış kodu:` satırı
yazılmaz. Scraper factory de Ctrl+C'yi `plugin` olarak sarmaz.

## Keşif nasıl çalışır

### Örnek: iPhone 15 128 GB baştan sona

Hedef → arama/varyant → doğrulanmış katalog → toplanan en ucuz teklif.
[Tarihsel örnek](arsiv/teknik_2026-11-23.md#örnek-iphone-15-128-gb-baştan-sona)

### Trendyol

Ana sayfa oturum açar. `/sr` yalnız `Referer`'dır. API marka + model
arar. Marka önce `canonicalFilters`, yoksa `aggregation/WebBrand` içinden okunur.
İlk geçerli telefon kategorisi taranır, birden fazlaysa
`category_partial`. Kart retleri `excluded_word`, `other_model`,
`excluded_term`, `brand`, `category`. Toplam en çok 20 sayfa gezilir.

`slicing-attributes` kardeş renk/kapasite sayfalarını verir. Adayın
`-p-<id>` yol kodu arama/varyant kimliğiyle eşleşmelidir. Yalnız sorgudaki
kod geçersizdir. Eksik/yanlış kod HTTP yapılmadan `identity` ve
`candidate_rejected` üretir. Ürün denemesi hakkını tüketir, HTTP bütçesini
tüketmez. Açılan sayfada ürün kimliği, marka, kategori, model, kapasite
ve gerekiyorsa mobil ağ yeniden doğrulanır.

### Hepsiburada

`ara?q=…` ve varsa `…-xc-…` model sayfası taranır. `-p-HBCV…` ürün,
`-pm-HBC…` grup yoludur. Grup yalnız gerçek SKU'lara çözülür.
API'de marka ve ana kategori/tanım yeni telefona uymalıdır. İki
alandan birindeki aksesuar veya yenilenmiş kanıtı eler. Varyantlar
modelle süzülür. İkinci sayfadan itibaren yeni uygun varyant kalmazsa
durulur. Tamamen tekrarlı kod sayfası `repeated_page`, engel
`search_api` üretir. API engelinde HTML adayları korunur.

Doğrulanan ürün adaydır. `allVariantCombinations` kuyruğa girer.
Retli sayfada yalnız marka/kategori/SKU/model/kapasite/ağ geçerse
seçenekler gezilir. Hatalı sayfada gezinilmez.
Aday URL'si kanıt adresidir. Canonical başka SKU ise `source_id_mismatch`.
Küçük harf eşdeğerdir. Sorgu SKU'su ve SKU'suz canonical adresi değiştirmez.

### Otomatik güvenli kabul

`acceptance.py`, aynı ürün koduna bağlı marka, model, kapasite, renk,
yeni telefon kategorisi ve kendi Product/ProductGroup teklifindeki
NewCondition kanıtıyla `verified`, `mismatch` veya `insufficient` verir.
Aksesuar/yenilenmiş/ikinci el/teşhir kanıtı NewCondition'dan önce gelir.
Garanti, fiyat, satıcı ve stok kabul kanıtı değildir. Stoksuz aday kimliği
tam ise kabul edilir. İki adaptör yalnız `verified` döndürür.
Rapor kararı kanıttan yeniden hesaplar.

- Hedefte ağ varsa kendi başlığından veya özelliğinden olumlu kanıt gerekir.
  5G yazmaması 4G kanıtı değildir. 4.5G, 4G sayılır. Ağ, kapasite, renk veya
  RAM çelişkisi reddedilir. RAM eksikliği tek başına ret değildir.
- Trendyol renk seçicisinde `DsmColor` ve `product.slicingAttributes`
  önceliklidir. Çelişirlerse ret verilir. Seçici yoksa satıcı "Renk"
  ve JSON-LD değeri karşılaştırılır. Salt kapasite renk sayılmaz.
- Hepsiburada özelliği ana `productState.product`/ürün kökünden, renk
  kendi varyantından veya ürün alanından gelir. Kayıtlı satışa kapalı
  biçimde açık başlık son eki kullanılabilir. Öneri ürününden ya da
  görselden kanıt alınmaz. “Çok Renkli” özgül renk değildir.
  Bilinen normalleştirme `blue` → `mavi`dir.

Yeni ürün yalnız etkin hedefin doğrulanmış kapasitesinden gelir; hedefte
`storages_gb` varsa kapasite o listede olmalıdır.
Aynı platform kodunun çelişkili grubu elenir. Kısmi aramada kanıtlı
aday yazılabilir. `retired_listing_bindings` kaldırılan kod,
listing_id/product_id/product_key bağını saklar. Kalıcı kaldırmada
güncellenir. Tam kanıtla yalnız eski kimliğe ve ürüne döner.
Pasif katalog kaydı otomatik açılmaz.

```powershell
# Tek seferlik toplu önizleme; katalog yazmaz.
.venv\Scripts\python.exe -m app.discovery --scheduled --dry-run
# Kurulu haftalık görevin otomatik kabul modu.
.venv\Scripts\python.exe -m app.discovery --scheduled --auto-accept
```

`--scheduled` açıkça `--auto-accept` veya `--dry-run` ister. İkisi
birlikte geçersizdir. Seçeneksiz yazma da aynı kanıt kurallarına tabidir.

`decisions` URL, kod, gözlem zamanı, HTML parmak izi, alan/değer/kaynak/
owner_id ve gerekçeyi tutar. Alınamayan HTML'de iz boş kalır. Önce
hazırlık raporu ve önceki/sonraki SHA'lar, sonra
`data/discovery/pending_<katalog>.json` yazılır. Atomik katalog yazımı
ardından rapor tamamlanır. `preview` yazmasız, `prepared` hazırlık,
`applied` yazıldı, `unchanged` aynı, `not_applied` kesintiden sonra
önceki katalog kaldı demektir. Sonraki başlangıç önceki/sonraki SHA ile
uzlaştırır. İkisi de tutmazsa durur. Rapor hazırlanamıyorsa katalog yazılmaz.
Son rapor hatasında çıkış 1 olsa bile katalog değişmiş olabilir.

### Katalogla birleştirme (`service.py`)

Ürün marka/model/kapasite, bağlantı platform/SKU ile tekildir. Yeni
bağlantı `platform_urunkimligi` biçimindedir. Kimlikler, görülmeyen ve
pasif kayıtlar korunur. Aynı tarama ikinci kayıt üretmez. Başka ürüne
bağlı aday `catalog_conflict` olur, diğer adaylara devam edilir.
Hedefin `storages_gb` sınırı bütün çakışma denetimlerinden sonra, yalnız yeni
ürün açılacakken uygulanır. Sınır dışı aday çakışma veya hata sayılmaz,
`complete` değerini değiştirmez; `results` ve `observed_colors` içinde görünür.
Katalog kilit altında yeniden okunur. `_atomic_json` geçici dosya,
diske yazma ve yer değiştirmeyle aynı JSON baytlarını kullanır.
`--dry-run` katalog yazmaz.

### İncelenen raporu uygulama (`--apply-report`)

`python -m app.discovery --apply-report RAPOR` yalnız BOM'lu veya BOM'suz
geçerli `dry_run: true` önizlemesini okur. `--trace` sarmalı ve daha önce
yazmış rapor geçersizdir. Eski kanıtsız rapor okunabilir, yeni aday ekleyemez.
Rapor, katalog ve ayar parmak izleri, kanıttan karar ve beklenen sonuç
doğrulanır. Kural değişince yeni önizleme gerekir.

Katalog kilidinde canlıyla aynı birleştirme yürür. Sonuç
`added_products`/`added_listings` alt kümesi olmalıdır. Yeni ekleme
çıkarsa yazmadan yeni önizleme istenir. Mevcut kayıt çoğaltılmaz.
Siteye gidilmez, `data/scrape.lock` alınmaz. Süren tur başlangıç
kataloğunu kullanır. Eklemeler `+` ile, çakışmalar ayrıca yazılır.
Tek aday seçilemez. İstenmeyen sayfa sonraki turdan önce `active: false`
yapılabilir. Sonraki tur DB'yi eşitler. Katalog onayla Git'e girer.
Geri alma kimlik tekrarına ve `CatalogConflict`e yol açabilir.

### Rapor: `data/discovery_report.json` (zamanlanmışta `data/discovery/kesif_<tarih-saat>.json`)

`generated_at` UTC, `dry_run` mod, `complete` kaynak tamamlanma durumu.
`results` hedef/platform kararları, `application` yazım ve SHA'lar,
`added_products`/`added_listings` planlanan veya uygulanan farktır.
`existing_listings` yeniden görülen, `retained_unobserved_listings`
görülmeyen etkin sayfadır. `reappeared_passive_listings`, katalogda
`active: false` olduğu hâlde bu taramada `verified` aday olarak görülen
sayfalardır (`existing_listings` içinde de yer alır). Otomatik açılmaz;
özet satırı, `--apply-report` çıktısı ve `ops_health.py` bunu ayrıca söyler.
Alanı olmayan eski rapor boş liste olarak okunur. `pending` uyarı, `rejected` ret,
`observed_colors` kapasite/platform renkleri, `coverage_changes` ekleme sayısıdır.

| Uyarı | Anlamı |
|---|---|
| `search_fetch`, `search_api` | Arama tamamlanmadı / Hepsiburada API engellendi. |
| `model_filter_missing`, `html_partial` | Model filtresi yok / HTML kart sayısı eksik. |
| `filter_unavailable`, `category_partial`, `count_mismatch` | Trendyol kategori filtresi yok / yalnız ilk kategori / toplam uyuşmuyor. |
| `search_limit`, `product_limit`, `repeated_page` | Tarama sınırı doldu / sayfa tekrarlandı. Yalnız yeni hedef kalmaması tekrar sayılmaz. |
| `variant_fetch`, `missing_variants`, `group_url_pending` | Varyant listesi erişilemedi / boş / API ürün veya grup URL'si çözülemedi. |
| `evidence_missing`, `candidate_rejected`, `identity_mismatch`, `catalog_conflict` | Kanıt eksik / aday reddi / kimlik çelişkisi / katalog bağı çelişkisi. |

| Çıkış | Tarama | `--apply-report` |
|---|---|---|
| 0 | Tam | Güncellendi veya fark yok |
| 1 | Başlama (ör. tanımsız hedef), log veya yazma hatası | Rapor, ayar veya yazma hatası |
| 2 | Kısmi, çakışma veya etkin hedef yok. Yeterli adaylar yazılabilir | Çakışan aday atlandı |
| 3 | Ortak kilit meşgul | Ortak tarama kilidi kullanılmaz |

`--target KEY` tek hedef seçer. Geçersiz argüman 2 ile yazmadan,
log hatası 1 ile taramadan çıkar. UTF-8 stderr özeti ekleme, görülen,
görülmeyen, çakışma, ret ve uyarıları sayar. Ayar BOM kabul eder, katalog BOM'suz LF'dir.
`max_search_pages` sınırı `search_limit` üretir.

## Fiyat okuma nasıl çalışır

Ortak HTTP katmanı, HTML ve JSON gövdesini `curl_cffi`'nin `content_callback`
işleviyle parça parça biriktirir. Sınır 8 × 1024 × 1024 bayttır: tam eşik
kabul edilir, aşan parça tamponda tutulmadan aktarım durdurulur. Başarılı HTTP
yanıtındaki taşma `too_large` verir ve yeniden denenmez. Gövde büyük olsa da
HTTP durumu biliniyorsa önceliği korunur: engel `blocked`, diğer 4xx
`http_error`, 5xx normal `network` tekrarlarıdır; yönlendirme hedefi yine
denetlenir. Her istek/yönlendirme/tekrarda boş tampon açılır. `Content-Length`
başlığına güvenilmez; alınan gövde baytları sayılır. Bu, bütün programın bellek
kullanımı için 8 MB garantisi değildir; metin/JSON ayrıştırması ayrıca bellek kullanır.

### Trendyol (sayfa başına 1 istek)

1. Ürün sayfası indirilir; `window['__envoy__SHARED_PROPS']` içindeki ürün verisi okunur.
2. Kimlik doğrulanır: URL'deki ürün kimliği, model ve kapasite (başlık +
   `Dahili Hafıza`/`slicingAttributes`).
3. Ana satıcı (buybox) ve `otherMerchants` teklifleri okunur.
4. Elenenler: stok dışı, yenilenmiş/ikinci el/teşhir, fiyatı veya satıcısı eksik,
   başka ürün sayfasına (başka renk) ait teklifler.
5. Kalanlardan en ucuzu seçilir; eşitlikte satıcı adına göre karar verilir.

### Hepsiburada (sayfa başına 3 istek; Tükendi ise 2)

1. Ürün sayfası indirilir; kimlik doğrulanır (JSON-LD adları, sayfa başlığı ve
   aynı SKU'nun bütün seçenek listelerindeki kapasite/renk tutarlılığı).
   Çelişki `identity` hatasıdır; satıcı/fiyat API'sine geçilmez.
2. `/api/v1/product/listings/{sku}` ile bütün satıcılar alınır.
3. Satıcı yoksa veya her satıcı açıkça satılamaz (`isSalable: false`) ise sonuç
   `Tükendi` olur. Bir satıcıda stok alanı hiç yoksa sonuç Tükendi **değil**,
   `parse` hatasıdır; site alanı değiştirirse sayfalar sessizce Tükendi olmaz.
   Listede sözlük olmayan bir satıcı kaydı varsa (ör. `[null]`) yanıt `parse`
   hatasıdır; kayıt atılıp boş liste veya daha dar satıcı kapsamı üretilmez.
   Bu denetim 6 Ekim ikinci denetiminde bulunan yanlış Tükendi ihtimalini kapatır.
4. Aynı oturumla `otherMerchants` fiyat isteği gönderilir; yenilenmiş/teşhir
   teklifleri elenir, en ucuz geçerli teklif seçilir.

### Fiyat ve stok kuralları

- **Güncel fiyat:** Sayfada gösterilen, koşulsuz indirimli fiyat.
  Trendyol'da `discountedPrice` ile `sellingPrice`'ın küçüğü (ör. "Net 400 TL
  İndirim" → 59.599 TL); Hepsiburada'da `discountedPrice`, yoksa `price`.
  "2 adet ve üzeri", sepet veya kupon koşullu indirimler dahil edilmez.
- **Üstü çizili fiyat:** Sayfada çizili görünen fiyat (Trendyol'da `originalPrice`
  ile `sellingPrice`'ın büyüğü); güncel fiyattan büyük değilse `null`. Üstü çizili
  fiyat ileride indirim tahmininin referansı **değildir**.
- Para kuruş cinsinden tam sayıdır: `5724900` = 57.249,00 TL.
- **Tükendi** yalnızca açık stok sinyaliyle verilir: Trendyol'da sayfadaki uygun
  teklifler açıkça stok dışıysa, Hepsiburada'da satıcı listesinde satılabilir
  teklif yoksa. Ağ/ayrıştırma hatası, engellenme veya çelişkili yanıt (satıcı
  listesi "satılabilir" deyip fiyat API'sinin boş dönmesi) **Tükendi değildir**,
  hata olarak raporlanır.
- **Kritik Stok** yalnızca Trendyol'un açık sinyaliyle (`isRunningOut`) verilir;
  Hepsiburada bu sinyali sağlamadığı için orada hiç üretilmez.

### Dönen alanlar: `PriceObservation`

| Alan | Anlamı |
|---|---|
| `listing_id` | Katalogdaki kalıcı bağlantı kimliği |
| `product_id` | Model ve kapasite düzeyindeki ürün kimliği |
| `platform` | Teklifin geldiği platform |
| `product_name`, `product_url` | Katalogdaki ürün adı ve kontrol edilen sayfa |
| `offer_url` | Seçilen satıcının doğrulanmış teklif adresi veya `null` |
| `current_price` | Güncel fiyat (kuruş) |
| `original_price` | Üstü çizili fiyat (kuruş) veya `null` |
| `seller_name`, `seller_rating`, `seller_rating_scale` | Seçilen teklifin satıcısı ve puanı (puan yoksa `null`) |
| `stock_status` | `Stokta Var`, `Kritik Stok` veya `Tükendi` |
| `timestamp`, `currency` | UTC gözlem zamanı, `TRY` |

`null` hata anlamına gelmez; kaynakta o bilginin güvenilir olarak bulunmadığını
gösterir. Satıcıların bütün teklifleri tek tek kaydedilmez; yalnızca seçilen
teklif döner. Bütün teklifler canlı kontrol aracında (`all_offers`) görülebilir.

### Satıcı teklifinin adresi

`offer_url`, fiyatı seçilen satıcının ölçüm anındaki adresidir. Trendyol'da
kazanan satıcının kendi `merchant.url` alanından okunur; `merchantId` seçimi
bulunmalı ve kaynakta satıcı kimliği varsa onunla eşleşmelidir. Sayfanın ana
satıcısının (varsayılan gösterilen teklif) kaydında adres alanı yoktur; adres,
katalog adresine kaydındaki pozitif tam sayı kimlikle `?merchantId=<id>`
eklenerek kurulur. Diğer satıcıların adresindeki `merchantId` bu kimliktir ve
sayfayı o satıcının teklifiyle açar (27 Ekim'de tarayıcıda doğrulandı);
varsayılan satıcı sonradan değişse de bağlantı ölçülen satıcıda kalır. Kimlik
eksik veya geçersizse adres kurulmaz. Diğer satıcılar için adres kurulmaz,
çünkü o listede kardeş renk sayfalarının satıcıları da bulunur. Bu kuraldan
önceki turlarda (56–57) Trendyol ana satıcı sonuçlarının adresi boştur.

Hepsiburada'da satıcı listesi ile fiyat yanıtının `listingId`, `merchantId`
ve satıcı adı eşleşirse ürün adresindeki `magaza` parametresi kazananın URL
kodlanmış adıyla değiştirilir. Başka satıcıya ait mevcut `magaza` seçimi
taşınmaz.

Adres HTTPS, platformun izinli alan adı ve aynı ürün yol kimliğiyle
doğrulanır. Eksik veya çelişkili bağlantı `null` kalır; geçerli fiyatı,
satıcı seçimini veya mevcut kabul/ret kararını değiştirmez. Bunun için
ek pazaryeri isteği gönderilmez. Stoksuz, hatalı veya bakılmamış sonuç
satıcı bağlantısı taşımaz.

Bağlantı `listing_checks.offer_url` alanında fiyatla birlikte saklanır.
005 migration'ı eski satırlara `NULL` ekler; kapanmış gözlemler geriye dönük
doldurulmaz ve mevcut değişiklik korumaları sürer. Yeni adresler ancak yeni
toplama sonuçlarıyla dolar. Link ölçüm anındaki satıcıyı hedefler; pazaryerinde
sonradan değişen fiyatı, stoku veya satıcının satıştan kalkmasını engellemez.
Satıcı teklifini kaldırdıysa Hepsiburada `magaza` değerini yok sayıp varsayılan
satıcıyı açar; Trendyol stoksuz satıcının sayfasını yine açar (4 Aralık'ta
tarayıcıda görüldü: 10:00 turundaki satıcı akşam listede yoktu, tek kelimelik
adı hâlâ satan satıcı doğru açıldı). Web ekranı bu yüzden bağlantının üzerinde
ölçülen satıcıyı ve saati, sayfa tablosunda da bu sınırı yazar.

### Hata kodları

Sayfa okunamazsa `FetchError(code, mesaj)` verilir (`app/scraper/http.py`).
Kod, toplama turunda `listing_checks.error_code` sütununa, keşifte rapora aynen
yazılır; hiçbiri fiyat veya Tükendi yerine geçmez.

| Kod | Nerede | Anlamı |
|---|---|---|
| `invalid_url` | HTTP | Adres düz bir HTTPS adresi değil (kullanıcı adı, port, `#` parçası ya da başka şema). |
| `invalid_host` | HTTP | Adres veya yönlendirme hedefi platformun izinli alan adı dışında. Mesaj hedefin alan adını ve yolunu yazar, ör. `(evil.example/yol)`; sorgu metni yazılmaz. |
| `limit` | HTTP | İstek bütçesi doldu (bütçeyi yalnız keşif verir). |
| `redirect` | HTTP | Yönlendirmenin hedefi yok ya da 3'ten fazla yönlendirme. |
| `blocked` | HTTP | Kaynak 401/403/418/429 döndürdü (engellendi); tekrar denenmez. |
| `http_error` | HTTP | Diğer 4xx (ör. 404); kalıcı sayılır, tekrar denenmez. |
| `network` | HTTP | Bağlantı hatası, zaman aşımı veya 5xx; tekrarlardan sonra da sürdü. 5xx bilerek ayrı bir kod almaz (karar, 6 Ekim): geçicidir ve [tur sonu ikinci okuma](#tur-sonu-ikinci-okuma) yalnız `network`'ü yeniden okuduğu için 5xx'i de kapsar. |
| `too_large` | HTTP | Başarılı yanıtın gövdesi indirme sırasında 8 MB sınırını aştı; aktarım durduruldu, tekrar denenmez. |
| `parse` | HTTP, scraper | Yanıt UTF-8 metin/JSON değil ya da sayfa verisi beklenen yapıda değil; teklif sözleşme doğrulamasından geçmedi. |
| `identity` | scraper, keşif | Sayfa hedef ürün değil: model, kapasite, dışlanan ifade, ağ türü ya da yenilenmiş/aksesuar/yurt dışı sürüm. |
| `no_eligible_offer` | scraper | Uygun satılabilir teklif yok, ama Tükendi için açık stok sinyali de yok. |
| `api_error` | Hepsiburada | Satıcı listesi veya fiyat API'si başarısız ya da satılabilir satıcı için boş yanıt verdi. |
| `plugin` | factory | Platform adaptörü yüklenemedi. |
| `validation`, `unexpected`, `storage` | toplama turu | Gözlem doğrulanamadı veya başka sayfaya ait; beklenmeyen istisna (ayrıntı loga yazılır); veritabanı değeri reddetti. Tur üçünde de sürer. |

## Kimlik kuralları

Keşif ve scraper aynı fonksiyonu (`app/scraper/parsing.py → identify`) kullanır;
böylece keşfin kabul ettiği sayfayı scraper aynı girdilerle reddetmez.

- Ürün adresi kimliği de `app/scraper/parsing.py` içindeki
  `trendyol_product_id(url)` ve `hepsiburada_sku(url)` ile ortak okunur. İki
  scraper, iki keşif modülü ve katalog eşleştirme bu yardımcıları kullanır.
  Kimlik yalnız ürün yolundan çıkarılır; sorgu veya alan adındaki metin kimlik
  sayılmaz. Geçerli sorgu parametreleri, son eğik çizgi ve göreli ürün yolları
  kabul edilir; yardımcılar adresi yeniden yazmaz.
- Trendyol kimliği küçük harfli `-p-` ardından rakamlardır; rakama yapışık harf
  reddedilir. Kimlik metin olarak kalır, baştaki sıfırlar korunur. Hepsiburada
  ürün kodu `-p-HBCV…` içindeki harf/rakam SKU'sudur ve büyük harfe çevrilir.
  Kimlik bulunamazsa ortak yardımcılar `None` döndürür. Mevcut scraper
  doğrulaması geçersiz ürün adresinde `identity` verir; Trendyol'da sorunlu
  satıcı teklifi fiyat seçiminden `different_product_page` gerekçesiyle elenir.
  Hepsiburada SKU reddi ürün isteğinden önce, Trendyol scraper doğrulaması
  mevcut ürün isteğinden sonra çalışır; istek sırası korunur.
- Hepsiburada grup (`-pm-HBC…`) kimliği keşfe özgü ayrı kuraldır; ürün SKU'su
  sayılmaz. Katalog eşleştirmede bilinmeyen platform `None` döndürür. Keşfin
  kaynak/adres/sayfa karşılaştırması ve canonical tam SKU koruması bu kimliği kullanır.
- Başlık tam modeli içermeli: "iPhone 16" hedefi "iPhone 16e", "16 Plus",
  "16 Pro" başlıklarını; "Galaxy S24" hedefi "S24+", "S24 FE", "S24 Ultra"
  başlıklarını; "iPhone 13" hedefi "13 mini" başlığını kabul etmez.
- Yenilenmiş, ikinci el, teşhir, **yurt dışı sürüm** ("International Version",
  "Global Version", "Yurt Dışı") ve aksesuar (kılıf, şarj, koruyucu…) reddedilir.
  Kayıtlı "Kılıfı", "Adaptörü", "Kapağı" yazımları da başlıklarda bütün sözcük
  olarak reddedilir (`kilifi`, `adaptoru`, `kapagi`). Başlık veya yapısal veri
  doğru kapasiteyi taşısa da ret `identity` olur. Genel Türkçe ek tahmini yoktur.
- Yenilio + isteğe bağlı Outlet + A/B/C + Kalite birleşimi de başlıkta
  kapsam dışıdır (13 Ekim gerçek kaynak bakımı). Örnekler: "Yenilio A Kalite",
  "Yenilio B Kalite", "Yenilio Outlet C Kalite". Normalleştirilmiş sözcük
  sınırları ve boşluk/tire/alt çizgi korunur; tek outlet/kalite veya satıcı
  adı yeterli ret sinyali değildir. Keşif kartı/ürün ve scraper aynı ortak
  kurala bağlıdır; fiyat okumasından önce identity reddi vardır.
- Keşfin kategori süzgeci "Kapağı" ve "Adaptörü" yazımlarını da reddeder;
  "Kılıfı" mevcut `kilif` kuralıyla zaten reddediliyordu. "Cep Telefonu Kapağı"
  ve "Cep Telefonu Adaptörü" kategori örnekleri yapay sınamadır; bu adlarla
  gerçek bir kaynak kategorisi görüldüğü iddia edilmez.
- Kapasite, sayfanın yapısal verisinden ve başlıktan okunur; iki kaynak
  çelişirse sayfa reddedilir, hiçbirinde yoksa da reddedilir. TB desteklenir
  (1 TB = 1024 GB). Ardından "RAM" yazan değer hafıza sayılmaz ("128 GB 12 GB
  Ram" → 128). Etiketsiz iki değer varsa ("12GB+512GB") başlık kullanılmaz,
  yapısal veri kullanılır.
- Hepsiburada'da `variant_identity(soup, sku)` aynı SKU'nun bütün
  `allVariantCombinations` kayıtlarını karşılaştırır. Keşif kapasite ve rengi
  buradan alır; scraper'ın `variant_capacity` yardımcısı da aynı doğrulamaya
  bağlıdır. Farklı geçerli kapasite veya normalize edilmiş renkler `identity`
  üretir; başka SKU'nun çelişkisi açılan ürünü etkilemez. Eksik/ayrıştırılamayan
  kapasite ve boş renk çelişki değildir. Tek geçerli kapasite kullanılır;
  kapasite bulunamazsa başlık doğrulaması sürer. `1 TB`/`1024 GB` ve mevcut
  normalizasyonla eşdeğer renk tekrarları kabul edilir; rengin ilk dolu kaynak
  metni korunur. Renk çevirisi veya eş anlamlı eşleştirmesi yapılmaz.
  Keşifte SKU herhangi bir listede bulunabilir; hiçbirinde yoksa reddedilir.
  Scraper'da seçenek bulunmadığında başlıktan kapasite doğrulaması korunur.
  Grup sayfalarının ve bağlantı kuyruğunun son dolu listeden ilerlemesi değişmedi.
- Ayrı model sayılan ekler: Pro, Plus, Max, Ultra, FE, Lite, mini, **Edge, Air**.
  "Galaxy S25 Edge" S25 hedefine, "iPhone 17 Air" yazan bir sayfa iPhone 17
  hedefine girmez.
- Satıcıların `_` ile ayırdığı adlar ("Galaxy S25 Ultra_12GB_256GB") boşlukla
  ayrılmış gibi okunur; aksi halde "Ultra" görülmüyor ve sayfa hem S25 hem S25
  Ultra sayılıyordu (canlıda `catalog_conflict` olarak yakalandı).
- Hedefin `exclude_terms` ifadelerini içeren başlıklar reddedilir; hedefte
  `network` varsa sayfanın yapısal ağ türü hedefle çelişemez.
- Trendyol'da model adında açık 5G varsa yapısal Mobil Bağlantı Hızı değeri
  açık 4G olduğunda verify_model_network iki tüketicide de identity verir.
  4.5G/4,5G/LTE/4G LTE mevcut network_type ile 4G sayılır. Değer eksik/
  tanınmıyorsa bu koruma yeni çıkarım yapmaz; 5G+, 5G NR ve 4G/5G mevcut
  5G tanımında kabul edilir. Kontrol fiyat/adaydan önce uygulanır; modelde
  5G yazmaması 4G kabul kuralı değildir. Kaynak 797850359, 14 Ekim.

## Veritabanı (PostgreSQL)

PostgreSQL 17, katalog kopyasını ve fiyat turlarını saklar.
[Zamanlanmış tur](#zamanlanmış-tur-görev-zamanlayıcı)

### Bir kerelik kurulum (Windows)

1. EDB PostgreSQL 17, Server ve Command Line Tools bileşenleri.
   Locale `C` seçilir. ASCII dışı Windows locale adı `initdb`'yi bozar.
2. Yönetici `psql -U postgres -h localhost` oturumunda:

   ```sql
   CREATE ROLE fiyat_takip LOGIN;
   \password fiyat_takip
   CREATE DATABASE fiyat_takip OWNER fiyat_takip TEMPLATE template0 ENCODING 'UTF8' LOCALE_PROVIDER builtin BUILTIN_LOCALE 'C.UTF-8';
   CREATE DATABASE fiyat_takip_test OWNER fiyat_takip TEMPLATE template0 ENCODING 'UTF8' LOCALE_PROVIDER builtin BUILTIN_LOCALE 'C.UTF-8';
   ```

   Rol yalnız bu DB'lerin sahibidir. Parolada ASCII kullan. `pg_hba.conf`
   yalnız yerel bağlantıya izin verir.
3. Parolayı `%APPDATA%\postgresql\pgpass.conf` dosyasına
   `localhost:5432:*:fiyat_takip:ŞİFRE` biçiminde kaydet.
4. Şifresiz kullanıcı değişkenlerini ayarla, terminali ve IDE'yi yeniden aç.

   ```powershell
   setx DATABASE_URL "postgresql://fiyat_takip@localhost:5432/fiyat_takip"
   setx TEST_DATABASE_URL "postgresql://fiyat_takip@localhost:5432/fiyat_takip_test"
   ```

5. `python -m app.database migrate` ile şemayı kur.

`python -m app.database migrate` / `status` / `sync-catalog [--dry-run]`
çıkışları 0 başarı, 1 komut hatası (stderr'de `Veritabanı komutu başarısız: …`),
2 argüman hatasıdır.

### Tablolar

| Tablo | İçerik |
|---|---|
| `platforms`, `products`, `listings` | Asıl kaynak `catalog.json` dosyasının DB kopyası. Bağlar yabancı anahtarlarla korunur. |
| `collection_runs` | Tetikleyici (`scheduled`/`manual`), durum (`running`/`completed`/`interrupted`), zaman, katalog SHA'sı ve planlanan sayfa. |
| `listing_checks` | Tur × planlanan sayfa. NULL bakılmadı, `offer` fiyat, `sold_out` Tükendi, `error` hata. Fiyat kuruştur. |
| `schema_migrations` | Uygulanan numara/ad ve parmak izi. |
| `market_history` | Ayrı Cimri ürün/kaynak/gün kaydı. |
| `product_run_prices` | Tamamlanmış tur × ürün için en düşük fiyat ve karşılaştırma. |

### Veritabanının zorladığı kurallar

`(run_id, listing_id)` tekil, `(listing_id, product_id)` yabancı anahtardır.
Tek `running` tur olabilir. Yalnız kapanmış turun bitiş zamanı vardır.
Marka/model/kapasite harf büyüklüğünden bağımsız tekildir.

`offer` pozitif fiyat, satıcı ve satılabilir stok ister. Puan ölçeğini
aşamaz. Çizili fiyat yalnız güncel fiyattan büyükse bulunabilir. `sold_out`
yalnız Tükendi stok durumunu taşır. Fiyat, çizili fiyat, satıcı, puan ve
ölçek boş kalır. Hata fiyat, satıcı veya stok taşımaz. Planlı satırın
sonuç alanları boştur. `CHECK` NULL'ı geçirebildiği için `CASE` ve
`IS NOT NULL` kullanılır. 005'in satıcı URL'si yalnız `offer` ile dolabilir.
Eski URL alanı NULL kalır.

#### Tetikleyiciler: neyin değişip neyin değişmediği

002 silme ve `TRUNCATE` işlemlerini engeller. İhlal SQLSTATE `23000` döner.

| Tablo | Kimlik alanları | Güncellenebilen |
|---|---|---|
| `platforms` | `key` | `name`, `active` |
| `products` | `product_id`, `product_key`, marka, model, kapasite | `active` |
| `listings` | `listing_id`, `product_id`, `platform` | `url`, `color`, `active` |
| `collection_runs` | `run_id` (`GENERATED ALWAYS`), tetikleyici, başlangıç, katalog SHA'sı, planlanan sayı | Çalışan turda `status`/`finished_at`, her turda `note` |
| `listing_checks` | `run_id`, `listing_id`, `product_id` | Çalışan turda sonuç bir kez yazılır ve donar. |

Tek istisna çalışan turun `network` sonucudur. `003_closed_run_guards.sql`
kapanmış turun ilk sonuç yazımını ve durum/bitiş güncellemesini reddeder.
Yazım, `FOR SHARE` ile tur kapanışıyla sıraya girer.
[İkinci okuma](#tur-sonu-ikinci-okuma)

- **Bilerek silme.** Sahibi tur dışında önce `SELECT` ile kapsamı
  kontrol eder. Tetikleyiciyi kapatır ve işlemden sonra açar.

  ```sql
  ALTER TABLE listing_checks DISABLE TRIGGER listing_checks_no_delete;
  DELETE FROM listing_checks WHERE listing_id = 'hepsiburada_ornek';
  ALTER TABLE listing_checks ENABLE TRIGGER listing_checks_no_delete;
  ```

  Tetikleyiciler `<tablo>_no_delete`, `<tablo>_no_truncate` ve
  `<tablo>_guard_update` biçimindedir.

### Karşılaştırılabilirlik (`product_run_prices`)

Yalnız `completed` tur × ürün satırı üretilir. Sayımlar
`planned_pages`, `answered_pages`, `offer_pages`, `sold_out_pages`,
`error_pages` alanlarındadır. `offer` ve `sold_out` cevap sayılır.
`best_price` ve `best_listing_id` minimum tekliftir. Eşitlikte küçük
kimlik kazanır, fiyat yoksa boş kalır. Önceki tur o ürünün bulunduğu önceki tamamlanmış turdur.
`comparable_with_previous` yalnız aynı cevap veren sayfa kümesinde
doğrudur. İlk, cevapsız veya kapsamı değişen tur karşılaştırılmaz.
`hours_since_previous` yalnız bilgidir. Hata, giriş ve dönüşte kapsamı bozar.

```sql
SELECT run_id, run_started_at, best_price / 100.0 AS en_ucuz_tl,
       previous_best_price / 100.0 AS onceki_tl,
       comparable_with_previous, hours_since_previous
FROM product_run_prices
WHERE product_id = 1
ORDER BY run_id;
```

### Toplama turu (`python -m app.collection`)

1. Ortak `data/scrape.lock` ve güncel şemadan sonra DB advisory lock
   alınır. Meşgul kilit çıkış 3 verir. İki kilit de alındığında eski
   `running` turlar `interrupted` yapılır.
2. Katalog eşitlenir. Çakışmada tur açılmaz. Etkin platform/ürün/sayfalar
   `--prefix` filtresiyle planlanır. Tur ve sonuçsuz satırlar tek işlemde yazılır.
3. Her sonuç hemen yazılır ve ilerleme basılır. Sonunda yalnız `network`
   için ikinci okuma yapılır. Tur kapanır, ardından özet okunur.

| Sonuç | Yazım |
|---|---|
| Stokta Var / Kritik Stok | `offer` ve teklif alanları |
| Tükendi | `sold_out`, fiyat ve satıcı boş |
| `FetchError` | `error`, aynı kod ve mesaj |
| Yanlış sayfa/geçersiz gözlem | `validation`. Scraper ayrıştırma hatası `parse` olabilir. |
| Beklenmeyen hata | `unexpected`, ayrıntı logda |
| Reddedilen DB değeri | `storage`. Metindeki NUL (`\x00`) temizlenir. |

Sayfa hatasında tur sürer. Ctrl+C/kesen DB hatasında `interrupted`,
bakılmayan sayfa NULL kalır. DB kopmuşsa sonraki tur kalan `running`
kaydını kapatır. İkinci kapanış reddedilir. `--scheduled` tetikleyicisi
`scheduled`, varsayılan `manual` olur. `--prefix` nota yazılır.

| Çıkış | Anlamı |
|---|---|
| 0 | Tamamlandı, sayfa hatası yok |
| 1 | Başlama (şema/ayar/çakışma/etkin sayfa), kesen DB veya özet hatası |
| 2 | Tamamlandı, sayfa hatası var |
| 3 | Kilit meşgul |
| 130 | Ctrl+C |

#### Tur sonu sürekli hata uyarısı

Zamanlanmış tur tamamlanır ve en az bir sayfa hata verirse, özet okunduktan
sonra salt okunur bir işlemde
[sağlık raporundaki kural](#haftalık-sağlık-raporlarını-okuma) sabit 3
çevrimiçi turla uygulanır. Bulunan sayfalar özetin sonunda tek `UYARI:`
satırıdır: sayfa ve etkilenen ürün sayısı, "ürün okunamıyor" sayısı ve en çok
5 sayfa (`product_key`, ardışık tur). Uyarı yoksa satır yazılmaz. Sorgu hatası
tek satır not bırakır; tur `completed` kalır, çıkış kodu değişmez. Elle tur
uyarı aramaz.

#### Kapanış sonrası hatalar

Autocommit kapanışından sonra SQL/bağlantı hatası 1, Ctrl+C 130
verir. Tur `completed`, sonuçlar kayıtlı kalır.

#### Tur sonu ikinci okuma

Yalnız `error`/`network` (5xx dahil), kapanıştan önce, yeni
scraper ve aynı `check_listing` ile bir kez denenir. İstek aralığı
3 sn'dir. Ardışık 5 `network` hatası geçişi durdurur. İlk geçiş
bu sınırla durmaz.

Başka sonuç gelirse `rewrite_network_result` aynı satırı yeni
`checked_at` ile değiştirir. Tekrar `network` veya yazma reddinde ilk
satır kalır. Ret loglanır. Log, denenen sayfa ve sonuçları; not, yalnız
düzelen/kalan/denenmeyen sayıları taşır. Son çıkış ve karşılaştırılabilirlik
düzeltilmiş sonuca göre hesaplanır. Hiç `network` yoksa ikinci okuma ve
not oluşmaz.

### Zamanlanmış tur (Görev Zamanlayıcı)

`scripts/zamanlayici_kur.ps1` yönetici izni istemeden
`\FiyatTakip\FiyatToplamaTuru` görevini kurar/yeniler, `-Kaldir` siler.
`-ExecutionPolicy Bypass` yalnız çağrılan süreç içindir. `pythonw.exe`
ve kullanıcı ortamında `DATABASE_URL` gerekir.

Yerel 10:00/22:00'de proje kökünde
`.venv\Scripts\pythonw.exe -m app.collection --scheduled` çalışır.
Oturum açıkken, kilitli ekran ve pilde de çalışır. Uyandırma yoktur,
2 saat sınırı vardır. Kaçan tetiklemeler uygun oturumda bir kez
telafi edilir. Kesinti, `IgnoreNew` veya kod 3 telafi edilmez.
`IgnoreNew` ayrı log/DB/çıkış bırakmaz. Kapanamayan `running` turu
sonraki tur kapatır. Ağ/uyku kesintilerinde ikinci okuma geçerlidir.

`data/logs/tur_<yerel tarih-saat-mikrosaniye>.log` başlangıç, ilerleme,
hata, HTTP tekrar deneme sayısı (varsa), bitiş/süre özeti ve çıkışı saklar;
her zamanlanmış çalışma bitiminde `data/logs/runs.jsonl` dosyasına tek satırlık
JSON özet eklenir. Ortak kilit alındığında yan `data/scrape.lock.owner.json`
dosyası PID/komut/başlangıç yazar (`exit 3` teşhisi için). 1/3 de loglanır.
Log açılamazsa tur başlamaz, `pythonw` altında yalnız `0x1` görünür. Windows
`0x0/0x1/0x2/0x3` CLI ile aynıdır. `0x41301` çalışıyor demektir.

Modern Standby bu bilgisayarda ekran kapanınca uyutabilir. AC'de
kapak eylemi “hiçbir şey yapma”, `STANDBYIDLE`, `VIDEOIDLE`,
`VIDEOCONLOCK` 0'dır. Armoury Crate nedeniyle Dengeli/Silent/Performance
planlarının üçüne uygulanır. Pilde kapak eylemi aynı, ekran/uyku süreleri
mevcut ayardadır. [İşletim kanıtı](arsiv/teknik_2026-11-23.md#zamanlanmış-tur-görev-zamanlayıcı)

#### Geç veya kaçan turun nedeni

Görev geçmişi kapalıysa `LastRunTime`, `LastTaskResult`, önceki
log ve Windows System günlüğünü karşılaştır. Tarihleri tura uyarla.

```powershell
Get-WinEvent -FilterHashtable @{ LogName = 'System'
    StartTime = (Get-Date '2026-11-12 04:00'); EndTime = (Get-Date '2026-11-12 17:00') } |
    Where-Object {
        ($_.ProviderName -eq 'Microsoft-Windows-Kernel-General' -and $_.Id -in 12, 13) -or
        ($_.ProviderName -eq 'Microsoft-Windows-Kernel-Power' -and $_.Id -in 41, 42, 506, 507) -or
        ($_.ProviderName -eq 'Microsoft-Windows-Power-Troubleshooter' -and $_.Id -eq 1) -or
        ($_.ProviderName -eq 'User32' -and $_.Id -eq 1074) -or
        ($_.ProviderName -eq 'Microsoft-Windows-Winlogon' -and $_.Id -in 7001, 7002) } |
    Sort-Object TimeCreated | Select-Object TimeCreated, ProviderName, Id
```

12/13 açılış/kapanış, 42 uyku, Power-Troubleshooter 1 uyanış,
506/507 modern bekleme, 41 düzgün kapanmamış sistemin açılışıdır.
107 uyanma saati olarak kullanılmaz. User32 1074 isteği ve süreci,
Winlogon 7001/7002 oturum açılış/kapanışını gösterir. Kilit ekranı
oturumu kapatmaz. Telafi için bilgisayarın uyanık olması ve oturum
gerekir. Açılışta ağın hazır olması ayrı koşuldur.

### Zamanlanmış keşif (Görev Zamanlayıcı)

`scripts/kesif_zamanlayici_kur.ps1` yönetici izni istemeden
`\FiyatTakip\HaftalikKesif` görevini kurar/yeniler, `-Kaldir` siler.
Pazar 14:00'te proje kökünde `.venv\Scripts\pythonw.exe -m app.discovery --scheduled --dry-run`
çalışır. Kurulu `-OtomatikKabul` modu `--scheduled --auto-accept` kullanır.
Seçeneksiz kurulum önizlemeye döner. DB ve otomatik Git işlemi yoktur.

Oturum açık olmalıdır. Pilde çalışır, uyandırmaz, `IgnoreNew` ve 2
saat sınırı vardır. Kaçan/atlanan iş telafi edilmez. Çalışırken canlı
iş açma. `data/logs/kesif_<yerel tarih-saat>.log` ve
`data/discovery/kesif_<yerel tarih-saat>.json` aynı damgayı taşır.
Rapor klasörü taramadan önce hazırlanır. Yazılamazsa 1, kilit meşgulse
3. Log açılamazsa yalnız görev sonucu `0x1` görünür. Kesinti sonrası
hazırlık kaydını sonraki başlangıç uzlaştırır. Her hedef/platform için
`stderr`'e `[keşif i/N]` başlangıç ve bitiş ilerleme satırları yazılır.
Tarama sırasında katalog veya ayar değişirse (`ReportMismatch`), ham
rapor `unapplied_<rapor>.json` adıyla kurtarılır.

`Get-ScheduledTaskInfo -TaskPath '\FiyatTakip\' -TaskName 'HaftalikKesif'`
sonucu `0x0` tam, `0x2` kısmi, `0x3` kilit, `0x1` hatadır.
Log tarihini ve son çıkışı kontrol et. Log ve rapor saklanır.
Kaçan keşfi kullanıcı elle başlatır.

Otomatik mod yalnız doğrulananları ekler. Sonraki tur DB'yi eşitler.
Önizleme `python -m app.discovery --apply-report data\discovery\kesif_<tarih-saat>.json`
ile uygulanır. Katalog Git'e ayrı onayla alınır. Yeni sayfalar geçmişi
silmez. `y_sabit` başlangıç kapsamını korur. Sıkı 30+7, kapsamı
değişen pencereyi eler. [Etiket kuralları](ml_teknik.md#günlük-seri-ve-etiketler-python--m-appml-labels)

### Katalog eşitleme (`sync-catalog`)

Asıl kaynak `catalog.json`, eşitleme tek transaction'dır.
`--dry-run` aynı işlemi geri alır. Tur başında da uygulanır.
Platform adı/aktifliği, ürün aktifliği ve sayfanın adres/renk/aktifliği
güncellenebilir. Kimlik alanı, başka kaydın `product_key`i veya
URL'siyle çakışma bütün işlemi durdurur. Katalogdan düşen kayıt
silinmeden pasife alınır.

Her tabloda önce güncelleme sonra ekleme yapılır. İki adresin
karşılıklı takası tek adımda reddedilir. BOM kabul edilir.
Şema güncel olmalıdır. İkinci eşitleme fark üretmez. Satır
sonundan bağımsız katalog SHA-256, `collection_runs.catalog_sha256`
ve komut çıktısında yer alır.

### Migration kuralları

`NNN_ad.sql`, 001'den boşluksuz, tekil numara ve küçük `.sql`
uzantısı ister. Dosyalar paket verisidir. Eksik/bozuk dosya veya
koddan yeni DB hata verir. Dosya başına tek transaction uygulanır.
Eşzamanlı `migrate` 30 sn'ye kadar bekler.

`migrate` ve `status` uygulanmış dosyanın adını ve satır sonundan
bağımsız SHA'sını denetler. Değişiklik yeni numarayla ayrı kopyada
geliştirilir. Bitince dosyayı ekle ve tur başlamadan, 10:00–10:40
ile 22:00–22:40 dışında `migrate` çalıştır.
[Eski şema ve işletim ayrıntıları](arsiv/teknik_2026-11-23.md#veritabanı-postgresql)

## Cimri geçmişi (bir defalık alım ve aktarım)

`market_history` ayrı seridir. Son alım 2 Kasım 2026'da tamamlandı.
Düzenli alım yoktur. Yeni alım ayrı karar ister. [Kapsam](../README.md#-güncel-kapsam)
[Alım ve aktarım kayıtları](arsiv/teknik_2026-11-23.md#cimri-geçmişi-bir-defalık-alım-ve-aktarım)

### Eşleştirme dosyası

`config/market_history.json`, `version: 1`, `source: "cimri"` ve `entries`
taşır. Tekil `product_key`, `url` ve `cimri_product_id`, etkin katalog
ürününe ait HTTPS Cimri telefon ana sayfasını gösterir. Model/kapasite
yerine benzer ürün veya renk sayfası kullanılmaz. URL/kimlik tahmin edilmez.
Alım sayfa ve API kanıtını ayrıca doğrular.
[Tarihli eşleştirme örnekleri](arsiv/teknik_2026-11-23.md#eşleştirme-dosyası)

### Yerel alım (`capture`)

Zamanlanmış işler bittiğinde kullanıcı çalıştırır.

```powershell
$cimriKlasor = "data\market_history\katalog_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe -m app.market_history capture `
  --mapping config\market_history.json --output-dir $cimriKlasor
$LASTEXITCODE
```

`--mapping` ve `--output-dir` zorunludur. `--product-key` tekrarlanabilir.
Seçenek yoksa etkin katalog raporlanır. Var olan klasöre yazılmaz.
Ortak kilit meşgulse klasör oluşmaz. Alım DB'ye bağlanmaz.

`PageClient` sayfa ve `POST https://www.cimri.com/api/cimri`
`priceHistoryV2Query` sorgusu için toplam dört istek (yönlendirme/tekrar
dahil), ortak bekleme, alan adı ve 8 MB sınırı kullanır.
`__OCTOPUS_DATA__` kimliği eşleştirmeyle, marka katalogla, gömülü başlık
ve her H1 model/kapasiteyle eşleşmelidir. Kategori tam `cep-telefonlari`
olmalıdır. Yenilenmiş/ikinci el/teşhir başlıkları ve kategorileri elenir.
Sonra grafik istenir ve API kimliği doğrulanır. `blocked` kalan istekleri
durdurur, diğer ürün hatalarında devam edilir.

`lastDay` geriye doğru en çok 366 noktanın tarihini belirler. Pozitif,
en çok iki ondalıklı fiyat `money` ile kuruşa çevrilir. Sayısal sıfır,
tabloyla çelişmiyorsa eksiktir. Eksik NULL kalır. Ortak günler tabloyla
eşleşmelidir. Ortak gün yoksa `table_comparison: "unavailable"`.
Geçersiz tarih veya fiyat reddedilir.

İlk teklif yoksa API korunur. Geçerli ilk teklif yalnız son API
fiyatının yerini alır. İlk teklif varken son API fiyatı sıfır/NULL ise `parse`.
Dönüşüm için `page_started_at_utc` ve `captured_at_utc` sıralı ve
`lastDay` ile aynı İstanbul gününde olmalıdır. Fark `parse` olur.
Ortak tablo günleri dönüşümden sonra karşılaştırılır. `latest_price`
gün, `page_first_offer`/`api` kuralı, API/ilk teklif/etkin kuruşlar,
`changed` ve tablo karşılaştırmasını taşır. Ağsız doğrulama kayıtlı
zamanları, İstanbul hesabı `ZoneInfo`/`tzdata` kullanır.

`responses/<product_key>.html` alınmış metin, `responses/<product_key>.json`
ayrıştırılmış API nesnesidir. SHA-256 yerel baytlara aittir. Eksik gövde
üretilmez. Kimlik/grafik hatasında seri kabul edilmez. Sürüm 1 rapor
kaynak, UTC zaman, kapsam, ürün kimliği/eşleştirme, istek, yol/SHA ve
`history`yi tutar. Noktalar sıralı gün/kuruştur. Ürün `captured`,
`error`, `unmapped`, `not_attempted` veya `interrupted`, rapor
`running`, `completed`, `partial`, `interrupted` veya `failed` olur.
Ürün başına atomik yazım yapılır. Disk hatası isteği durdurur, Ctrl+C
kayıtları korur. İstemci ve kilit kapanır.

Çıkış 0 başarı, 2 kısmi (eşleştirmesiz ürün dahil), 1 ayar/seçim/klasör/
dosya hatası, 3 kilit, 130 Ctrl+C.

### Ağsız aktarım (`import`)

```powershell
.venv\Scripts\python.exe -m app.market_history import <alım_klasörü> --dry-run
.venv\Scripts\python.exe -m app.market_history import <alım_klasörü>
```

Sürüm 1, `source: cimri`, son durum ve UTC zamanları gerekir.
`running`, bozuk zarf ve tekrarlı kimlik reddedilir. Yalnız
`captured` doğrulanır. `page_started_at_utc` ve `latest_price` gerekir.
Kayıtlı eşleştirme ve alım klasöründeki HTML/API kullanılır. Katalog
kimliği, SHA, zaman ve yeniden hesaplanan geçmiş/özet eşleşmelidir.
Fiyat pozitif bigint veya NULL'dır. Karşılaştırılamayan tarihler raporlanır.

Dosya ve DB tur kilitleri beklemeden alınır. Önce tüm ürün kimlikleri
DB ile eşleşmelidir. Katalog eşitlenmez ve tur açılmaz/kapatılmaz.
Gün anahtarı `(product_id, source, day)`. Kaynak `cimri`, kimlik
pozitif rakam dizisi, URL HTTPS telefon yolu ve tarihler sonlu olmalıdır.
Üç SHA-256 HTML, API ve rapor baytlarını tanımlar. 004 tabloyu ekler.
UPDATE, DELETE ve TRUNCATE reddedilir.

Ürün başına READ COMMITTED işlem, önce karşılaştırma, sonra
`ON CONFLICT DO NOTHING`, commit öncesi yeniden okuma uygular.
Aynı fiyat (NULL–NULL dahil) ve Cimri kimliğinde ilk satır kalır.
Adres/zaman/hash tek başına fark değildir. Farklı Cimri kimliği veya
tam gün fiyatı bütün ürünü geri aldırır. Diğer uygun ürünler sürer.
Gün, alımın İstanbul tarihiyse yarımdır. Ortak günde iki kayıttan
biri yarımsa fiyat farkı ilk satırı korur ve “Yarım gün farkı”
olarak raporlanır. Aynı sayısına ve çıkışa etki etmez. Kimlik farkı
yarım günde de çelişkidir.

DB/SQL hatasında önceki ürünler kalır. COMMIT cevabı kaybolursa son
ürün belirsizdir. Tekrar çalıştırma sonucu çoğaltmadan netleştirir.
`--dry-run` tek REPEATABLE READ, READ ONLY işlemde terminale
ekleme/aynı/yarım gün/çelişki ve eski/yeni fiyat-kimlik bilgisi verir.
Normal aktarım kontrolleri yeniden yapar. Çıkış 0 başarı/aynı,
2 atlanan/çelişkili ürün, 1 yapı/kimlik/şema/DB hatası, 3 kilit,
130 Ctrl+C. Girdi dışında kalan eşleştirmeler çıkışı değiştirmez.

### Gerçek aktarımın akışı

Ana ve ek alımlar ayrı klasörlerde önizlenip ayrı aktarılır.
Ek alım başarısız/denenmemiş ürünleri tamamlar. READ ONLY denetim
kimlik, adres, gün, kuruş, zaman ve üç hash'i kanıtla karşılaştırır.
Tekrarda 0 yeni satır ve ilk kaynak beklenir. Atlanan ürün 2 verebilir.

### Kullanım değerlendirmesi

19 Ekim incelemesinde indirme/saklama kısıtlı, yerel gösterim ve
ML belirsiz bulundu. Kullanım uygunluğu doğrulanmadı. 23 Ekim kullanıcı
kararı son bir alımı ve ML kullanımını onayladı.
[Kararlar](../proje_plani.md#5-kararlar)
· [Tarihli koşul incelemesi](arsiv/teknik_2026-11-23.md#kullanım-değerlendirmesi)

## Yerel API: kurulum ve okuma hesabı

### Bağımlılıklar ve HTTP sınırı

`web` grubu FastAPI 0.142.4, Uvicorn 0.54.0, Streamlit 1.65.0,
Psycopg Pool 3.3.3, HTTPX 0.28.1 ve Altair 6.3.0 içerir. Python 3.13'te
`pip install -e ".[dev,web]"` ile kurulur; `pip check` bağımlılık uyumunu
denetler. Temel toplama bağımlılıkları ve yazıcı bağlantı kodu değişmedi.
Sürümler sabittir; yükseltme ayrı karar ve tam test ister. [FastAPI](https://pypi.org/project/fastapi/),
[Streamlit](https://pypi.org/project/streamlit/).

AGENTS/mimari testine işlenen HTTPX istisnası iki modül içindir:
`app/ui/api_client.py` ve `app/web_gateway.py` (4 Aralık). İkisi de yalnız
sabit `http://127.0.0.1:8000` yerel API'sine, yönlendirme izlemeden, ortam
proxy'si kullanmadan ve zaman aşımıyla gider; hedef/yönlendirme/zaman aşımı
`tests/test_api_client.py` ve `tests/test_web_gateway.py` içinde sınanır.
Diğer `app/` modüllerinin HTTPX izni yok.
Pazaryeri erişimi yalnız `app/scraper/http.py` ve curl_cffi üzerinden sürer.

### Okuma hesabının bir kerelik kurulumu

Önce 001–006 uygulanmış olmalıdır. `scripts/api_okuma_rolu.sql` yönetici
hesabıyla çalışır; yeni tablo/migration yoktur. `fiyat_takip` DB'sinde
`fiyat_takip_api`, `_test` DB'sinde `fiyat_takip_api_test` seçilir. Diğer DB
adları reddedilir. Script tekrar çalışabilir; mevcut rolün yönetici/üye/sahip
veya yazma yetkili olması hata üretir, kurulumun bütün izinleri geri alınır.

Verilen izinler CONNECT, public şemasına USAGE ve şu sekiz nesneye SELECT:
`schema_migrations`, `platforms`, `products`, `listings`, `collection_runs`,
`listing_checks`, `product_run_prices`, `market_history`. Yeni nesnelere
otomatik izin verilmez. Rolün varsayılan işlemi READ ONLY'dir; bu varsayılan
kapatılsa da proje tablolarına yazma ve kalıcı nesne oluşturma izni yoktur.

PostgreSQL'in `psql.exe` yolu bu bilgisayarda doğrulanmıştır. Tam yollarla
herhangi bir PowerShell klasöründen, kullanıcı yönetici şifresini terminale
girerek çalıştırır:

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PGCLIENTENCODING = "UTF8"
$apiPsql = "C:\Program Files\PostgreSQL\17\bin\psql.exe"
& $apiPsql -X -h localhost -U postgres -d fiyat_takip_test -v ON_ERROR_STOP=1 -c "SET client_encoding TO 'UTF8';" -f "C:\Users\Emir\Desktop\Staj\scripts\api_okuma_rolu.sql"
& $apiPsql -X -h localhost -U postgres -d fiyat_takip_test
```

SQL dosyası UTF-8'dir. Kodlama ayarı verilmezse psql Türkçe Windows'ta
WIN1254 kullanır ve kurulum hata verir; COMMIT'e ulaşılmaz. Yukarıdaki komut dosyadan önce bağlantının kodlamasını açıkça
UTF8 yapar; `-X` kişisel psql başlangıç dosyasını devre dışı bırakır.
Kurulum ancak rol hazır bildirimi, DO ve COMMIT görüldüğünde başarılı sayılır.

Açılan psql oturumunda `\password fiyat_takip_api_test` ile şifre belirlenir,
`\q` ile çıkılır. Şifre mesaja veya repoya yazılmaz; mevcut
`%APPDATA%\postgresql\pgpass.conf` dosyasına kullanıcı tarafından eklenir:

```text
localhost:5432:fiyat_takip_test:fiyat_takip_api_test:SEÇİLEN_ŞİFRE
```

Üretim rolü gerektiğinde aynı dosya `-d fiyat_takip` ile kullanıcı tarafından
çalıştırılır; oturumda `\password fiyat_takip_api`, pgpass'ta
`localhost:5432:fiyat_takip:fiyat_takip_api:SEÇİLEN_ŞİFRE` kullanılır. Asistan
gerçek DB'ye rol/izin/fiyat yazmaz. Bu işlem mevcut `fiyat_takip` yazıcı rolünü,
tur kilitlerini, tabloları ve zamanlayıcıları değiştirmez.

Şifresiz adresler; `setx` yeni terminal/süreç için, `$env:` mevcut terminal için:

```powershell
setx TEST_API_DATABASE_URL "postgresql://fiyat_takip_api_test@localhost:5432/fiyat_takip_test"
$env:TEST_API_DATABASE_URL = "postgresql://fiyat_takip_api_test@localhost:5432/fiyat_takip_test"
```

Gerçek API ayrı `API_DATABASE_URL` değeriyle çalışır:
`postgresql://fiyat_takip_api@localhost:5432/fiyat_takip`. `DATABASE_URL`'e
dönüş yoktur.

### Satıcı ve iş kuyruğu rolü (`006_seller_and_jobs.sql`)

`006_seller_and_jobs.sql` beş yeni tablo ekler: `seller_listings`,
`scrape_jobs`, `idempotency_keys`, `price_recommendations` ve `seller_alerts`
(parasal alanlar TRY kuruş tam sayı `integer`, oranlar `numeric(5,4)`, zamanlar
UTC `timestamptz` + `isfinite`). `fiyat_takip_api` rolü bu beş tabloya erişemez.

`scripts/satici_rolu.sql` yönetici hesabıyla çalışır; `fiyat_takip` DB'sinde
`fiyat_takip_seller`, `_test` DB'sinde `fiyat_takip_seller_test` rolünü kurar.
İzin sınırı: mevcut 8 piyasa/sistem nesnesinde yalnız `SELECT`;
`seller_listings`, `scrape_jobs`, `price_recommendations` ve `seller_alerts`
tablolarında `SELECT, INSERT, UPDATE` (hard `DELETE` yok); `idempotency_keys`
tablosunda `SELECT, INSERT, UPDATE, DELETE`; üç kimlik sekansında `USAGE,
SELECT`. Şema/tablo oluşturma, `TRUNCATE` ve piyasa tablolarına yazma yasaktır.
Adresler `SELLER_DATABASE_URL` ve `TEST_SELLER_DATABASE_URL` ortam
değişkenlerindedir (parola yalnız `%APPDATA%\postgresql\pgpass.conf` içindedir).

### Test ortamı ve sınırı

Tam testler `dev,web,ml` kurulumu, `TEST_DATABASE_URL`, rol testleri için
`TEST_API_DATABASE_URL` ve satıcı rolü testleri için `TEST_SELLER_DATABASE_URL`
ister. Bağlantılar aynı `_test` DB olmalı; okuma bağlantısı
`fiyat_takip_api_test`, satıcı bağlantısı `fiyat_takip_seller_test` olmalı. `db` test başında
şemayı boşalttığı için `api_db`, mevcut test rolüne yeni şemanın SELECT
izinlerini yeniden verir; yönetici rolü veya şifre oluşturmaz. Üretim adresleri
her testte ortamdan silinir. API adresi yoksa rol testleri yerelde atlanır;
CI'da başarısız olur. CI kendi geçici sunucusunda test hesabını kurar.
Bağlanamayan bir test adresi (`psycopg.OperationalError`) aynı pytest
oturumu boyunca önbelleğe alınır; sonraki testler zaman aşımı beklemeden
anında aynı hatayla `ERROR` verir (atlanmaz, CI davranışı değişmez).

Gerçek HTTPX ağ transport'ları otomatik testlerde kapalıdır;
MockTransport/ASGI/TestClient süreç içinde çalışır. Yerel API'ye gerçek ağ
isteği de otomatik testte engellenir. Bu, uygulamanın dış adrese gitmeme
kuralıyla aynı kontrol değildir; istemcinin sabit hedef sınırı
ayrıca sınanır.

Starlette test istemcisinin HTTPX kullanımı ve AnyIO `BlockingPortal` takma
adı için verdiği iki uyarı, pytest ayarlarında tam ileti, uyarı sınıfı ve
çağıran modülle eşleştirilir. Diğer uyarılar test çıktısında görünür.

ML testlerinde yıllık yapay fiyat serisi her kalibrasyon diliminde beşli
bölmeye yetecek kadar olumlu ve olumsuz örnek içerir. Bölme, deney, model
ve gölge kaydı oturumda ilk ihtiyaçta bir kez hazırlanır. Dosya bozulmasını
sınayan testler geçici kopyalara yazar. Teslim testleri kendi ortak örneğini
Docker kabulünde kullanılan varsayılan tekrar sayısıyla üretir.

## Salt okunur veritabanı okumaları

`app/database/read.py` yalnız hazır Psycopg bağlantısıyla çalışır; ortam
adresi seçmez, bağlantı açmaz/kapatmaz. Ürün için mevcut değiştirilemez
`Product` sözleşmesi kullanılır; tur, sayfa sonucu ve geçmişler aynı modüldeki
`frozen` veri sınıfları ve tuple'larla döner; HTTP/JSON cevabına API katmanı çevirir.

| İşlev | Sonuç |
|---|---|
| `list_products(conn)` | Etkin ürünler, artan ürün kimliğiyle `tuple[Product, ...]` |
| `read_run_status(conn)` | Kayıtlı running ve en yüksek kimlikli global completed tur; olmayan alan `None` |
| `read_product(conn, product_key, history_days=30, cimri_days=366)` | `ProductSnapshot`: ürün, güncel tur, sayfa sonuçları, en ucuz/son başarılı teklif, kendi ve ayrı Cimri geçmişi; bilinmeyen ürün `None` |

Pasif ürün doğrudan anahtarıyla okunabilir; etkinlik bilgisi korunur ve ürün
listesine eklenmez. Sorgular parametrelidir.

### İşlem ve hata sözleşmesi

Her giriş bağlantının işlemsiz olmasını ister. Açık işlem `ValueError` ile
reddedilir; çağıranın işlemi sonlandırılmaz. Kapalı bağlantı
`psycopg.InterfaceError` üretir. Kendi işleminde REPEATABLE READ, READ ONLY,
5 saniyelik `statement_timeout` ve UTC kurulur; işlem bitince bağlantının
önceki ayarları geri gelir. Sorgu hatası yükselir ve okuma işlemi geri alınır;
boş veri gibi gösterilmez. Başarılı veya SQL hatalı okumadan sonra açık
bağlantı yeniden kullanılabilir.

Tek işlem bütün ürün cevabını aynı veritabanı görüntüsünden kurar;
eşzamanlı tamamlanan tur veya katalog değişikliği cevabın ortasında görünmez.
Toplama kilidi alınmaz, migration/katalog eşitleme/tur kapatma çağrılmaz.
İşlem yönetiminin dayanağı
[PostgreSQL yalıtımı](https://www.postgresql.org/docs/17/transaction-iso.html)
ve [Psycopg işlemleridir](https://www.psycopg.org/psycopg3/docs/basic/transactions.html).

### Güncel sonuç ve geçmişlerin anlamı

- Güncel tur, ürünün kendisini içeren en yüksek `run_id` değerli completed
  turdur. Başka ürünün daha yeni sınırlı turu sonucu gizlemez;
  running/interrupted turlar elenir.
- O turdaki bütün planlanan sayfalar okunur. Mevcut katalogdaki pasif
  sayfa/platform geçmiş sonucu elemez. En ucuz teklif ve eşit fiyatta küçük
  sayfa kimliği seçimi `product_run_prices` görünümünden gelir.
- `state`: fiyat varsa `offer`; bütün sayfalar sold_out ise `sold_out`;
  fiyat yokken hata/sonuçsuz sayfa varsa `unverified`; ürünün tamamlanmış turu
  yoksa `no_history`. `partial`, cevaplanan sayfalar planlananlardan azsa
  doğrudur. Hata ve henüz cevaplanmamış sayılar ayrı tutulur.
- `last_successful_offer` ayrı bilgidir; güncel fiyatın yerine geçirilmez.
  `best_checked_at` seçilen teklif zamanı, `last_checked_at` turun ürüne ait
  son kontrol zamanıdır.
- Fiyat/satıcı/stok kayıtlı sonuçtan; URL/renk/etkinlik mevcut katalogdan
  gelir. Geçmiş URL veya renk varmış gibi sunulmaz.
- Kendi `history` aralığı, son completed ürün turunun başlangıcı eksi
  `history_days` ile bu başlangıç arasındadır; iki sınır dahildir.
  Cimri aralığı ürünün son kayıtlı günü dahil `cimri_days` takvim günüdür.
  Bugünün tarihi esas alınmaz. Parametreler 1–366 tam sayı olmalıdır;
  bool, metin ve kesirli sayılar kabul edilmez.
- Fiyatsız turlar/günler `None` kalır; boş gün eklenmez ve seriler birleşmez.
  Kuruşlar tam sayı, zamanlar UTC, Cimri günü `date`'tir. Görünen aralığın
  dışındaki önceki tur karşılaştırması korunur. `all_history` bütün
  tamamlanmış ürün turu özetlerini ve planlanan sayfa kimliklerini istatistik
  hesabı için tutar; okuma katmanı dip/zirve/değişkenlik hesaplamaz.

## Fiyat istatistikleri

`app/price_statistics.py → calculate_statistics(snapshot)`, `read_product`
okumasının `ProductSnapshot` sonucunu alır ve değiştirilemez `ProductStatistics` döndürür.
Veritabanı, ağ, dosya veya bugünün saati kullanılmaz; giriş değiştirilmez.

### Kapsam dönemi ve sonuç alanları

`all_history` içindeki son completed ürün turundan geriye gidilir.
`answered_pages == planned_pages` olan ve planlanan sayfa kümesi aynı kalan
turlar alınır; ilk eksik cevap veya farklı küme döneme katılmadan yürüyüşü
keser. Kümenin sırası önemli değildir. Son tur eksikse eski döneme dönüş yok;
bütün göstergeler `None` döner. Tükendi geçerli cevaptır; bütün sayfaları
Tükendi olan tur dönemde kalır. Zaman boşluğu dönemi tek başına kesmez.

Bu şart, görünümün cevap veren sayfa kümesi karşılaştırmasından daha
sıkıdır. Örneğin aynı sayfalar iki turda hata alsa da görünüm karşılaştırmayı
kabul edebilir; istatistikler eksik cevaplı turu kabul etmez.
`comparable_with_previous` ve mevcut tur karşılaştırma davranışı değişmez.

`ProductStatistics` kaynak tur kimliği, kapsam başlangıç/bitişi, tur sayısı,
planlanan sayfa kimlikleri ve üç gösterge taşır:

| Gösterge | Hesap |
|---|---|
| `low_30d` | Kapsam süresi en az 30 günse son 30 gündeki geçerli fiyat minimumu, tam sayı kuruş |
| `high_in_scope` | Bütün mevcut kapsam döneminin geçerli fiyat maksimumu, tam sayı kuruş; 30 gün şartı yok |
| `volatility_30d` | Son 30 gündeki geçerli ardışık fiyat değişimlerinin örnek standart sapması × 100, ondalıklı sayı |

Her göstergede `value`, `reasons`, `period_started_at`, `period_ended_at` ve
`observations` vardır. Dip/zirvede gözlem sayısı dönemindeki fiyatlı tur
sayısıdır; değişkenlikte kabul edilen geçişlerin uçlarındaki farklı tur
sayısıdır. Değişkenlik ayrıca `transitions` ve `days` taşır.
Son tur eksik veya geçmiş yoksa kullanılan dönem yoktur; dönem alanları
`None`, kullanılan tur/gözlem sayıları sıfırdır.

30 günlük pencere son ürün turunun başlangıcından geriye açılır; tur
başlangıçlarına göre iki sınır dahil olur. Göstergenin dönem başlangıcı,
kapsam başlangıcı ile pencere başlangıcından daha yeni olanıdır.
Grafik için `history_days` veya Cimri için `cimri_days` seçimi hesabı
değiştirmez; hesap `all_history` kullanır. Cimri serisi katılmaz.

### Değişkenlik ve yeterlilik

Getiri `log(yeni/eski)`'dir. Yalnız kapsam içindeki ardışık iki turun da
30 günlük pencerede olması, fiyatlarının ve gerçek `best_checked_at`
zamanlarının bulunması yeterli geçiş adayıdır. Kontrol zamanları arasındaki
fark pozitif ve en çok 18 saat olmalıdır; **tam 18 saat kabul edilir**,
yuvarlanmış `hours_since_previous` kullanılmaz.
Fiyatsız/uzun boşluklu tur üzerinden fiyatlar birleştirilmez.

En az 14 geçerli geçiş ve 7 farklı İstanbul takvim günü gerekir.
Günler yalnız kabul edilen geçişlerin iki ucunun gerçek kontrol zamanından,
`ZoneInfo("Europe/Istanbul")` ile sayılır. Bu iki zaman/gün kuralı 9 Ekim
2026'da kullanıcıyla kararlaştırıldı. Bu eşikler proje kararıdır; evrensel istatistiksel yeterlilik iddiası değildir.

Hesap [`statistics.stdev`](https://docs.python.org/3.13/library/statistics.html#statistics.stdev)
ile örnek standart sapmasını kullanır (varyansta bölen `n−1`).
[`ZoneInfo`](https://docs.python.org/3.13/library/zoneinfo.html)
mevcut `tzdata` bağımlılığıyla Windows'ta da çalışır.
Sonuç yuvarlanmaz, yıllıklaştırılmaz. Yeterli veriyle `0.0` gerçek sonuçtur;
bu, bütün fiyatların aynı olması kadar bütün oransal değişimlerin aynı olması
durumunda da görülebilir. Bir indirim olasılığı veya fiyat değişim yüzdesi değildir.

| Gerekçe | Anlamı |
|---|---|
| `no_history` | Kendi tamamlanmış ürün turu yok |
| `incomplete_scope` | Son ürün turunda bütün planlanan sayfalar cevaplanmadı |
| `insufficient_period` | Dibe uygun mevcut kapsam dönemi 30 güne ulaşmadı |
| `no_prices` | İlgili dönemde kayıtlı geçerli fiyat yok |
| `insufficient_transitions` | Değişkenlik için 14 geçerli geçiş yok |
| `insufficient_days` | Geçerli geçişlerin uçları 7 İstanbul gününü kapsamıyor |

Geçmiş yokluğu/eksik son turda ilgili tek kapsam gerekçesi döner. Kullanılabilir
dönemde birden fazla yeterlilik şartı eksikse ilgili gerekçeler birlikte
`tuple` içinde döner; başarılı göstergede bu liste boştur.
Yetersiz değer `None` kalır; fiyatlar doldurulmaz.

## Salt okunur FastAPI

`create_app()` salt okunur okumaları ve fiyat istatistiklerini yerel HTTP
adreslerinden sunar. Modül içe aktarılırken veya fabrika çağrılırken bağlantı
açılmaz; havuz FastAPI lifespan başlangıcında açılır, kapanışta bırakılır.
Sorgulu adresler normal `def` işlevleriyle çalışır.
[FastAPI yaşam döngüsü](https://fastapi.tiangolo.com/advanced/events/)
ve [eşzamanlı işlevler](https://fastapi.tiangolo.com/async/#path-operation-functions).

### Ayar, havuz ve hazır olma

Yalnız `API_DATABASE_URL` okunur; `DATABASE_URL`'e dönüş yoktur. Kullanıcı ve
veritabanı açıkça belirtilmelidir. Eksik/ayrıştırılamayan ayar bağlantı
adresini göstermeyen Türkçe başlangıç hatası verir. Şifre pgpass'ta kalır.

Havuz min 1/max 4 bağlantı; edinme sınırı 3 sn, yeni bağlantı zaman aşımı
3 sn'dir. Bağlantılar autocommit ve varsayılan READ ONLY çalışır; oturum
UTC, sorgu sınırı 5 sn, search_path `pg_catalog,public` olur.
Bozuk boşta bağlantı ödünç verilmeden denetlenir ve elenir.

Kullanıcının kararıyla başlangıç veritabanını beklemez: geçici kesintide API
açık kalır ve 503 verir. Psycopg havuzunun tekrar denemeleri ve sonraki
isteklerin bağlantı edinmesiyle düzelme sonrası aynı uygulama yeniden
okuyabilir. Bağlantı bilgisi/hazırlık hatası veriyi boş başarılı cevap gibi
göstermez. [Psycopg havuzu](https://www.psycopg.org/psycopg3/docs/advanced/pool.html)

Her veri isteğinde ayrı kısa REPEATABLE READ, READ ONLY işlemle:

- Gerçek veritabanı ve current/session kullanıcıları denetlenir. `fiyat_takip`
  için `fiyat_takip_api`, `_test` için `fiyat_takip_api_test` kabul edilir.
- Ayrıcalıklı rol, üyelik, nesne sahipliği, kalıcı nesne oluşturma veya
  public nesnelerinde tablo/sütun yazma izni reddedilir. Sekiz gerekli
  tablo/görünümün varlığı ve SELECT izinleri denetlenir.
- Mevcut `pending` migration denetimi kullanılır: eksik, bilinmeyen veya
  ad/parmak izi uyuşmazlıklı migration şemayı hazır olmaktan çıkarır.

Hazırlık işlemi kapanınca okuma işlevi (`read_product`) kendi tutarlı salt okunur
işlemini açar; dış işlemle sarılmaz. Başarı veya hata sonrası bağlantı
havuza geri verilir. API migration/rol kurulumu, katalog eşitleme veya
toplama/keşif başlatmaz; tarama/tur kilidi almaz.

### Adresler ve cevaplar

| GET adresi | Cevap |
|---|---|
| `/livez` | Veritabanına gitmeden süreç canlılığı: `{"alive": true}` |
| `/health` | Hazırsa `{"ready": true}`; DB/yetki/şema hazır değilse 503 |
| `/api/v1/status` | `running` ve son global `completed`; olmayan alan `null` |
| `/api/v1/products` | Kimlik sırasıyla etkin ürün dizisi |
| `/api/v1/products/summary` | Etkin ürünlerin tek sorguda güncel fiyat, karşılaştırılabilir fark, 30g tam kapsamlı dip ve durum özeti; isteğe bağlı arama/filtre/sıralama/sayfalama, `total_count` ve `filtered_count` |
| `/api/v1/overview` | Ana sayfa özeti: durum sayıları (`stale` dahil), marka dağılımı, en ucuz teklif platformu liderliği, en çok düşen 5 ve 30g dibe en yakın 5 ürün, son tur (çalışan tur dahil); tek salt okunur işlem |
| `/api/v1/compare` | `keys` ile 2–4 farklı ürünün istenen sırayla ürün cevabı; tek salt okunur işlem; bilinmeyen ürün 404 (mesajda anahtar) |
| `/api/v1/delivery` | Veritabanına gitmeden teslim kaydı: `mode` (`local`/`delivery`), `verified`, veritabanı adı, aktarım/hazırlama zamanı, kod commit'i ve paket SHA-256'sının ilk 12 karakteri; kayıt okunamazsa `verified=false` (503 değil), dosya yolu ve kod parmak izi verilmez |
| `/api/v1/metrics` | Veritabanına gitmeden bu API sürecinin bellek içi ölçümleri: açılış zamanı, toplam istek, `2xx`/`3xx`/`4xx`/`5xx`, ETag'li cevaplar, `304` sayısı/oranı ve uç şablonu + yöntem bazında istek sayısı ile son 500 isteğin ortalama/`p95` süresi (ms); ETag almaz, `no-store` |
| `/api/v1/runs` | Son `limit` (1–100, varsayılan 20) turun sayfa sonuç özetleri ve hata kodu dağılımı (`note` ve `error_message` hariç) |
| `/api/v1/products/{product_key}` | Ürün cevabı; pasif ürün doğrudan okunabilir, bilinmeyen ürün 404 |
| `/api/v1/products/{product_key}/prediction` | Ayrı kayıtlı tahmin cevabı; bilinmeyen ürün 404, doğrulanamayan dosya 503 |
| `/api/v1/products/{product_key}/shadow-preview` | Resmî gösterim kapalıyken web ön izlemesi için ürünün kayıtlı son gölge tahmini; bilinmeyen ürün 404, doğrulanamayan dosya 503 |

Ürün parametreleri `history_days=30` ve `cimri_days=366`; ikisi de 1–366.

Genel bakış ve karşılaştırma uçları birden çok okumayı tek
`REPEATABLE READ READ ONLY` işlemde yapar: okuma sırasında bir tur kapansa
bile cevabın bütün parçaları aynı veri anını gösterir. Genel bakışta
`top_drops` yalnız önceki turla karşılaştırılabilir ve yüzdesi negatif
ürünleri, `near_low` yalnız fiyatı ve 30g dibi olan ürünleri en çok 5'er
alır; sıralama özet ucundaki `drop_pct`/`near_low_30d` kuralıdır. Marka
listesi ürün sayısına göre azalan, eşitlikte ada göre; platform liderliği
yalnız teklifli ürünleri sayar. Karşılaştırmada `keys` virgülle ayrılır,
boşluk/tekrar/biçim hatası bağlantı alınmadan 422 verir; parametreler
`history_days=30`, `cimri_days=90` (1–366) ve bütün ürünlerin
`generated_at` değeri aynıdır.

#### Satıcı portföyü ve iş uçları

Bu uçlar `006` tablolarına ayrı havuzla, yalnız `fiyat_takip_seller` rolüyle
(`SELLER_DATABASE_URL`) yazar; her istekte rolün izin sınırı ve şema
doğrulanır. Adres tanımlı değilse (ör. Docker teslim kopyası) 503
`seller_store_disabled` döner, diğer uçlar etkilenmez. Kod:
`app/api/routers/portfolio.py`, `app/api/routers/jobs.py`,
`app/database/seller_store.py`.

| Yöntem ve adres | Davranış |
|---|---|
| `GET /api/v1/seller/listings`, `GET .../{id}` | Silinmemiş portföy kayıtları; tek kayıt |
| `POST /api/v1/seller/listings` | 201 + `Location`. Verilmeyen kargo/hizmet bedeli platform tarifesinden dolar. Zaten portföydeyse 409 `listing_exists` |
| `PATCH /api/v1/seller/listings/{id}` | Yalnız gönderilen alanlar değişir. `null` yalnız `platform`, `cost_inc_vat_kurus` ve `commission_rate_override` için geçerlidir |
| `DELETE /api/v1/seller/listings/{id}` | 204; kayıt gizlenir (soft delete), açık uyarıları kapanır, telefon yeniden eklenebilir |
| `GET /api/v1/seller/alerts` | `status` (`open` varsayılan) ve `limit`; uyarıları [worker üretir](#portföy-uyarıları) |
| `PATCH /api/v1/seller/alerts/{id}` | `{"status": "dismissed"}`; yinelenen kapatma zararsız |
| `POST /api/v1/seller/onboarding-jobs` | 202 + `Location` + `Retry-After: 3`; işi yalnız kuyruğa yazar |
| `GET /api/v1/jobs`, `GET /api/v1/jobs/{id}` | Son işler (`status`, `limit`) ve tek iş |
| `POST /api/v1/jobs/{id}/cancel` | Bekleyen iş hemen iptal olur; çalışan işte `cancel_requested` true olur. Bitmiş iş 409 `job_finished` |

- Sürüm: `PATCH`/`DELETE`, kaydın `version` değerini `If-Match: "<version>"`
  olarak ister. Başlık yoksa 428 `precondition_required`, kayıt bu arada
  değiştiyse 412 `version_conflict`; hiçbir şey yazılmaz. `GET` cevabındaki
  zayıf `ETag` yalnız `304` içindir, `If-Match` değeri değildir.
- Tarife, fiyat önerisiyle aynı kuralla doğrulanır; başabaşı hesaplanamayan
  komisyon + marj toplamı 422 alır. Oranlar en çok 4 ondalık basamaktır.
- `Idempotency-Key` (8–128 karakter; harf, rakam, `_`, `-`) zorunludur ve
  24 saat geçerlidir: aynı anahtar aynı işi döndürür, farklı içerikle 409
  `idempotency_key_reused` verir. Hata dönen istek anahtarı tüketmez.
- Aynı marka + model + kapasitenin aktif işi varsa yeni iş açılmaz, o iş
  `created: false` ile döner. Telefon katalogda etkinse 409
  `product_already_tracked`, kapatılmışsa (`active: false`) 409
  `product_inactive`; kapatılmış telefon otomatik açılmaz. Önceki iş iptal
  ediliyorsa 409 `job_cancelling`.
- `Host`/`Origin` kuralını [ağ geçidi](#api-iletimi) gibi API de uygular (403).
- İşleri [worker](#kuyruk-işleri-worker-süreci) çalıştırır; worker kapalıyken işler
  `queued` kalır. `GET /api/v1/jobs` cevabındaki `result` ve `error` onun
  yazdığı sonuçtur.

#### Ürün özeti parametreleri ve ortak kurallar

Özet ucunun parametreleri isteğe bağlıdır; hiçbiri verilmezse bütün etkin
ürünler katalog (`product_id`) sırasıyla döner:

- `q` (1–64 karakter): marka, model ve kapasitede (`128 GB`, `128gb`,
  1024'ün katlarında `1 TB`) arar; boşlukla ayrılan her kelime bulunmalıdır.
  Büyük/küçük harf, Türkçe I/İ/ı ve aksanlar (ş/s, ü/u…) eşit sayılır.
- `brand` (tam ad, aynı harf eşitlemesiyle), `storage_gb` (1–65536),
  `state` (`offer`/`sold_out`/`unverified`/`no_history`), `platform`
  (en ucuz teklifin platform anahtarı), `min_price`/`max_price` (kuruş,
  sınırlar dahil; fiyatı olmayan ürün dışlanır; `min_price > max_price` 422).
- `sort`: `price_asc`, `price_desc`, `drop_pct` (yalnız önceki turla
  karşılaştırılabilir değişim, en çok düşen önce), `near_low_30d`
  (en ucuz fiyat / 30g dip oranı küçükten), `name` (marka, model,
  kapasite). Değeri olmayan ürün sona gider; eşitlikte `product_id`.
- `limit` (1–100; verilmezse tümü) ve `offset` (0–10000) filtre ve
  sıralamadan sonra uygulanır. `total_count` bütün etkin ürünleri,
  `filtered_count` sayfalamadan önce filtreden geçenleri sayar.

Süzme ve sıralama, mevcut tek özet sorgusunun sonucu üzerinde Python'da
yapılır; kullanıcı girdisinden SQL metni üretilmez. Ürün sayısı binler
düzeyine çıkarsa sorguya taşınması gerekir. Geçersiz parametre, havuzdan
bağlantı alınmadan `422 invalid_request` verir.
Okuma katmanının son kayıtlı veriden açtığı, sınırları dahil aralıklar korunur.
Adresler/cevap modelleri `/docs` ve `/openapi.json` üzerinden belgelenir.
Bütün cevaplar `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
`Referrer-Policy: no-referrer` ve `X-Request-ID` başlıklarını taşır.
Veritabanı sorgularında sunucu tarafında önbellek yoktur; her istek veritabanını okur. İstisna olarak `app/api/shadow_preview.py` içindeki değişmez (SHA-256 mühürlü) gölge kayıt dosyaları dosya imzasıyla süreç belleğinde önbelleklenir.

Koşullu GET: başarılı (`200`, JSON) `GET /api/v1/*` cevapları zayıf `ETag`
(`W/"<32 hex>"`) ve `Cache-Control: no-cache` alır. ETag, istek anına bağlı
`generated_at` ve `price_age_seconds` alanları (iç içe olanlar dahil)
çıkarılmış gövdenin sıralı JSON'unun SHA-256 özetidir; `is_stale` dahil
diğer her alan değişince ETag değişir. İstek `If-None-Match` ile aynı
değeri (`W/` öneki yok sayılır, virgüllü liste ve `*` desteklenir)
gönderirse gövdesiz `304` döner; ETag, güvenlik başlıkları ve yeni
`X-Request-ID` korunur. `304`te istemci ilk gövdeyi kullandığı için fiyat
yaşı `checked_at` ile istemci saatinden hesaplanmalıdır. Hata cevapları,
`/health`, `/livez` ve `/docs` `Cache-Control: no-store` kalır ve ETag almaz.
Streamlit istemcisi `If-None-Match` göndermez; davranışı değişmez.

İstek ölçümleri (`/api/v1/metrics`) ara katmanda, her cevap için son durum
koduyla kaydedilir; yakalanmamış hata `500` sayılır. Uç, gerçek adres yerine
şablonla (`/api/v1/products/{product_key}`), eşleşmeyen adresler tek
`(eşleşmeyen)` grubunda, bilinmeyen HTTP yöntemleri `OTHER` olarak tutulur;
IP, sorgu parametresi, ürün anahtarı ve istek kimliği saklanmaz. Süreler
her uç için son 500 istekle sınırlı halka tamponda tutulur; `p95` en yakın
sıra yöntemiyle hesaplanır. Ölçüm ucunun kendi istekleri sayılmaz. Sayaçlar
süreç belleğindedir, API yeniden başlayınca sıfırlanır; Compose API'yi tek
işçiyle çalıştırdığı için sayım tek süreçlidir.

#### OpenAPI sözleşmesi (`web/openapi.json`)

`python tools/export_openapi.py` `create_app().openapi()` şemasını
veritabanına bağlanmadan üretir ve `web/openapi.json` dosyasına UTF-8
(Türkçe harfler kaçışsız), LF ve sonda tek satır sonuyla yazar; aynı koddan
her zaman aynı baytlar çıkar. `--check` dosyayı değiştirmez: dosya yoksa
veya baytları farklıysa ne yapılacağını yazıp 1 ile çıkar, güncelse 0.
CI `test` işi ve `tests/test_export_openapi.py` bu denetimi yapar. API
şeması değiştiren her commit, yeniden üretilmiş dosyayı da içermelidir.
Şema metni FastAPI/pydantic sürümüne bağlıdır; 3 Aralık'ta yerel
pydantic 2.13.5 ile CI'ın kurduğu 2.14.4 aynı baytları üretti. İleride
sürüm farkı denetimi kırarsa dosya CI'daki sürümle yeniden üretilir.
Sunucu tarafı 500/503 hataları parola veya SQL içermeden yapılandırılmış
(`request_id`, durum, hata kodu, istisna türü) olarak loglanır.
`product_key` yolu desen (`^[a-z][a-z0-9_]*$`, en çok 128 karakter) ile
doğrulanır; geçersiz yollar DB bağlantısı almadan 422 döndürür.

Ürün cevabı `product`, `state`, `current`, `checks`, `best_offer`,
`last_successful_offer`, `history`, `cimri_history`, `statistics`,
`generated_at`, `currency`, `price_age_seconds` ve `is_stale` alanlarıdır.
Tek `read_product` çağrısının görüntüsünden hazırlanır; istatistikler aynı
görüntünün bütün iç geçmişini kullanır. `all_history` JSON'a gönderilmez.

- `checks`, `best_offer` ve `last_successful_offer` kayıtları `offer_url`
  alanını açıkça taşır; adres yoksa JSON `null` döner. `url` mevcut katalog
  adresidir; ölçüm anındaki satıcı adresinin yerine geçirilmez. Alanın
  eklenmesi nedeniyle API ve katı cevap doğrulayan yerel istemci birlikte
  güncellenip yeniden başlatılır; endpoint adresleri değişmez.
- Para alanları tam sayı TRY kuruşudur; float'a çevrilmez. Zamanlar UTC
  RFC 3339 metni, Cimri günü `YYYY-MM-DD`, tuple'lar JSON dizisidir.
  Eksikler `null`, olmayan seriler `[]` kalır; seriler birleştirilmez.
- Satıcı puanı/ölçeği ve saat aralığı JSON'da sonlu sayı olarak döner.
  Kapsam sayıları, `partial`, `unchecked_pages` ve önceki tur
  karşılaştırılabilirliği korunur; önceki teklif güncel fiyatın yerine geçmez.
- `generated_at` cevap hazırlanma zamanıdır. Güncel teklifin gerçek kontrol
  zamanıyla yaş saniye olarak hesaplanır; tam 18 saatte `is_stale=true`.
  Gelecekteki kontrol zamanı negatif yaş yerine 0 üretir; eski sayılmaz.
  Güncel teklif yoksa yaş/eski işareti `null`; son kontrol zamanı
  `current.last_checked_at` alanında kalır.
- İstatistik değer/gerekçe/dönem/gözlem/geçiş/gün sayıları istatistik hesabından aynen gelir.
  Ham `error_message` ve tur `note` dışarı verilmez; sayfanın `error_code`
  bilgisi korunur. URL/renk/etkinlik mevcut katalog kopyasıdır.

Pydantic cevap modelleri geçersiz alanı başarılı cevap olarak kabul etmez.
[FastAPI cevap modelleri](https://fastapi.tiangolo.com/tutorial/response-model/)

### Hatalar

Hata biçimi: `{"detail": {"code": "...", "message": "Türkçe açıklama"}}`.
Bağlantı adresi/şifre/SQL/ham istisna cevaba eklenmez.

| HTTP | Kod | Anlam |
|---|---|---|
| 404 | `product_not_found` / `not_found` | Ürün veya adres bulunamadı |
| 405 | `method_not_allowed` | Yazma isteği kabul edilmez |
| 422 | `invalid_request` | Gün parametreleri geçersiz |
| 503 | `pool_unavailable` | Havuzdan bağlantı edinilemedi |
| 503 | `prediction_unavailable` | Tahmin dosyaları veya kaynak görüntü doğrulanamadı |
| 503 | `database_unavailable` | DB bağlantısı/sorgusu veya zaman aşımı |
| 503 | `read_access_denied` | Okuma hesabı/izinleri uygun değil |
| 503 | `schema_not_ready` | Şema eksik/tutarsız |
| 500 | `internal_error` | Beklenmeyen kod/cevap doğrulama hatası |

### Kayıtlı tahmin cevabı

`GET /api/v1/products/{product_key}/prediction` sorgu parametresi istemez.
Ürün kimliği kısa bir salt okunur DB işlemiyle kontrol edilir; bağlantı
bırakıldıktan sonra dosyalar okunur. Mevcut fiyat cevabı değişmez.

| `state` | `reasons` | `forecast` |
|---|---|---|
| `closed` | `display_closed` veya `display_not_approved` | `null` |
| `unavailable` | `expected_daily_record_missing` | `null` |
| `insufficient_data` | Mevcut üç gölge yeterlilik gerekçesi | `null` |
| `available` | Boş dizi | Tahmin nesnesi |

Her cevapta UTC `generated_at` bulunur. Tahmin nesnesi `probability` (0–1),
`model_name`, `anchor_day`, `anchor_at`, `reference_price_kurus`,
`target_start`, `target_end`, `recorded_at` ve `listing_count` taşır.
Para tam sayı TRY kuruşudur; dönem başlangıç gününden sonraki 1–7. günlerdir.
Zamanlar UTC'dir; güncellik İstanbul takvimine göre yalnız dünün kaydıdır.
11:00 işi bitmeden `unavailable` dönebilir; eski güne geri dönüş yapılmaz.

Yalnız tamamlanmış resmi klasörler kullanılır; dosya hash'leri, ön kayıtlı
model, başlangıç ayarı, zamanlar ve ürün-gün tekilliği kontrol edilir.
Yarım klasörler atlanır. Başlangıç fiyatı, gerçek akşam turu zamanı ve sayfa
sayısı manifest SHA'sıyla eşleşen kaynak görüntünün günlük serisinden
çıkarılır. Kayıt girdileri ve yeterlilik gerekçeleri de bu görüntüyle
karşılaştırılır; güncel DB fiyatı başlangıcın yerine geçirilmez.

Bozuk kayıt, kaynak uyuşmazlığı veya okunamayan dosya, ayrıntı sızdırmayan
`503 prediction_unavailable` üretir. Fiyat uçları çalışmayı sürdürür.
API kilit/onay dosyası yazmaz, model açmaz, pickle yüklemez, eğitim veya
olasılık üretimi çalıştırmaz; dış ağa çıkmaz. Kapalı gösterim cevabında
olasılık bulunmaz. [Gösterim onayı](ml_teknik.md#tahmin-gösterim-onayı-python--m-appml-shadow-display)
ayrıdır; Streamlit bu cevabı [tek tahmin kartında](#tek-tahmin-kartı) gösterir.

#### Gölge ön izleme cevabı (`/shadow-preview`)

`GET /api/v1/products/{product_key}/shadow-preview` (`app/api/shadow_preview.py`),
resmî `/prediction` ucunu ve 5 Ocak 2027 kesin değerlendirme kapısını
değiştirmeden, tamamlanmış resmî `tahmin_*` klasörlerindeki ürünün en son
kayıtlı gününü (`max anchor_day`) kaynak görüntüyle doğrulayıp salt okunur
döndürür. İstek sırasında `numpy`, `sklearn`, `lightgbm` veya `pickle`
yüklenmez. Tekrarlı disk okumasını önlemek için envanter, ürün ön izlemeleri
ve kaynak görüntüler `threading.Lock` korumalı süreç içi önbellekte tutulur;
anahtarlar klasör/dosya adı, `st_size` ve `st_mtime_ns` imzasını taşıdığından
dosya eklendiğinde, silindiğinde veya değiştiğinde önbellek kendiliğinden
geçersizleşir. Bozuk/hatalı durumlar önbelleğe alınmaz, gelecek tarihli kayıt
denetimi her çağrıda güncel `now` ile yapılır ve `clear_cache()` ile önbellek
elle boşaltılabilir.

| `state` | `reasons` | `forecast` |
|---|---|---|
| `preview` | Boş dizi | Ön izleme nesnesi (`probability`, `baseline_probability`, `baseline_diff` (0–1), `model_name`, `anchor_day`, `anchor_at`, `reference_price_kurus`, `target_start`, `target_end`, `recorded_at`, `listing_count`) |
| `insufficient_data` | Kayıtlı gölge yeterlilik gerekçeleri | `null` (`showable=false` iken olasılık döndürülmez) |
| `unavailable` | `shadow_record_missing` | `null` |

Bozuk kayıt veya kaynak görüntü uyuşmazlığında `503 prediction_unavailable`
döner. React web arayüzü (`web/src/features/product/PredictionCard.tsx`)
yalnız resmî `/prediction` durumu `closed` iken bu ucu çağırır; `available`
iken ek istek atmaz. `preview` durumunda **"Gölge Mod · Ön İzleme"** rozeti
ve 5 Ocak 2027 notuyla olasılık ve `R0` farkı (`×100` puan/yüzde) gösterilir;
`insufficient_data` durumunda olasılık gizlenip gerekçe yazılır; `unavailable`
veya istek hatasında kapalı karta güvenli düşüş yapılır. Yedek Streamlit
ekranı bu ucu kullanmaz.

### Yerel başlatma

Ayrı bir API terminalinde:

```powershell
$env:API_DATABASE_URL = "postgresql://fiyat_takip_api@localhost:5432/fiyat_takip"
.venv\Scripts\python.exe -m uvicorn app.api.main:create_app --factory --host 127.0.0.1 --port 8000 --workers 1
```

Tek çalışan süreç ve yalnız yerel adres kullanılır; API için zamanlayıcı
görevi yoktur.

## Kuyruk işleri: worker süreci

`python -m app.worker`, `scrape_jobs` kuyruğundaki işleri tek tek çalıştıran
ayrı süreçtir. API işi yalnız kuyruğa yazar; siteye worker'ın açtığı mevcut
`app.discovery` ve `app.collection` komutları gider. Kod: `app/worker/`.

Başlatma (sitelere istek atar, kullanıcı çalıştırır):

```powershell
# Kuyruğu sürekli izle (Ctrl+C ile durur, yarım iş kuyruğa döner)
.venv\Scripts\python.exe -m app.worker

# En çok bir iş çalıştırıp çık
.venv\Scripts\python.exe -m app.worker --once
```

`SELLER_DATABASE_URL` (kuyruk; satıcı rolü) ve `DATABASE_URL` (turun yazması)
gerekir; ikisi aynı veritabanını göstermezse worker başlamaz. `--once` çıkış
kodları: 0 iş başarılı ya da kuyruk boş; 2 iş başarısız, ertelendi veya iptal
edildi; 1 başlatılamadı ya da veritabanı hatası; 3 başka worker çalışıyor veya
zamanlanmış iş bekleniyor; 130 Ctrl+C.

Günlük kullanımda worker'ı [yerel web betiği](#başlatma) `--supervised` ile açar:
çıktı `LOG_DIR/worker.log` dosyasına eklenir, standart girdi kapanınca worker
Ctrl+C almış gibi durur (süren iş kuyruğa döner, çıkış 130). Betik penceresi
`Enter` ile de `X` ile de kapansa bu girdi kapanır.

### Telefon ekleme adımları

1. **Hedef:** `config/discovery.json` içinde aynı marka + model varsa o hedef
   kullanılır; hedefte ağ yazmıyorsa seçilen ağ dikkate alınmaz. Yoksa istenen
   depolamayla sınırlı (`storages_gb`) yeni hedef hazırlanır. Var olan hedefin
   sınırı istenen depolamayı kapsamıyorsa genişletilir; sınırsız hedef değişmez.
   Telefon katalogdaysa 2. ve 3. adım atlanır; yarıda kalan iş de böylece
   kaldığı yerden sürer. Kapatılmış telefon aranmaz, iş `product_inactive` ile
   biter.
2. **Arama (önizleme):** `app.discovery --dry-run --target=… --report=…`. Yeni
   ya da genişletilen hedef ayarın geçici kopyasında denenir, hiçbir şey
   yazılmaz. Kimlik kuralları haftalık keşifle aynıdır.
3. **Kayıt:** İstenen kapasite bulunduysa yeni hedef ya da genişleyen sınır asıl
   ayara, ardından aynı rapor `--apply-report` ile kataloğa tek tarama kilidi
   altında yazılır. Sınır dosyanın güncel hâlinden genişletilir; hedefin kendisi
   arama sırasında değiştiyse yazılmaz ve iş yeniden denenir. İki yazmanın
   arasında kesilen işi sonraki deneme aynı hedefle tamamlar. Bulunamayan ya da
   belirsiz ad katalogda ve ayarda iz bırakmaz.
4. **Fiyat:** `app.collection --prefix=<product_key>` yalnız o telefonun
   sayfalarını okur ve veritabanını katalogla eşitler. Tur `manual` kaydedilir;
   ML serisine girmez.

Sınırlı hedefte yalnız istenen kapasite yeni ürün olur; aramada görülen diğer
kapasiteler raporda kalır, haftalık keşif de onları eklemez. Sınırsız hedefte
bulunan bütün kapasiteler eklenir ve diğerlerinin fiyatı sonraki turda okunur.
İki durumda da katalogdaki ürünlerin yeni sayfaları eklenir. `config/`
değişikliği otomatik commit edilmez. `refresh_product` işi yalnız 4. adımı
yapar; onu kuyruğa yazan uç henüz yoktur.

Yanlış telefonun eklenmesini önleyen ek kurallar (`app/discovery/targets.py`):

- Model adındaki `+`, `Plus` yazılır. Kimlik kuralı aranan addaki `+` işaretini
  görmez ve "S25+" için düz S25 sayfalarını kabul ederdi.
- Takip edilen bir telefonla aynı sayfaları sahiplenecek ad (`S25`, `iPhone15`)
  `similar_phone` ile reddedilir.
- Ağ seçilmediyse ve bir sayfanın başlığı "5G" yazarken bir başkası yalnız 4G
  gösteriyorsa iş `network_required` ile durur. "Mobil Bağlantı Hızı" alanı 5G
  kanıtı sayılmaz: kayıtlı haftalık raporlarda S25 Ultra ve S23 FE sayfalarının
  çoğu "4.5G" yazıyordu (22 Aralık).
- Bütün başlıklar "5G" yazıyorsa yeni hedefe `network: "5G"`, bütün sayfalar 4G
  gösteriyorsa `exclude_terms: ["5G"]` eklenir; haftalık keşif sonradan diğer
  sürümü almaz.

### Portföy uyarıları

Worker açıkken, yeni bir tur bittiğinde veya portföy değiştiğinde kayıtları
simülatörle aynı hesaptan geçirir (`app/worker/alerts.py`) ve `seller_alerts`
tablosunu eşitler. Siteye istek atmaz, tarama kilidi almaz; tur saatlerine
yakınken de çalışır. Worker ilk açılışta bir kez denetler; `--once` denetlemez.

| `alert_type` | Önem | Açılma koşulu |
|---|---|---|
| `price_war_below_floor` | `critical` | En ucuz temiz rakip nakit tabanın altında (maliyet girilmişse) |
| `target_below_floor` | `critical` | Hedef fiyat nakit tabanın altında (maliyet girilmişse) |
| `competitor_below_target` | `warning` | En ucuz temiz rakip hedefin en az %3 altında; fark %2'nin altına inince kapanır |
| `high_scarcity` | `info` | Kıtlık oranı en az %70 |

- Rakip, kaydın platformundaki (seçilmemişse bütün platformlardaki) aykırı
  olmayan en ucuz tekliftir.
- **Tek uyarı:** durum sürerken kayıt ve tür başına tek uyarı olur, yalnız
  tutarları güncellenir. Durum bitince `resolved` olur.
- **Elle kapatma:** `dismissed` uyarı, durum bitip yeniden başlamadan açılmaz.
  Durum bitince o da `resolved` olur.
- **Eski fiyat:** son tamamlanan tur 18 saat veya daha eskiyse piyasaya bağlı üç
  uyarıya dokunulmaz; yalnız `target_below_floor` denetlenir.
- **Okunamayan sayfa:** uyarıyı doğuran sayfa son turda okunamadıysa uyarı
  kapanmaz. Son 30 günde en ucuz sayfanın sonraki turda okunamama oranı %2,2'dir
  (22 Aralık); bu kural olmasa uyarılar boşuna kapanıp açılırdı.
- Takipten çıkan telefonun uyarısı değişmez. Portföyden silinen kaydın açık
  uyarıları silme anında kapanır.
- Denetim hatası telefon ekleme işlerini durdurmaz; 5 dk sonra yeniden denenir.

%3 eşiği ölçümle seçildi (51 telefon, 28 Eylül–22 Aralık, dengeli hedef, 7 gün):
kayıtların %2'de %38'i, %3'te %28'i, %5'te %14'ü en az bir uyarı alıyordu. Düşüş
riski uyarısı yoktur; 5 Ocak 2027 değerlendirmesinden sonra ele alınır.

### Zamanlanmış işleri koruma

Tur, tarama kilidi doluyken başlarsa hiç yapılmaz (çıkış 3) ve o akşamın
kaydı kaybolur. Bu yüzden worker:

- 10:00, 11:00, 22:00 ve Pazar 14:00'ten 15 dk önce başlayıp 5 dk sonrasına
  kadar yeni iş almaz. Süren işin sonraki adımı yalnız en uzun süresiyle bile
  saatten 2 dk önce bitecekse başlar (arama 14, fiyat 10, kayıt 3 dk kalana
  kadar); süren komut saatten 2 dk önce durdurulur.
- Son turun kaydı yoksa (bilgisayar kapalıydı) açılıştan, uykudan uyanıştan
  veya tur saatinden sonra en çok 20 dk bekler; kaçan tur önce yapılır.
- Kilit doluysa işi 2 dk erteler. Ertelemeler deneme hakkı harcamaz.

Saatler `app/worker/schedule.py` içindedir; `scripts/*zamanlayici_kur.ps1` ile
eşliği test edilir.

### İş durumu, iptal ve hatalar

| `stage` | Anlamı |
|---|---|
| `queued`, `waiting_schedule`, `waiting_lock`, `retrying`, `interrupted` | Kuyrukta: yeni; zamanlanmış iş, tarama kilidi veya yeniden deneme bekleniyor; worker kapatıldı |
| `starting`, `discovering`, `saving`, `collecting` | Çalışıyor; `progress_pct` komutun kendi sayacından gelir |
| `succeeded`, `failed`, `cancelled` | Bitti |

- **Sonuç:** başarılı işte `result` (`product_key`, `run_id`, `offers`,
  `sold_out`, `errors`), hatada `error` (`code`, `message`) dolar.
- **Yeniden deneme:** `discovery_failed`, `marketplace_unreachable`, `timeout`,
  `collection_failed`, `prices_unreadable`, `unexpected`, `worker_lost`; en çok
  3 deneme, aralar 2 ve 4 dk (`worker_lost` 30 sn).
- **Kesin hata:** `phone_not_found`, `capacity_not_found`, `catalog_conflict`,
  `similar_phone`, `network_required`, `network_conflict`, `target_inactive`,
  `target_key_taken`, `invalid_target`, `invalid_payload`, `product_inactive`,
  `product_not_found`, `no_active_page`.
- **İptal** arama bitene kadar her şeyi olduğu gibi bırakır. Kayıt ve fiyat
  okuması kesilmez; okuma başarılıysa iş `succeeded` olur. Okuma ertelenecek ya
  da yeniden denenecekse iş `cancelled` kapanır, telefon katalogda kalır ve
  fiyatı sonraki turda okunur.
- **Kira:** çalışan iş 60 sn'lik kirayla sahiplenilir ve 5 sn'de bir uzatılır.
  Worker ölürse iş, kira dolunca kuyruğa döner. Aynı veritabanında tek worker
  çalışır (danışma kilidi).
- **Durdurma:** komuta önce kapanma sinyali gider, 30 sn içinde kapanmazsa
  süreç ağacı öldürülür. Sinyal alan tur `interrupted` kapanır.
- **Kayıtlar:** komut çıktısı `data/logs/is_<tarih-saat>_<iş>_<adım>.log`,
  keşif raporu `data/discovery/is_<tarih-saat>_<iş>.json`.

## Yerel API istemcisi

`app/ui/api_client.py` içindeki `ApiClient`, Streamlit'in kullanacağı
eşzamanlı okuma istemcisidir. Ekran, veritabanı bağlantısı veya hesaplama
içermez. Beş GET yalnız `http://127.0.0.1:8000` adresine gider;
adres/port ortam ayarı veya genel URL isteyen işlev yoktur.

### Ortak sözleşme ve işlevler

`app/api/schemas.py` mevcut cevap modellerini bağımsız tutar.
İstatistiklerin `Reason` tipi temel sözleşmededir; hesaplar değişmedi.
API'nin `models.py` modülü kaynak görüntüsünü ortak cevaba dönüştürür.
İstemci yalnız ortak sözleşmeleri yükler; DB/havuz/istatistik/uygulama
modüllerini içe aktarmaz. Mevcut ürün JSON alanları korunur; tahmin ayrı
cevap modelidir.

| İşlev | Doğrulanmış sonuç |
|---|---|
| `get_health()` | `HealthResponse` |
| `get_prediction(product_key)` | `PredictionResponse`; tahmin isteğinde gün parametresi yoktur |
| `get_status()` | `StatusResponse`; bulunmayan turlar `None` |
| `list_products()` | Değiştirilemez `tuple[Product, ...]` |
| `get_product(product_key, history_days=30, cimri_days=366)` | `ProductResponse`; teklifler, iki ayrı geçmiş ve mevcut istatistikler |

Anahtar mevcut `Key` kuralını, günler katı 1–366 tam sayı koşulunu sağlamalı;
`bool`/ondalıklı sayı/metin gün sayılmaz. Geçersiz girdide HTTP yoktur.

JSON doğrudan baytlardan `validate_json(..., strict=True)` ile okunur.
Tarihler/tuple'lar JSON karşılıklarından uygun Python türüne dönüşür;
para tam sayı kuruş, zamanlar UTC, Cimri günleri `date` kalır.
Eksikler `None`; sıfırla doldurma, eski tekliften güncel fiyat üretme veya
istatistikleri yeniden hesaplama yoktur.
[Pydantic JSON doğrulaması](https://docs.pydantic.dev/latest/concepts/json/)

API'nin varsayılanlı alanları dahil gönderdiği bütün alanlar JSON'da
bulunmalıdır. İstemci alan tamlığını da denetler: eksik `ready`,
`currency` veya ürün `active` alanı varsayılanla doldurulup başarılı
gösterilmez. Bu kontrol API'nin nesne kurma varsayılanlarını değiştirmez.

### Hedef, zaman aşımı ve yaşam döngüsü

İstek gönderilmeden GET yöntemi, şema/host/port, beş izinli yol ve
ürün isteğinin yalnız iki gün parametresi denetlenir. Anahtar bir URL veya
başka yol oluşturamaz. Kullanıcı bilgisi/fragment, dış hedef ve tekrarlanan
sorgu parametresi reddedilir.

HTTPX `trust_env=False` ve `follow_redirects=False` kullanır; ortam
proxy'leri yok sayılır. Herhangi bir 3xx yönlendirme hata olur,
`Location` adresine ikinci istek yapılmaz.
[HTTPX ortam ayarları](https://www.python-httpx.org/environment_variables/)

Bağlanma, yazma ve HTTP bağlantı havuzu beklemesi 3 sn; okuma beklemesi
15 sn'dir. HTTPX bunları işlem aşamalarında uygular; 15 sn toplam istek
süresi garantisi değildir.
[HTTPX zaman aşımı davranışı](https://www.python-httpx.org/advanced/timeouts/)

Otomatik tekrar ve veri önbelleği yoktur. Her çağrı yeni GET yapar; hata
sonrası sonraki çağrı aynı istemciyle yeniden okuyabilir. İçe aktarmada veya
nesne kurmada ağ bağlantısı açılmaz. Cevap başarı/hatada kapatılır;
istemci `with` veya idempotent `close()` ile bırakılır. Ctrl+C aynen yükselir.
[HTTPX istemci yaşam döngüsü](https://www.python-httpx.org/advanced/clients/)

Kullanım örneği (API açıkken):

```python
from app.ui.api_client import ApiClient

with ApiClient() as client:
    products = client.list_products()
    detail = client.get_product(products[0].product_key) if products else None
```

### Hatalar

`ApiClientError`, `code`, güvenli Türkçe `message` ve varsa `status_code`
taşır. Ham gövde, sunucunun mesajı, SQL veya HTTPX istisna metni gösterilmez.
Bilinen API kodu ancak beklenen HTTP durumuyla eşleşiyorsa korunur.

| Kod | Anlam |
|---|---|
| `invalid_request` | Geçersiz anahtar/gün; yerelde reddedildiyse HTTP durumu yok |
| `invalid_target` | İzinli sabit yerel hedef/yol/sorgu koşulu sağlanmadı |
| `client_closed` | Kapatılmış istemci tekrar kullanıldı |
| `timeout` | HTTPX bağlantı/okuma/yazma/havuz beklemesi doldu |
| `connection_error` | Bağlantı/aktarım/protokol hatası |
| `redirect_rejected` | 3xx cevap; yönlendirme izlenmedi |
| `invalid_response` | 200 cevabı bozuk/eksik veya beklenmeyen başarılı HTTP durumu |
| Mevcut API kodu | Bilinen 404/405/422/500/503; güvenli yerel Türkçe karşılık |
| `http_error` | Bilinmeyen, bozuk veya durum/kodu uyuşmayan HTTP hatası |

Hata boş liste veya önceki veriye çevrilmez. Beklenmeyen programlama hatası
da bağlantı hatası gibi gizlenmez.

## Web ağ geçidi

`app/web_gateway.py`, tarayıcının tek adresle konuştuğu Starlette
uygulamasıdır. API'ye CORS izni gerekmez; geliştirmede aynı işi Vite'ın
`server.proxy` ayarı yapar. Veritabanına ve proje modüllerine bağlanmaz;
yalnız iletir ve dosya sunar.

### Başlatma

API ayrı terminalde [açıkken](#yerel-başlatma), `web` klasöründe
`npm run build` ile `dist/` üretildikten sonra:

```powershell
.venv\Scripts\python.exe -m uvicorn app.web_gateway:create_gateway --factory --host 127.0.0.1 --port 8504 --workers 1
```

Tek komutla API (`8000`) ve web ağ geçidini (`8504`) birlikte başlatıp
tarayıcıyı açmak için (masaüstü kısayolu için `-KisayolOlustur`, tarayıcıyı
açmadan başlatmak için `-NoOpen` eklenebilir):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\yerel_web.ps1
```

Betik, site hazır olunca [worker'ı](#kuyruk-işleri-worker-süreci) da başlatır.
Worker yalnız kuyrukta iş varken pazaryerlerine istek atar. Açılamazsa (ör.
`SELLER_DATABASE_URL` yok) betik bunu yazar ve site onsuz çalışır; başka bir
worker açıksa ona dokunulmaz. Site zaten açıksa betik yalnız eksik worker'ı
başlatır. `Enter` ile kapatınca API ve ağ geçidi hemen, worker işini kuyruğa
döndürünce durur; 45 saniyede durmazsa zorla kapatılır.

Adres `http://127.0.0.1:8504`'tür (8501 Streamlit, 8502 önizleme, 8503
Docker teslimi). Derlenmiş klasör `WEB_DIST_DIR` ile seçilir; varsayılanı
proje kökündeki `web/dist`'tir. Docker teslim kopyasında aynı ağ geçidi
`ui` servisidir ([Docker servis bağlantısı](docker_teknik.md#docker-servis-bağlantısı-ve-gösterim-bakımı)).

### API iletimi

- İletilen yollar: `/health`, `/livez`, `/openapi.json`, `/docs`, `/redoc`
  ve bölümleri yalnız harf/rakam/`_`/`-` olan `/api/v1/...`. `..`, ters
  bölü, boş bölüm veya başka karakter içeren yol API'ye gitmez, 404
  `not_found` alır. `/api` altındaki başka her yol da 404'tür;
  `index.html`'e düşmez.
- Yazma yalnız `PRIVATE_ROUTES` içindeki [satıcı portföyü ve iş](#satıcı-portföyü-ve-iş-uçları)
  yollarında, o yolun yöntemleriyle iletilir; diğer her API yolu yalnız `GET`
  kabul eder. İzinsiz yöntem 405 `method_not_allowed` alır (`Allow` izinli
  yöntemleri yazar). 1024 bayttan uzun sorgu 422 `invalid_request`.
- Bu özel yollarda (okuma dahil) `Host` `127.0.0.1`/`localhost`, varsa
  `Origin` aynı adres olmalıdır; değilse 403 `forbidden_origin`. Böylece
  başka bir sitenin sayfası portföyü okuyamaz ve kayıt değiştiremez.
- Yazma isteğinden ayrıca `Content-Type`, `If-Match` ve `Idempotency-Key`
  (en çok 200 karakter, aşarsa 422) iletilir. Gövde 16 KB'ı aşarsa 413
  `payload_too_large`.
- Hedef her zaman `http://127.0.0.1:8000`'dir; `Host` başlığı ve yol hedefi
  değiştiremez. HTTPX `trust_env=False`, `follow_redirects=False`, zaman
  aşımı 3 sn bağlantı / 15 sn okuma, en çok 8 bağlantı.
- Sorgu dizesi değiştirilmeden gider. İstekten yalnız `Accept` ve
  `If-None-Match` (en çok 512 karakter) iletilir; çerez, yetki ve vekil
  başlıkları gitmez. Cevaptan yalnız `Content-Type`, `ETag`,
  `Cache-Control`, `X-Request-ID`, güvenlik başlıkları, `Allow` ve
  `Retry-After` döner; `Location` yalnız 201/202'de ve API'nin kendi göreli
  yoluysa geçer. Böylece [ETag/304](#adresler-ve-cevaplar) ağ geçidinden de çalışır.
  `X-Request-ID` API'de üretilir; istemcinin gönderdiği değer iletilmez.
- API cevabının durum kodu ve gövdesi aynen döner (404/422/503 dahil).

| Durum | Kod | Ne zaman |
|---|---|---|
| 502 | `api_unavailable` | API'ye bağlanılamadı veya aktarım koptu |
| 504 | `api_timeout` | Bağlantı/okuma zaman aşımı |
| 502 | `redirect_rejected` | API 3xx döndürdü (304 hariç); yönlendirme izlenmez, `Location` iletilmez |
| 502 | `invalid_response` | API cevabı 8 MB'ı aştı |

Hata gövdesi API'ninkiyle aynı biçimdedir (`{"detail": {"code", "message"}}`)
ve `Cache-Control: no-store` taşır. Web arayüzü bu dört kodu tanımadığı için
genel "Yerel API isteği tamamlanamadı." mesajını gösterir.

### Arayüz dosyaları

- Var olan dosya sabit içerik türüyle verilir (Windows'ta `mimetypes`
  kayıt defterinden yanlış tür okuyabildiği için `.js`, `.css`, `.html`,
  `.svg` vb. tablodan). Bilinmeyen uzantı `application/octet-stream`.
- Uzantısız ve dosyası olmayan yol (ör. `/telefon/...`, `/karsilastir`)
  `index.html` alır; sayfayı React Router açar. Uzantılı eksik dosya
  (`/assets/yok.js`) 404'tür; JS isteyene HTML verilmez.
- Nokta ile başlayan bölüm (`..`, gizli dosya), ters bölü, `:` veya NUL
  içeren yol ve çözüldüğünde (sembolik bağlantı dahil) `dist` dışına çıkan
  yol 404'tür. Yalnız `GET`/`HEAD` kabul edilir; diğerleri 405.
- `/assets/*` (adında içerik özeti olan dosyalar)
  `public, max-age=31536000, immutable`, diğer dosyalar ve `index.html`
  `no-cache` alır. Bütün cevaplarda `nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer` vardır.
- HTML cevapları `Content-Security-Policy` taşır: script yalnız aynı
  kaynaktan ve sayfadaki satır içi blokların (tema betiği) o anda
  hesaplanan SHA-256 özetleriyle çalışır; bağlantılar yalnız aynı kaynağa,
  çerçeve içine alınma kapalı. Grafik ipuçları satır içi stil ürettiği
  için `style-src 'unsafe-inline'` açıktır. `/docs` ve `/redoc` API'den
  geldiği için bu CSP'yi almaz.
- `/_web/health` `index.html` varsa `200 ok`, yoksa 503 döner; `index.html`
  yoksa arayüz sayfaları da 503'tür, API iletimi sürer. `/_web/` altındaki
  diğer yollar 404'tür.

### Satıcı sayfasında portföy ve telefon ekleme

`/satici` sayfası [satıcı portföyü ve iş uçlarını](#satıcı-portföyü-ve-iş-uçları)
kullanır. Kod: `web/src/features/seller/`.

- **Portföyüm** maliyeti, hedef fiyatı, en ucuz temiz rakibi ve kayıtlı
  stratejinin güncel önerisini gösterir. Tablodaki öneri varsayılan tarifeyle
  hesaplanır; satıcının kendi maliyetiyle hesap "Düzenle" ile simülatörde görülür.
- **Portföye Kaydet** yalnız ekrandaki değerlerle hesaplanmış sonuç geldikten
  sonra açılır. Boş kargo, hizmet bedeli ve KDV seçimi uygulanan tarifeden, boş
  hedef fiyat seçilen stratejinin önerisinden kaydedilir; tutar düğmenin altında
  yazar.
- Form, açıldığı kaydın sürümünü `If-Match` ile gönderir. Kayıt başka sekmede
  değiştiyse üzerine yazılmaz, "Güncel Kaydı Yükle" sunulur; arka plandaki
  yenileme yazılmakta olan değerleri silmez.
- **Telefon Ekle** sunucunun ad kurallarını göndermeden önce uygular. Aynı
  bilgilerle yinelenen gönderim aynı `Idempotency-Key` değerini taşır; bilgi
  değişince yeni anahtar üretilir.
- **İşler** süren iş varken 3 sn'de, yoksa 30 sn'de bir okunur. Süren işlerin
  tamamı ve son 24 saatte bitenlerin en yeni üçü görünür. Kayıt ve fiyat okuma
  aşamasında iptal sunulmaz. Bir dakikadır alınmayan iş varsa worker'ın kapalı
  olabileceği yazılır. İş başarıyla bitince telefon listeleri yenilenir.
- **Açık Uyarılar**, [worker'ın ürettiği uyarıları](#portföy-uyarıları)
  tutarlarıyla, önemli olan önce gösterir ve 30 sn'de bir yenilenir; uyarı
  yoksa bölüm gizlidir.
  Site ve worker kapalıyken uyarı üretilmez, e-posta veya bildirim gönderilmez.
- Satıcı kayıtları kapalı kurulumda (503 `seller_store_disabled`, ör. Docker
  teslim kopyası) bu bölümler yerine tek satır bilgi görünür; simülatör çalışır.

**Sınır:** FastAPI'nin `/docs` ve `/redoc` sayfaları Swagger UI ve ReDoc
dosyalarını internetteki CDN'den yükler; internetsiz ortamda boş görünür.

## Streamlit ekranı

`app/ui/main.py` aynı bilgisayardaki API'nin doğrulanmış sonuçlarını 4 görünümlü
yatay navigasyonla sunar (**Telefon Detayı**, **Genel Bakış & Fırsatlar**,
**Karşılaştırma**, **Sistem Durumu**); yalnız aktif görünümün API çağrıları
yapılır. `presentation.py` yalnız biçimlendirme, tablo, CSV ve grafik verisini
hazırlar; veritabanına veya pazaryerine erişmez. API ve ekran ortak cevap
sözleşmesini kullanır.

### Ekran ve veri anlamı

- Ürün seçimi etkin API listesinden, ürün anahtarıyla korunur. Seçilen ürün
  etkin listeden çıkarsa bilgi verilerek ilk etkin ürün seçilir. Liste boşsa
  açıklama gösterilir; veri hatası boş listeye çevrilmez.
- Güncel teklif, bütün sayfaların stoksuz olması, doğrulanamayan fiyat ve
  tamamlanmış ürün turunun yokluğu ayrı gösterilir. Önceki başarılı teklif
  ayrı açılır bölümdedir; güncel teklifin aynısı ikinci kez gösterilmez.
- Platform/satıcı/puan/ölçek/renk/stok ve gerçek kontrol zamanı gösterilir.
  Sağ sütunda platform bazlı en ucuz teklif karşılaştırması özetlenir.
  Kritik stok kayıtlı durumdan, eski fiyat uyarısı API'nin `is_stale`
  değerinden gelir. Güncel fiyat farkı yalnız API karşılaştırılabilir diyorsa
  önceki fiyatla TL ve yüzde olarak hesaplanır (`−700,00 TL (−%2,3)`). Sıfır
  fark `0,00 TL`, gri ve oksuzdur; düşüş yeşil aşağı, artış kırmızı yukarı
  okla gösterilir. Yön ve renk, para metni yerine tamsayı kuruş farkından
  seçilir. Satıcının eski fiyatı ayrıca etiketlenir.
- Güncel teklifin `offer_url` alanı doluysa “Satıcı teklifini aç” düğmesi
  bu adresi kullanır. Boşsa “Ürün sayfasını aç” düğmesi katalog adresine gider
  ve satıcıya özel bağlantının bulunmadığı açıklanır.
- Fiyat/stok cevabı sayısı, hata ve kontrol edilmeyen sayfa sayısı ayrı
  gösterilir. Kısmi kapsam uyarısı vardır. Sayfa tablosu sayısal fiyat ve
  gerçek İstanbul kontrol zamanı sütunlarıyla fiyata göre sıralanır, `offer_url`
  ve satıcı puanını içerir, bugün pasif olan sayfa/platformu elemez;
  adres/renk/etkinlik mevcut katalog bilgisidir.
- Dip, kapsam zirvesi ve değişkenlik API'den aynen alınır. Eksik göstergeler
  sıfırla doldurulmaz; Türkçe gerekçe, dönem ve gözlem/geçiş/gün sayıları
  gösterilir. Geçerli dip ve zirve aralığı varsa güncel fiyatın bu aralıktaki
  konumu çubukla gösterilir. Değişkenlik yalnız gösterimde iki ondalıkla
  biçimlenir; kaynak değeri ve hesap değişmez. Sıfır değişkenlik `0,00`
  olarak görünür.
- Grafik gün seçicileri ilgili grafik başlıklarının yanındadır. Kendi fiyat
  grafiği Türkçe Y ekseni, yakın nokta hover vurgusu ve geçerliyse 30g dip /
  kapsam zirvesi kesikli referans çizgilerini gösterir. Kendi geçmiş, Cimri
  geçmişi ve sayfa sonuçları UTF-8 BOM'lu CSV olarak indirilebilir. Tema
  `.streamlit/config.toml` dosyasındadır.
- Fiyat metni tamsayı kuruştan üretilir; saatler Europe/Istanbul'dur.
  Global tur ve ürün turu ayrı etiketlenir; iki API okumasının aynı
  veritabanı görüntüsü olduğu iddia edilmez.

### Tek tahmin kartı

Kart, **Güncel sonuç** bölümünden sonra ve fiyat istatistiklerinden önce
yer alır. Seçilen telefonun `get_prediction(product_key)` cevabını kullanır;
fiyat cevabından veya grafiklerden tahmin üretmez. Tahmin geçmişi listesi
veya grafiği yoktur.

| Durum | Ekran |
|---|---|
| `closed` | Gösterimin kapalı olduğu ve gerekli kesin değerlendirme/onay açıklaması; yüzde yok |
| `unavailable` | Dünün kaydı bekleniyor; 11:00 çalışması henüz bitmemiş olabilir; eski oran yok |
| `insufficient_data` | Kısa geçmiş, son 14 günde fazla eksik fiyat veya eğitimde görülmemiş aile gerekçeleri; yüzde yok |
| `available` | Bir ondalıklı Türkçe yüzde, ayrı başlangıç fiyatı, başlangıç günü, gerçek akşam turu zamanı, dönem, sayfa sayısı, model ve kayıt zamanı |

Kartın açıklaması “Takip edilen başlangıç sayfaları kapsamında en az %5
düşüş”tür. Para API'nin tamsayı kuruş alanından, saatler İstanbul'a
çevrilerek gösterilir. Başlangıç fiyatı güncel teklifin yerine geçirilmez.
Grafik aralığı seçimleri tahmin isteğine aktarılmaz ve dönemi değiştirmez.

Her yenilemede tahmin yeniden okunur; cevap veya hata oturumda saklanmaz.
Telefon değişince, kayıt eksilince, gösterim kapanınca veya tahmin isteği
başarısız olunca önceki yüzde kaldırılır. Tahmin hatası yalnız bu kartta
güvenli açıklama olarak görünür; fiyatlar, istatistikler ve grafikler
gösterilmeye devam eder. Sonraki yenileme yeniden dener. Fiyat cevabı
alınamazsa önceki fiyatlarla birlikte eski tahmin de ekranda tutulmaz.

Kartın bulunması gösterim onayı değildir. Gerçek gösterim
[kesin rapor ve açılış komutuna](ml_teknik.md#tahmin-gösterim-onayı-python--m-appml-shadow-display)
bağlıdır; varsayılan kapalıdır.

Gerçek örnek: iPhone 15 128 GB'ın 5 Kasım kaydı, o akşamki **56.649 TL**
başlangıç fiyatına ve **6–12 Kasım** dönemine aittir. Kaynak görüntü
`data/ml/golge/goruntuler/veri_20261106_110023_673048/`, kayıt
`data/ml/golge/tahmin_20261106_110023_673048/predictions.jsonl` içindedir.
Gösterim kapalıyken bu kaydın olasılığı API'ye veya karta çıkarılmaz.

### Grafikler ve yenileme

İki grafikte bağımsız 7/30/90/366 gün seçimi vardır. Varsayılan kendi
geçmişi 30, Cimri 366 gündür; API'nin son kayıtlı veriden geriye açtığı
aralık kullanılır. Grafik aralığı istatistikleri değiştirmez.

Kendi grafiğinde tur başlangıcı eksendedir; tooltip fiyatın gerçek kontrol
zamanını ve kapsamı taşır. Çizgi yalnız ardışık fiyatlı, tam cevaplanmış,
aynı planlanan sayfa kümesine sahip turlar arasında kurulur. Gerçek teklif
kontrol zamanlarının farkı pozitif/en çok 18 saat olmalıdır; tam 18 saat
kabul edilir. Eksik fiyat, kısmi kapsam, küme değişimi ve uzun boşluk çizgiyi
keser. Kısmi fiyat noktası elmasla görünür. Tek nokta çizgi olmasa da görünür.

Cimri ayrı grafiktedir. NULL ve ardışık olmayan tarihler çizgiyi keser;
eksik gün oluşturulmaz. Hiç kayıt yoksa “Cimri geçmişi bulunmuyor” denir;
neden tahmin edilmez. Kayıt var/fiyatların hepsi eksik durumu ayrıca açıklanır.
Tekrarlanan fiyatlar bağımsız günlük ölçüm kanıtı olarak sunulmaz.

Altair'da bölüm kimliği ve `invalid="break-paths-show-domains"` açıkça
kullanılır. NULL satırları grafik hazırlığında korunur; sıfıra dönüştürülmez.
Grafik çizim sayıları TL, tooltip fiyat metni doğrudan tamsayı kuruştandır.
Kendi zaman ekseni tarayıcı saatinden etkilenmesin diye yalnız çizimde
İstanbul duvar saati UTC ölçeğine kodlanır; gerçek API zamanları UTC kalır.
[Vega-Lite eksik veri davranışı](https://vega.github.io/vega-lite/docs/invalid-data.html)

Streamlit satırları Altair tanımından ayırıp ayrı yükler; ön yüz grafiği
satırlar gelmeden boş başlatır. Boş başlangıçta Vega'nın `Infinite extent`
uyarısı vermemesi için `presentation.py::price_chart` eksen sınırlarını mevcut
satırlardan hazırlar: tarih sınırı UTC milisaniye sabit ifadesi, fiyat sınırı
yalnız dolu fiyatlardan (`nice=True` ile). Satırlar, eksik fiyatlar ve
boşluklar değişmez; konsol uyarısı susturulmaz.

Tek `st.fragment(run_every=30)` veri/seçim bölümünü oturum açıkken yeniler.
Elle Yenile düğmesi aynı bölümü çalıştırır. Her yenilemede ürün listesi,
global durum, seçilen ürün ve onun tahmini yeniden okunur; istemci `with` ile bırakılır.
Yalnız seçim/aralık tercihleri oturumda tutulur; veri/istemci önbelleği yoktur.
Fiyat API hatasında eski teklif/grafik/göstergeler ve tahmin kaldırılır;
tahmin isteği hatası yalnız tahmin kartında kalır. Güvenli Türkçe açıklama
gösterilir; sonraki yenileme yeniden okuyabilir. Beklenmeyen kod hatası
olağan API hatası gibi gizlenmez.
[Streamlit fragment](https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment)

### Başlatma ve test önizlemesi

Normal ekran (API açıkken):

```powershell
.venv\Scripts\python.exe -m streamlit run app\ui\main.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

API sunucusu ve veritabanı gerektirmeyen test önizlemesi:

```powershell
.venv\Scripts\python.exe -m streamlit run tools\ui_preview.py --server.address 127.0.0.1 --server.port 8502 --server.headless true --browser.gatherUsageStats false
```

Proje klasöründen çalıştırılır; normal ekran `http://127.0.0.1:8501`,
test önizlemesi `http://127.0.0.1:8502` adresindedir. Önizleme aynı `render_app`
işlevine testteki MockTransport istemcisini verir; üretim demo modu yoktur.
“Test verisi — gerçek fiyatlar değildir” uyarısı sürekli görünür.
`tests/support/ui_samples.py` örnekleri AppTest ve önizleme için ortaktır; gerçek
fiyat kanıtı değildir. Sidebar'dan teklif/boşluk, eski/kısmi fiyat, stoksuzluk,
doğrulanamama, yalnız Cimri, eksik geçmiş, API hatası ve boş liste denenir.
Tahmin için açık (yapay), kapalı, kayıt yok, üç veri yetersizliği gerekçesi,
tahmin API hatası ve bozuk cevap senaryoları da vardır. Telefon değişimi
ve grafik aralığı seçimleri aynı kart üzerinden denenebilir; gerçek gösterim
onayı veya model kullanılmaz.

Telefon/aralık seçimi, dar ekran görünümü, grafik boşlukları ve hata sonrası
dönüş kontrol edilir. API cevabı saatinin açık oturumda yaklaşık 30 saniyede
değişmesi, elle Yenile'nin hemen yenilemesi ve tercihlerin korunması gözlenir.
Terminalde Ctrl+C önizlemeyi kapatır.

#### Tahmin kartının görsel kabul kontrolü

Bu kontrol yalnız test önizlemesinde yapılır; gerçek gösterim onayı gerekmez.
Geniş pencerede ve telefon genişliğine daraltılmış pencerede aşağıdaki sıra
izlenir. Test verisi uyarısı her durumda görünmelidir.

| Eylem | Beklenen sonuç |
|---|---|
| `Tahmin gösterimi açık (yapay)` seç | Kart Güncel sonuçtan sonra, istatistiklerden önce gelir; yüzde, başlangıç fiyatı, akşam turu, dönem ve kapsam okunur; metinler üst üste binmez. |
| Telefonu değiştir | Yeni telefonun bilgileri gelir; önceki telefonun yüzdesi kalmaz. |
| Grafik aralığını değiştir (örneğin 30 → 7 gün) | Yalnız ilgili grafik değişir; tahmin dönemi aynı kalır. |
| Güncel kayıt yok, üç yetersizlik, tahmin API hatası ve bozuk cevap senaryolarını seç | Yüzde kaldırılır; gerekçe yalnız kartta görünür, mevcut fiyat ve grafikler okunabilir kalır. |
| Açık yapay senaryoya geri dön | Uyarı kalkar ve o telefonun kartı yeniden gelir. |
| Elle Yenile'ye bas, ardından yaklaşık 30 saniye bekle | Ekrandaki API cevap zamanı elle ve otomatik yenilenir; telefon ve grafik tercihleri korunur. |

AppTest ekranın ürettiği değerleri ve durum geçişlerini denetler; tarayıcı
yerleşimini, dar ekrandaki taşmayı veya gerçek zamanlı otomatik yenilemeyi
görsel olarak doğrulamaz. Bu kontrollerin tamamlanma durumu
[tamamlanan uygulama adımlarının 7.4 satırında](../proje_plani.md#tamamlanan-uygulama-adımları) tutulur.

## SQL–API–Streamlit bağımsız denetimi

Yerel API'nin gerçek veritabanını doğru sunduğunu, üretim okuma/hesaplama
kodunu kullanmadan bağımsız SQL hesabıyla karşılaştırır. Katalog veya veri
değişikliğinden sonraki normal turun ardından, API açıkken üçüncü bir proje
terminalinde:

```powershell
$env:API_DATABASE_URL = "postgresql://fiyat_takip_api@localhost:5432/fiyat_takip"
$kontrolKlasoru = "artifacts\ui_7_7_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe tools\api_ui_check.py --output-dir $kontrolKlasoru
$LASTEXITCODE
```

Araç yalnız okur; kilit almaz, tur başlatmaz. Rol/SELECT, nesne sahipliği,
fazladan yazma/CREATE yetkileri ve migration parmak izlerini denetler.
Temel tablolar tek REPEATABLE READ READ ONLY işleminde okunur. Üretim okuma,
cevap dönüştürme ve istatistik işlevleri beklenen sonuç için kullanılmaz.
Sağlık, global tur ve etkin ürün listesi; her ürünün 30/366 gün cevabındaki
kimlik, completed tur, bütün sonuçlar/teklifler/kapsam, önceki başarı,
karşılaştırılabilirlik, iki geçmiş, istatistikler ve `/prediction` ucu
karşılaştırılır. Fiyatlar birebir; yalnız değişkenlik değeri
rel_tol=1e-9/abs_tol=1e-12 toleransıyla. Fiyat yaşı cevabın generated_at
zamanından hesaplanır. Veritabanı bağlantısı açılışta
`default_transaction_read_only=on` ile kurulur; ML snapshot okuması
(`app/database/ml_data.py`) API'nin 5 sn sınırından bağımsız 60 sn
`statement_timeout` kullanır.

Sekiz tablo/görünümün tüm kayıtları önce/sonra parmak iziyle karşılaştırılır.
Değişimde sonuç kararsızdır. Çıkış 0 doğrulandı, 1 uyuşmazlık/durduran hata,
2 kaynak değişti (sakin zamanda yeniden kontrol), 130 Ctrl+C. Yeni çıktı
klasörü gerekir; UTC zaman, commit/worktree_dirty, araç SHA-256'sı, kapsam,
ürün sonuçları/farklı alan yolları ve parmak izleri raporlanır. Şifre, SQL,
ham hata veya özel tur notları çıktıya konmaz; raporlar Git'e gönderilmez.

## Haftalık yedek

Canlı veritabanı, resmi gölge kayıtları ve dondurulan modelin kanıtları
yalnız bu bilgisayardadır; kaçan veya kaybolan gözlem geriye dönük
toplanamaz. Bu yüzden her Pazar [haftalık kontrol](ml_teknik.md#gölge-kayıtlarının-kontrol-sırası)
bittikten sonra ve 5 Ocak 2027 kesin değerlendirmesinden sonra yedek alınır
([20 Kasım kararı](../proje_plani.md#5-kararlar)). Yeni kod veya görev yoktur:
yedek, [dışa aktarma](docker_teknik.md#dışa-aktarma-ve-paket-sözleşmesi) paketidir.

| Kopya | Yer | Koruduğu durum |
|---|---|---|
| Yerel | `E:\FiyatTakip_Yedek\yedek_<tarih>` (C:'den ayrı fiziksel disk) | C: diskinin bozulması |
| Bulut | `%OneDrive%\FiyatTakip_Yedek\yedek_<tarih>` | Bilgisayarın arızası veya kaybı |

Her yedek klasöründe iki bölüm vardır:

- `paket/`: Export paketi. Veritabanının `public` şemasının tam dökümü
  (`database.dump`; 8 piyasa/sistem tablosunun verisi + `006` satıcı ve iş
  tablolarının yalnız boş şeması — kişisel alış maliyetleri ve iş kuyruğu
  pakete taşınmaz), `config/` dosyaları, dondurulan modelin
  etiket/girdi/bölme/model kanıtları, manifesti tamamlanmış tahmin ve
  değerlendirme klasörleri ve bunların görüntüleri. Her dosyanın SHA-256'sı
  `manifest.json` içindedir.
- `kayitlar/logs` ve `kayitlar/discovery`: tur, keşif ve gölge logları ile
  keşif raporları. `verify` paket klasöründe fazladan dosya kabul etmediği
  için paketin yanına konur.

Yedeğe girmeyenler: `data/teslim/` (Docker kopyasının durum ve parola
dosyaları; parola buluta taşınmaz), `%APPDATA%\postgresql\pgpass.conf`,
`artifacts/` (tamamlanmış incelemelerin kanıtları; on binlerce dosya ve bu
hesabın okuyamadığı `b3_*` klasörleri içerir, sonuçları belgelerde
özetlenir) ve Git dışı yerel notlar.

Komut proje kökünde, kullanıcının terminalinde çalıştırılır. 10:00/22:00
turu, 11:00 gölge görevi veya Pazar 14:00 keşfi sürerken çalıştırılmaz.
`DATABASE_URL` mevcut şifresiz kaynak adresidir. Blok ilk hatada durur:

```powershell
& {
    [Console]::OutputEncoding = [Text.Encoding]::UTF8
    if (-not $env:OneDrive) { throw 'OneDrive klasörü bulunamadı' }
    $py = '.venv\Scripts\python.exe'
    $ad = "yedek_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
    $yerel = Join-Path 'E:\FiyatTakip_Yedek' $ad
    $bulut = Join-Path $env:OneDrive "FiyatTakip_Yedek\$ad"
    & $py -m app.delivery export --output "$yerel\paket"
    if ($LASTEXITCODE -ne 0) { throw "Export tamamlanmadı (çıkış $LASTEXITCODE)" }
    & $py -m app.delivery verify --bundle "$yerel\paket"
    if ($LASTEXITCODE -ne 0) { throw "Yerel paket doğrulanamadı (çıkış $LASTEXITCODE)" }
    foreach ($klasor in 'logs', 'discovery') {
        robocopy "data\$klasor" "$yerel\kayitlar\$klasor" /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "data\$klasor kopyalanamadı (robocopy $LASTEXITCODE)" }
    }
    robocopy $yerel $bulut /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "OneDrive kopyası tamamlanmadı (robocopy $LASTEXITCODE)" }
    & $py -m app.delivery verify --bundle "$bulut\paket"
    if ($LASTEXITCODE -ne 0) { throw "OneDrive paketi doğrulanamadı (çıkış $LASTEXITCODE)" }
    "Yedek tamamlandı: $yerel ve $bulut"
}
```

Çıktıda bakılacaklar:

- Export satırları: `Paket SHA-256` ve `Model manifest SHA-256`. İkincisi
  ön kayıtlı `89c819ed…4cf2` olmalıdır.
- İki `verify` satırı: aynı `bundle_sha256` (Export'un paket SHA-256'sı)
  ve aynı `files` sayısı.
- Son satır: `Yedek tamamlandı`. OneDrive simgesinde klasörün “güncel”
  görünmesi bulut yüklemesinin bittiğini gösterir; `verify` yalnız yerel
  OneDrive klasörünü sınar.

Çıkış 3, ortak kilidin dolu olduğunu (tur, keşif veya gölge kaydı sürüyor)
gösterir; iş bitince yeni zaman damgasıyla tekrar çalıştırılır. Çıkış 1 veya
robocopy hatasında yarım kalan klasör yedek sayılmaz. Git'te commit edilmemiş
değişiklik varsa manifestteki `source_dirty` alanı `true` olur; bu, yedeği
geçersiz kılmaz, yalnız o anki kod durumunu kaydeder.

Bütün yedekler proje sonuna kadar silinmeden tutulur. Günlük gölge
görüntüleri biriktiği için boyut artar: 20 Kasım'da 214 MB, 23 Aralık'ta
613 MB (iki kopya klasörü 3,2 GB ve 2,2 GB). OneDrive'daki boş alan yedekten
önce kontrol edilir. Paket biçiminin geri
yüklenebilirliği [Docker kopyasına aktarımla](docker_teknik.md#docker-kabul-senaryoları)
doğrulanmıştır; yedekten yalnız ayrı Docker kopyası hazırlanabilir. Canlı
sistemi yedekten yeniden kurmak kullanıcı kararı ve ayrı plan gerektirir.

## Testler ne kanıtlar, ne kanıtlamaz

- **Otomatik testler:** Kuralların doğru çalıştığını kayıtlı ve sahte
  yanıtlarla kanıtlar. Kimlik değişiklikleri gerçek kaynak örneği ve regresyon
  ister; bazı korumalar (Hepsiburada varyant tutarlılığı, adres kimliği)
  kullanıcının ayrı istisnasıyla, gerçek uyuşmazlık görülmeden önleyici eklendi.
  Sitelerin bugün hâlâ aynı yapıda olduğunu kanıtlamaz. Veritabanı testleri
  şema kurallarının, migration koşucusunun, katalog eşitlemenin ve toplama
  turunun gerçek PostgreSQL'de doğru çalıştığını kanıtlar; tur testleri sahte
  scraper kullanır, turun gerçek sitelerle çalıştığını yalnızca canlı tur
  gösterir.
- **Kasıtlı bozma (mutasyon) denetimi:** Testlerin gerçekten hata
  yakalayabildiğini sınamak için kodun kritik satırları projenin bir kopyasında
  ya da yalnız bellekte (ağ kapalıyken) tek tek bozuldu ve testlerin bozmayı
  yakalayıp yakalamadığına bakıldı (sonuçlar: [arşivdeki plan](arsiv/proje_plani_2026-10-20.md),
  Bölüm 9, Adım 3 ve Adım 6). Yakalanmayanlar bilinçli olarak testsiz bırakılan eşzamanlılık
  korumaları ya da davranışı değiştirmeyen (eşdeğer) bozmalardır.
- **Linux/Windows farkı:** CI Linux'ta çalışır; `pythonw`, Windows kod sayfası
  ve Görev Zamanlayıcı yalnız bu bilgisayarda, canlı turla sınanır. Kataloğun
  LF yazılması testi yalnız Windows'ta anlamlıdır (Linux zaten LF yazar).
- **Canlı kontrol araçları:** Bugünkü site uyumunu aynı üretim koduyla sınar.
  Pazaryerindeki her sayfanın katalogda olduğunu kanıtlamaz.
- "Testler geçti" ile "bütün pazaryeri eksiksiz tarandı" aynı şey değildir.

## Bilinen sınırlar

Tarihli saha ve kabul incelemeleri
[arşivdeki sınırlar bölümündedir](arsiv/teknik_2026-11-23.md#bilinen-sınırlar).

- **Docker ve Windows bağlamı.** Eski `COPY .` denemesi Windows'ta
  erişim hatası verdi. Güncel Dockerfile yalnız gerekli kaynakları
  kopyalar. Klasör izinleri korunur. Dışlamalar yapay dosyalı ayrı
  bağlamda sınanır. Yerel temiz klasör ve yalıtılmış ağ kabulünün
  kapsamı kaynak bilgisayardır.
  İkinci fiziksel Windows bilgisayarında kurulum ve host interneti
  kapalı kullanım teslim sınırıdır. [Proje planı](../proje_plani.md#6-bilinen-sınırlar-özet)
- **Worker zorla kapanırsa.** Elle açılan worker'ın penceresi `X` ile kapatılır
  veya süreç öldürülürse okunan tur `running` kalabilir; sonraki tur onu
  kapatana kadar gölge görüntüsü alınmaz. Süren arama da worker'sız devam edip
  kilidi tutabilir. Elle açılan worker `Ctrl+C` ile durdurulur; yerel web
  betiğinin açtığı worker pencere `X` ile kapansa da temiz durur.
- **İş sürerken uyku.** Bilgisayar tur saatini uykuda geçirip iş ortasında
  uyanırsa worker komutu hemen durdurur; yine de kilit birkaç saniye (yanıt
  vermeyen sayfada ~20 sn) dolu kalır. Kaçan tur tam o anda başlarsa yapılmaz.
- **"S23+" yazan başlıklar.** Kimlik kuralı `+` işaretini yalnız düz modeli
  korumak için kullanır; "S23 Plus" araması başlığında `S23+` yazan sayfayı
  bulmaz. Yanlış telefon eklenmez, sayfa eksik kalabilir.
- **Kardeş modeller.** Kimlik kuralı `Pro`, `Plus`, `Max`, `Ultra`, `FE`, `Lite`,
  `mini`, `Edge` ve `Air` eklerini ayırır; `SE`, `Neo`, `Power`, `Smart` veya `F`
  gibi ekleri ayırmaz. "Oppo Reno 12" araması "Reno 12 F" sayfasını kabul eder.
  Böyle bir telefon eklenirken karışan ek "hariç tutulacak ifadeler" alanına
  yazılır. Kural ancak canlı örnekle genişletilir.
- **Marka yazımı.** Benzer telefon denetimi aynı marka içindedir: "Redmi" +
  "Note 14 Pro 5G", takipteki Xiaomi telefonunu görmez. Sayfanın markası da aynı
  olmak zorunda olduğundan yanlış telefon değil, en çok ikinci bir ürün oluşur.
- **Worker canlıda iki işle denendi (25 Aralık 2026).** iPhone 18 128 GB
  `phone_not_found` ile bitti, katalog ve ayar değişmedi. iPhone 18 Pro 256 GB
  2 dk 42 sn'de eklendi (4 kapasite, 31 sayfa; 8 sayfanın 8'inde fiyat). İptal,
  yeniden deneme, tur saatine çekilme ve `storages_gb` sınırı canlıda görülmedi;
  kanıtları `_test` veritabanı ve siteye gitmeyen gerçek süreçlerdir.
- **Portföy uyarılarından yalnız `competitor_below_target` canlıda görüldü
  (25 Aralık 2026).** Kayıttan 3 saniye sonra açıldı, hedef düşürülünce 2 saniyede
  kendiliğinden kapandı. Diğer üç uyarı türü ve "Kapat" düğmesi canlıda denenmedi.
- **Teslim yolu.** PowerShell 5.1 ve `LongPathsEnabled = 0` ile sınır
  259 karakterdir. Prepare paket içindeki tam yolları ve proje altındaki
  en uzun hazırlık kaydı yolunu motor ve kilit işlemlerinden önce denetler.
  [İlk kurulum](teslim.md#i%CC%87lk-kez-başka-bilgisayara-kurma)
- **Bağımlılıklar.** ML ve web paketleri `pyproject.toml` içinde kesin
  sürümlüdür ve yerel ortamla Docker kilidinde aynıdır. Pydantic,
  curl_cffi, Psycopg ve tzdata aralıkla tanımlıdır. CI aralık içindeki
  paketi kurar. Yerel ortam, Docker ve CI kendi testlerinden geçer.
  Teslime kadar sürüm kararı ve CI'da bağımlılık kaynaklı kırılma
  koşulu [plandadır](../proje_plani.md#bilerek-değiştirilmeyen-davranışlar).
  [20 Kasım sürüm karşılaştırması](arsiv/teknik_2026-11-23.md#bilinen-sınırlar)

- **Hepsiburada arama API'si.** Erişim engellenirse `search_api`
  raporlanır. İkinci sayfadan itibaren hedefe uyan yeni telefon
  bulunmazsa sayfalama alaka sırası varsayımıyla durur. Kartlar,
  API kayıtları ve seçenek listesi keşfedilebilir kapsamı belirler.
  `model_filter_missing`, `html_partial` ve reddedilen adaylar sonucu
  kısmi bırakabilir.
- **Hepsiburada model filtresi.** iPhone dışındaki markalarda genel
  arama kullanılır. HTML yalnız ilk 36 kartı gösterebildiği için
  kalabalık aramalar eksik kalabilir (`html_partial`).
- **Trendyol arama kapsamı.** Reklam kartları sayfaları kaydırabilir
  ve bazı ürünlere sayfalama ile ulaşılamaz (`count_mismatch`).
  Kardeş sayfalar varyant listesinden gelebilir. Arama ve varyantlar
  satıştaki sayfaları gösterir. Önceden kaydedilen stoksuz sayfa
  katalogda kalır.
- **Renk.** Trendyol renk seçicisi satıcının yazdığı adı verir.
  Örneğin `trendyol_762254869` varyant listesi bulunmadığı için
  “Çok Renkli” kaldı. Renk gösterim alanıdır. Platform renkleri
  birleştirilmez ve ürün kimliğine katılmaz.
- **4G/5G.** `network: "4G"` hedefi ağ alanı boş ve başlığında
  5G bulunmayan sayfayı 4G sayabilir. Bu durumda eksik 5G kaydı
  yanlış 4G ürününe girebilir. 4G ürün adında 4G eki aranmaz.
- **Garanti ve RAM.** Ürün kimliğine katılmaz. Yurt dışı sürüm
  garanti alanından bağımsız olarak addaki “International Version”,
  “Global Version” veya “Yurt Dışı” ifadeleriyle elenir. Adında
  işaret bulunmayan sürüm ayırt edilemez. Garanti ve RAM yalnız
  Trendyol keşif raporunda bilgi olarak tutulur.
- **Katalog.** Keşif mevcut sayfanın rengini veya ürün bağını
  güncellemez. Renk kaynağı gibi bir kural değişirse katalog yeniden
  kurulur. Sonradan eklenen `exclude_terms` ve `network` kuralları
  mevcut sayfaları kendiliğinden çıkarmaz.
- **Sürekli işletim.** Turun zamanında başlaması için bilgisayar
  açık, uyanık ve kullanıcı oturumu açık olmalıdır. Uyku, kapalı
  bilgisayar, kapalı oturum (Windows Update sonrası dahil),
  modern bekleme ve süren önceki tur
  (`IgnoreNew`) gecikme veya atlamaya yol açabilir. Yeni gecikme
  haftalık kontrolde [log ve olay günlükleriyle](#geç-veya-kaçan-turun-nedeni)
  incelenir. Pil ve güç sınırları [zamanlanmış turdadır](#zamanlanmış-tur-görev-zamanlayıcı).
- **Bulut ve sık tarama.** Tarihli GitHub denemelerinde Hepsiburada
  yanıt verdi. Trendyol HTTP 403 veya ürün durum verisi eksik sayfa
  döndürdü. Toplama yerel bilgisayarda kalır. Erişim engeli aşılmaz.
  Art arda sık Trendyol taraması geçici engel oluşturabilir.
- **Fiyat ve stok kapsamı.** Kayıtlar tur anındaki durumu gösterir.
  İki tur arasındaki değişim gözden kaçabilir. Sayfa yapısı
  değiştiğinde ayrıştırıcı hata raporlayabilir ve bakım gerekebilir.

- **Hepsiburada sayfasının model değiştirmesi.** Aynı adres farklı
  model gösterebilir. Kimlik doğrulaması `identity` döndürür ve
  fiyatı dışarıda tutar. Hedefli incelemeyle bağlantı pasife alınır
  veya katalogdan çıkarılır. Kalıcı çıkarmada ürün bağı
  `retired_listing_bindings` içinde tutulur.
- **Trendyol adres ve ürün kodu.** Model/kapasite doğrulamasından
  sonra URL'deki `-p-` kodu ile yapısal `product.id` eşleşmezse
  `identity` döner. Fiyat kaydedilmez. Aynı ürüne kalıcı
  yönlendirme de bu hatayı verebilir. 19 Kasım'da iki eski adres
  pasife alındı. Mevcut hedefler aynı üründe etkin kaldı.
  `trendyol_1212833893 → trendyol_985256829` ve
  `trendyol_1135932836 → trendyol_985256864`. Pasif kayıt ve
  geçmiş ürün bağı korunur. Keşif kaydı kendiliğinden açmaz.
  [Kaynak bakımı ve canlı kabul geçmişi](gecmis.md#sürekli-işletim-keşif-ve-kaynak-bakımı-22-ekimden-itibaren)
- **`invalid_host`.** Hepsiburada bazen `www3.hepsiburada.com` gibi
  izin dışı alana yönlendirir. Geçici olayların nedeni
  doğrulanmadı. İzin listesi mevcut hedeflerle sınırlıdır.
- **Otomatik kabulde renk.** Trendyol renk seçicisi ad verir.
  Hepsiburada kaynakları normalleştirilince eşleşmelidir.
  Belgelenen tek eş anlam `blue` → `mavi`dir. Başlık renkleri
  `TITLE_COLORS` ile tanınır. Yeni uyuşmazlık gerçek kayıtla incelenir.
- **Alan çelişkileri.** Başlık ve özellik çelişen yeni aday
  kabul edilmez. Örnekler arasında Trendyol 797850359 (5G/4G,
  12/8 GB RAM) ve Hepsiburada HBCV0000E8DHJL (256/512 GB) vardır.
  E8DHJL'nin mevcut kaydı 28 Ekim kararıyla izlenir.
- **Stoksuz Hepsiburada JSON-LD'si.** 0,00 TL ve `InStock` stokta
  olmayan sayfada da görünebilir. Tükendi kararı satıcı listesine
  dayanır.
- **Cimri.** [Kullanım uygunluğu](#kullanım-değerlendirmesi)
  doğrulanmadı. Eşleştirme kapsamı [README'dedir](../README.md#-güncel-kapsam). Tarihsel satıcı kapsamı
  ve günlerin bağımsız ölçümleri bilinmez. Grafik günlük satıcı,
  yeni veya yenilenmiş ürün alanı taşımaz. Bu nedenle her fiyatın
  yeni ürüne ait olduğu başlık ya da kategoriden doğrulanamaz.
  Akakçe örneği HTTP 403 döndürdü. Erişim engeli aşılmaz.
- **ML sonuçları.** Aylık ve marka düzeyindeki üstünlük değişir.
  Ürün puanları ve yüksek olasılık kovaları sınırlı destek taşır.
  Cimri ölçümünü kendi kaynağımız için ayrı gölge değerlendirmesi
  izler. [İlk deney](ml_teknik.md#gerçek-deneyin-ilk-değerlendirmesi)
  · [Saklı test](ml_teknik.md#4-kasım-2026-saklı-test-sonucu)
- **İlk gölge raporu.** Veri aralığı ve olay desteği yetersiz,
  kalibrasyon farkları ön kayıtlı eşiklerin dışındaydı. Erken rapor
  kesin karar veya ayar değişikliği için kullanılmaz.
  [Değerlendirme kuralları](ml_teknik.md#gölge-değerlendirmesi-python--m-appml-shadow-evaluate)
- **Cimri eğitim uç değerleri.** 4 Kasım incelemesinde
  `ratio_min_30d` alanı 87 satırda 3'ün üstünde veya 1/3'ün
  altındaydı. Uç değerler `StandardScaler` sapmasını yükseltti.
  R2'nin normal aralıktaki duyarlılığı düşüktür. R1'in kova kuralı
  ayrı çalışır. Neden ve veri temizliği, yeniden model geliştirilirse
  ele alınır. [Ölçüm ayrıntıları](arsiv/teknik_2026-11-23.md#bilinen-sınırlar)


### Gölge mod ön ölçümünün riskleri (4 Kasım 2026)

4 Kasım 2026, 12:57 UTC görüntüsündeki ön ölçümde eksik 22:00
başlangıçları nedeniyle `missing_ratio_30d` ortalaması kendi
serimizde 0,24, eğitimde 0,005'ti. Yaklaşık 5 standart sapmalık
fark ve daha kısa geçmiş, olasılık ölçeğini etkileyebilir.
Model Cimri günlük minimumuyla eğitildi, kendi başlangıcımız
22:00 turuna dayanır. 6.4 bu farkı bilgi amaçlı kırılımlarla izler.
Güncel sayılar [README'de](../README.md#-güncel-kapsam), kesin
koşullar [6.5 planındadır](../proje_plani.md#65-kontrol-planı).

11:00 tahmini, pencerenin ilk sabah turundan sonra kaydedilir.
Girdi hesabı o sabahın fiyatını kullanmaz. Yerel kayıt parmak
izleri bütünlüğü denetler. Dondurulan model aynı Python, NumPy,
scikit-learn ve LightGBM sürümlerini ister. Yeniden dondurma yeni
model sayılır.
[Tarihli ölçüm, varsayımlar ve kapsam](arsiv/teknik_2026-11-23.md#gölge-mod-ön-ölçümünün-riskleri-4-kasım-2026)
