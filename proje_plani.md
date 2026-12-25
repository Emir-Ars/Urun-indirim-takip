# Akıllı Telefon İndirim Takip ve Tahmin Sistemi — Proje Planı

Son güncelleme: 25 Aralık 2026.

Bu belge **kararların, aşama durumunun ve sıradaki işin** tek kaynağıdır ve
kısa tutulur. Diğer bilgiler şuralardadır:

| Ne arıyorsanız | Nerede |
|---|---|
| Sistemin nasıl çalıştığı, komutlar, kurallar, hata kodları | [docs/teknik.md](docs/teknik.md) ([ML](docs/ml_teknik.md) · [Docker](docs/docker_teknik.md)) |
| Hangi adımın ne zaman yapıldığı (tarih, commit, CI) | [docs/gecmis.md](docs/gecmis.md) |
| 20 Ekim 2026'ya kadarki ayrıntılı oturum kayıtları ve kanıt açıklamaları | [docs/arsiv/proje_plani_2026-10-20.md](docs/arsiv/proje_plani_2026-10-20.md) |
| Yarım kalan iş ve anlık durum | Yerel `DEVAM.md` (Git dışında) |
| Projenin tanıtımı ve güncel kapsam sayıları | [README.md](README.md) |

"Uygulandı", "planlandı" ve "karar bekliyor" ifadeleri birbirinin yerine
kullanılmaz; gerçek durum kod ve testlerle doğrulanır.

## 1. Amaç

Trendyol ve Hepsiburada'daki akıllı telefon tekliflerini düzenli olarak toplayıp
her telefon için takip edilen en ucuz fiyatı ve geçmişini sunmak; yeterli geçmiş
biriktiğinde fiyatın yakında düşüp düşmeyeceğini tahmin etmek.

Uygulanan ana akış:

**discovery.json → keşif → catalog.json → periyodik fiyat toplama → veritabanı →
salt okunur API/Streamlit; görüntü → dondurulan model → kayıt → API/tahmin kartı**

Kullanıcı arayüzde arama yaptığında canlı scraping veya model eğitimi
çalışmaz; arayüz önceden hazırlanmış sonuçları okur.

## 2. Güncel durum

Profesyonelleştirme adımları (Faz 0–3; Adım 0.4 araçlarının 2 Aralık'taki gerçek
veri çalışması dahil) ve Modern Web & Backend v2 planının **Faz A, Faz B ve
Faz C** geliştirmeleri (`4044aaa`, CI `47499857309` dört işte yeşil) tamamlandı.
Sunum provası (Faz D) ve isteğe bağlı web görsel cilası, teknik öncelikler
tamamlandıktan sonraya bırakıldı.

Ana uygulamanın geliştirmeleri ve ilgili yerel/CI kontrolleri tamamlandı.
Aşağıdaki tamamlanma durumu yazılımı anlatır; düzenli işletim ve modelin
kendi verimizde kesin değerlendirmesi ayrı izlenir. İkinci bilgisayarda
fiziksel teslim kabulü 20 Kasım kararıyla [teslim sınırıdır](#6-bilinen-sınırlar-özet).
Eski ML kararlarındaki ikincil hedeflerin kapsamı 16 Kasım'da karara
bağlandı; [ilgili bölümde](#ml-ikincil-hedeflerinin-kapsamı) açıklanır.

### Tamamlanan geliştirmeler

| Aşama | Durum | Kapanış kanıtı |
|---|---|---|
| 1. Fiyat okuma (Trendyol, Hepsiburada scraper) | ✅ Uygulandı (23 Eylül) | `a36b5b6`, `b0f466c`, `a716c9a` |
| 2. Otomatik model/kapasite/renk keşfi | ✅ Uygulandı (24 Eylül) | `e00a435` |
| 3. Trendyol doğrulanmış stoksuz sayfa | ✅ Uygulandı (24 Eylül) | `e6664a3` |
| 4. Scraper/keşif kabul kontrolü (canlı veri ve tarayıcı karşılaştırması) | ✅ Tamamlandı (24–25 Eylül) | `4d5613d` |
| 5. Katalogun 25 hedefle sıfırdan kurulumu ve kod denetimi | ✅ Tamamlandı (28 Eylül) | `9528f63` |
| 6. Veritabanı ve zamanlanmış toplama (Cimri geçmişinin bir defalık aktarımı dahil) | ✅ Tamamlandı (8 Ekim) | `3c4d030` |
| 7. FastAPI ve Streamlit | ✅ Tamamlandı (10 Ekim) | `c8d864b` |
| ML öncesi bakım dizisi (Bakım 1–6; otomatik güvenli keşif kabulü dahil) | ✅ Tamamlandı (20 Ekim) | `7c0988b` |
| Proje yapısının sadeleştirilmesi (Bölüm 8, Adım 1–5) | ✅ Tamamlandı (26 Ekim) | `75d4732` |
| ML öncesi ekran iyileştirmeleri 1–2 | ✅ Tamamlandı (28 Ekim) | `dd2e262`, `94045bd` |
| 8. ML (indirim tahmini) | ✅ Hazırlık, model dondurma/saklı test, gölge kayıt/değerlendirme ve tahmin kartı yazılımı tamamlandı; ilgili yerel/görsel kontroller ve CI doğrulandı | [Tamamlanan uygulama adımları](#tamamlanan-uygulama-adımları), Bölüm 9 |
| 9. Sürekli işletim ve Docker | ✅ Görevler kurulu; Docker planı, yazılımı, rehberi ve yerel/CI kontrolleri tamamlandı. İşletim takibi aşağıdaki tabloda; ikinci bilgisayar kabulü yapılmadı ([teslim sınırı](#6-bilinen-sınırlar-özet)) | [Tamamlanan uygulama adımları](#tamamlanan-uygulama-adımları), Bölüm 9 |
| 10. Profesyonelleştirme (Faz 0–3) ve Modern Web & Backend v2 (Faz A–C) | ✅ Belge bütçesi/CI sertleştirme, sağlık CLI'ları, mimari/ADR/demo belgeleri, API v2 (`ETag`/metrik/OpenAPI), React/TS/ECharts web ekranı, güvenli web ağ geçidi, çok aşamalı Docker ve CI `frontend` işi tamamlandı | `144cb64`, `4044aaa` ([web planı](docs/modern_web_gelistirme_plani.md)) |

Öğrenme programı pasiftir; kullanıcı istediğinde Oturum 2'den sürer.
Program [kendi bölümünde](#öğrenme-programı-proje-mühendisliğini-pekiştirme),
oturum ilerlemesi yerel devir notundadır.

Bugünkü işletim: fiyat turu her gün 10:00 ve 22:00'de, haftalık keşif her
Pazar 14:00'te (otomatik güvenli kabul modunda) Windows Görev Zamanlayıcı ile
kullanıcının bilgisayarında çalışır. Günlük gölge tahmini 11:00'de
çalışır. Kaynak ortamın API/ekranı elle, ayrı Docker teslim kopyası
[Prepare sonrasında Start komutuyla](docs/teslim.md) açılır. Güncel katalog ve veri sayıları [README](README.md#-güncel-kapsam)
içindedir.

Önceki aşamalardan kalan yerel taslaklar (eski `app/database`, `app/ml_model`,
`app/api`, `frontend/`, Docker dosyaları vb.) `_eski_taslaklar/` klasöründedir;
Git dışındadır, projeye bağlı değildir ve tamamlanmış iş sayılmaz.

### Güncel takip tablosu

Düzenli kontroller ve henüz tamamlanmamış işler yalnız bu tabloda izlenir.
Diğer bölümler kontrol yöntemini veya tamamlanmış uygulamanın kanıtını
açıklar. 6.5 ve 9.1'in rutin kontrolleri tek haftalık incelemede birlikte
yapılır; 6.5'in bekleyen kesin değerlendirmesi ayrı satırdır. Tamamlanan
bakım ve geliştirmeler [geçmişte](docs/gecmis.md) tutulur.

Belge sadeleştirme (denetim R3) 23 Kasım'da tamamlandı.
[Kapanış ve doğrulama](docs/gecmis.md#belge-düzeni-10-kasımdan-itibaren)

| Tür | İş / durum | Sonraki adım | Tamamlanma koşulu | Kanıt / ayrıntı |
|---|---|---|---|---|
| Düzenli takip | **6.5 / 9.1 — Haftalık sistem ve model kontrolü.** İzleme sürüyor. 18–21 Aralık Tur 162–167 (6/6 tamamlandı) ve 19–21 Aralık 11:00 gölge görevleri (çıkış `0`, `2.418` toplam kayıt, `0` eksik) incelendi; son 7 günde `14/14` ve 14 günde `28/28` zaman dilimi tamamlandı (`Tur 144`: 49 dk, `Tur 158`: 128 dk gecikme). 20 Aralık keşfi 6 yeni sayfa ekledi (`414/352`, `pid=59` tek etkin sayfa sağlam; 5 tekrar görünen pasif sayfa kapalı tutuldu). 5 turdur HTTP 404 veren ve tarayıcıda 404 doğrulanan `hepsiburada_hbcv00006ya8ay` (`xiaomi_14t_pro_512gb`) pasife alındı (`61/59` ürün, `414/351` etkin sayfa). **24 Aralık–4 Ocak tatil işletimi** (bilgisayar evde, prizde, oturumu açık) teyit edildi. **23 Aralık ara bakış:** Tur 168–171 tamamlandı ve `351` sayfa eşitlendi (Tur 168: 69 dk gecikme, bilgisayar 21 Aralık 23:03'te açıldı); `4xa873` ve `4xa87a` Tur 168'den beri hatasız; 22–23 Aralık gölge görevleri çıkış `0` (`2.513` toplam kayıt). **25 Aralık bakımı:** Tur 172–174 tamamlandı, 24 Aralık gölge görevi çıkış `0` (`2.558` toplam kayıt); tarayıcıda 404 doğrulanan `hbcv00007vshax`, `hbcv000062n7c3` ve `hbcv00007plqlt` pasife alındı (`61/59` ürün, `414/348` etkin sayfa). `hbcv0000dhxgjg` (Redmi Note 14 Pro 5G 256 GB, 6 tur 404; ürünün tek etkin sayfası, ürün okunamıyor) 27 Aralık keşfine kadar etkin. `hbcv00005mll39` Tur 174'te bir kez `invalid_host` verdi, Tur 175'te düzeldi. Tur 175 (25 Aralık 10:00) `348` sayfayı eşitledi, 11:00 gölge görevi çıkış `0` (`2.602` toplam kayıt). Tur 175'te Galaxy S25 256 GB'ın üç Hepsiburada sayfası (`hbcv00007midnn`, `hbcv00007miefk`, `hbcv00007miemi`) ilk kez S25+ gösterdi (`identity`); tarayıcıda doğrulanıp pasife alındı (`414/345` etkin sayfa). Siteden iPhone 18 Pro eklenince kapsam `65/63` ürün, `445/376` etkin sayfa oldu. **Haftalık yedek** 23 Aralık 14:15'te alındı: `yedek_20261223_141538`, paket `04d2f706…`, 250 dosya, `E:` ve OneDrive `verify` temiz (21 Aralık yedeği yarım kalmıştı) | 25 Aralık 22:00 Tur 177'de `376` etkin sayfanın eşitlendiğini görme; 27 Aralık haftalık kontrolü, `hbcv0000dhxgjg` ve ürünü için karar ve yedek (önce OneDrive boş alanı) | Her kontrolde sonuç ve sorunlar doğrulanır; bu satır tekrarlanan işletim rutinidir | [Kontrol takvimi](#65-kontrol-planı); tarihli sonuçlar [README'de](README.md#-güncel-kapsam) |
| Kesin değerlendirme | **6.5 — Modelin kendi verimizde kabulü.** Bekliyor; gerçek olasılık gösterimi kapalı. 21 Aralık ara raporu (`degerlendirme_20261221_ara`, `1.703` asıl sonuç, `48` gün, `18` Kasım dışı gün, `40` olumlu küme, `Brier skill +0,0464`, ortalama fark `0,0303`, kova farkı `0,0492`): 7 koşuldan 6'sı sağlandı, yalnız 60 gün takvim şartı bekliyor; sonuç **Değerlendirilemedi** | 5 Ocak 2027'de o gün alınmış tek kesin görüntüyle değerlendirme (25–28 Aralık akşam turlarının aksamaması kritik) | Ön kayıtlı üç durumlu sonuç belgelenir; gösterim yalnız koşullar karşılanırsa mevcut doğrulama komutuyla açılabilir | [6.5 kapanış koşulu](#65-kontrol-planı), [gösterim onayı](docs/ml_teknik.md#tahmin-gösterim-onayı-python--m-appml-shadow-display) |
| Tamamlandı (15 Aralık) | **Ölçüm — "günün en düşük fiyatı" kuralının etkisi (İş A).** Claude Duet PR #4 (`c75d991`, `tools/ml_daily_min_study.py` + 8 yapay verili test) ile `veri_20261215_110014_514184` görüntüsünde salt okunur ölçüldü: inceleme döneminde (`2026-10-27–2026-12-14`, `2.184` satır) `140/786` eksik ürün×gün doldu, `missing_ratio_30d` ort. `0,1539 → 0,0503`'e (`> 0` payı `%100 → %31`) ve `log_return_1d/7d/14d/30d` NULL'ları 2,5–4× düştü; gösterilebilir `1.932 → 1.935`, son 14 gün ort. eksik `1,80 → 0,66`, `r2_platt` ort. mutlak olasılık farkı `0,0232` (maks `0,1350`, `196` satırda `≥ 0,05`) oldu. Tam seride (`2026-09-28–2026-12-14`, `3.209` satır) `479/1.480` eksik doldu. Model, girdi kuralları, resmî gölge kayıtları ve 5 Ocak 2027 ön kaydı değişmedi | Uygulama ancak 5 Ocak 2027 sonrası ayrı plan ve yeni değerlendirme dönemiyle düşünülür; sonuç sunumda kanıt olarak kullanılır | Kanıtlandı ve raporlandı (`tools/ml_daily_min_study.py` mevcut; `app/ml/` değişmedi) | `c75d991`; yerel rapor `artifacts/is_a_olcum_20261215/report.md` (Git dışı) |
| Tamamlandı (18 Aralık) | **Gölge Mod Ön İzleme (sunum/web ekranı).** PR-1 (`#5`, `b7e57be`, CI `49749553722` yeşil) ile `app/api/shadow_preview.py`, `GET /api/v1/products/{product_key}/shadow-preview`, OpenAPI sözleşmesi ve 22 test; PR-2 (`#6`, `0d81ded`, CI `49793944672` 4/4 yeşil) ile React `PredictionCard` ön izleme görünümü, `formatProbabilityPoints` ve Vitest testleri merge edildi (`5 Ocak 2027` kapısı ve `app/ml/` değişmeden). Yerel `web/` denetimleri (6/6, 88 test), canlı yerel web (`127.0.0.1:8504`), Tur 160 eşitlemesi ve 18 Aralık 09:38 `paket_20261218_093443` (`c8cc46cf…`) ile taze `Export → Prepare → Start` sonrası Docker teslim kopyası (`127.0.0.1:8503`) kabulü tamamlandı (**Teslim 18.12.2026 09.38** rozeti, `apple_iphone_15_128gb` için olasılık yüzdesi, `apple_iphone_15_pro_max_1024gb` için yetersiz veri gerekçesi ve kapalı resmî `/prediction` doğrulandı) | Tamamlandı; kapanış satırı sonraki gönderimde [geçmişe](docs/gecmis.md) işlenir | İki PR CI yeşil merge edilir (tamamlandı); canlı yerel web (8504, tamamlandı) ve Docker teslim kopyasında (8503, tamamlandı) `preview`/`insufficient_data` ve kapalı resmî `/prediction` doğrulanır | [Gölge ön izleme planı](docs/golge_onizleme_plani.md); `b7e57be`, `0d81ded` |
| Tamamlandı (16 Aralık) | **Test altyapısı — DB bağlantı hızlı başarısızlık (Fail-Fast).** `1f2ae41` (CI `49788137312` yeşil) ile `tests/conftest.py` (`_connect_test` + `_FAILED_TEST_CONNECTIONS`), `tests/test_database.py` (3 birim testi), `AGENTS.md` ve `docs/teknik.md` tamamlandı; yerelde `_test` DB ile `3.048` test (`1` sembolik bağ atlandı), `black`, `flake8` ve `doc_check` geçti | Tamamlandı; kapanış satırı [geçmişe](docs/gecmis.md) işlendi | Erişimsiz URL aynı oturumda tekrar denenmeden anında hata verir; yerel `_test` DB ile tam `pytest` temiz geçer ve CI yeşil olur | Kararlar [Bölüm 5'te](#5-kararlar); `1f2ae41` |
| Sunum ve teslim | **İş 8 — Sunum ve final teslim.** Biçim ve kitle belli (20 Kasım): slayt + Docker kopyasından canlı demo, teknik ekip; tarih bilinmiyor | Sunum tarihini ve kesin staj bitişini staj sorumlusundan öğrenme; 21–31 Aralık hazırlık. Tarih 5 Ocak'tan sonraysa kesin değerlendirme sonucu eklenir; önceyse resmî `/prediction` kapalı tutulup **Gölge Mod · Ön İzleme** kartı ve ara rapor anlatılır | Sunum, son veri paketi ve rehberle teslim tamamlanır | Kararlar [Bölüm 5'te](#5-kararlar); kullanım [teslim rehberinde](docs/teslim.md) |
| Geliştirme (Faz 1–4) | **Alıcı + Satıcı Karar Destek Platformu.** Faz 1 (PR #7, `894f1a4`, CI `50314569692` 4/4 yeşil) ve Faz 2 kod/CI/canlı yerel kabul (PR #9 `3dd8b7f`, CI `50743540467` 4/4 yeşil; PR #10 `f6f0767`, `main` CI `50749772034` 4/4 yeşil; PR #11 `3bedcfb` gölge ön izleme bellek önbelleği + `*99 TL` düzeltmesi, `main` CI `50773695393` 4/4 yeşil; yerelde `3.276 passed, 1 skipped`, `web/` 6/6 `108` test ve canlı `127.0.0.1:8504/satici` kabulü tamamlandı) bitti. Faz 3'ün 4 adımlı planı (Adım 3.1–3.4) ve 2 mimari kararı onaylandı, 22 Aralık'ta Adım 3.5 eklendi; Adım 3.1 (`715c86c` + CI düzeltmesi `84880f1`, CI `50986227615` 4/4 yeşil, canlı veritabanında `006` uygulandı) bitti; Adım 3.2 (portföy/uyarı/iş API ve izinli yazma, `3a05489`, CI `51003282843` 4/4 yeşil) bitti; Adım 3.3 (`app/worker/` iş kuyruğu süreci, `88f07c4`, CI `51021114073` 4/4 yeşil) bitti; Adım 3.4 (Portföyüm, "Telefon Ekle" ekranı ve worker'ın siteyle açılması, `2fe0867`, CI `51029521316` 4/4 yeşil) kod/CI olarak bitti; Adım 3.5 (portföy uyarılarının üretimi, `eb9dc9e`, CI `51049281524` 4/4 yeşil) kod/CI olarak bitti. **Faz 3 canlı yerel web kabulü 25 Aralık'ta tamamlandı:** siteden iPhone 18 Pro 256 GB eklendi (Tur 176, 8/8 fiyat); portföye kaydetme, düzenleme ve silme ile `competitor_below_target` uyarısının açılıp kendiliğinden kapanması görüldü. Kabulde bulunan iki eksik (yalnız seçilen depolamanın eklenmesi, pasif telefon mesajı) Claude Duet PR #12 ile giderildi (`e1542d3`); pasif telefon mesajı canlıda görüldü | Depolama sınırının ilk telefon eklemede canlıda görülmesi; isteğe bağlı Docker (`127.0.0.1:8503`) `/satici` kabulü ve Faz 4 (P10–P90 kantil ML) | Her faz test, OpenAPI/web denetimi ve CI yeşil merge ile tamamlanır; mevcut `app/ml/` ve 5 Ocak 2027 kapısı korunur | [Satıcı platformu planı](docs/satici_platformu_plani.md#5-faz-3--onaylanan-4-adımlı-uygulama-planı-21-aralık-2026); [araştırma raporları](docs/arastirma/satici_platformu/) |

5 Ocak raporunun koşulları sağlanırsa mevcut doğrulama komutuyla gösterim
ayrıca açılabilir. Koşullar sağlanmazsa kapalı kalır; yeni model/özellik
çalışması ayrı plan ve onay ister. İşletim/kabulde görülen hatalar için
hedefli bakım gerekebilir; gelecekte hiç kod değişmeyeceği varsayılmaz.

## 3. Ürün kapsamı ve kimlik kuralları

- Platformlar Trendyol ve Hepsiburada; kategori yalnızca yeni akıllı telefon.
  Etkin hedefler `config/discovery.json` dosyasındadır; güncel kapsam
  [README tablosunda](README.md#-güncel-kapsam) tutulur. POCO X5 Pro satılmadığı
  için kapalıdır.
- Kullanıcı `config/discovery.json` içinde marka (sitedeki marka etiketi; POCO
  ayrı marka) ve tam model yazar; gerekirse `exclude_terms` ve `network`.
  Yeni telefon için Python kodu değişmez, renk bağlantısı elle toplanmaz.
- **Ürün** = marka + tam model + depolama kapasitesi. iPhone 15 128 GB ile
  256 GB farklı `product_id` alır. Pro, Plus, Pro Max, Ultra, FE, mini, Edge,
  Air, 16e ayrı hedeflerdir. **RAM ve garanti türü ürünü bölmez**; bulunabilen
  RAM ve garanti yazısı raporda bilgi olarak tutulur.
- **Bağlantı** = ürünün bir sitedeki bir sayfası (genelde bir renk). Aynı renk
  ve kapasitenin farklı sayfaları ayrı bağlantı olarak izlenebilir. Katalog
  satıcı başına adres tutmaz.
- Aynı adı taşıyan farklı telefonlar hedefteki `exclude_terms` (başlıktan) ve
  `network` (sayfanın yapısal "Mobil Bağlantı Hızı" değerinden) ile ayrılır.
  4G hedefi: `model: "Redmi Note 14 Pro"`, `network: "4G"`,
  `exclude_terms: ["5G"]` → başlıkta veya özellikte 5G yazan sayfa dışlanır,
  gerisi (alanı boş olanlar dahil) 4G sayılır. Genel bir "5G ayrı model"
  kuralı bilinçli olarak yoktur.
- Trendyol'da hedef modelde açık 5G bulunurken ürünün yapısal ağ özelliği açık
  4G/4.5G diyorsa sayfa `identity` ile reddedilir (keşif ve scraper aynı ortak
  kontrolü kullanır). Eksik/tanınmayan ağ alanı yeni sınıflandırma üretmez;
  5G'siz modelden 4G çıkarılmaz.
- Yenilenmiş, ikinci el, teşhir, yurt dışı sürüm, aksesuar ve "Yenilio
  (Outlet) A/B/C Kalite" başlıklı ürünler reddedilir.
- Keşif ve scraper aynı kimlik kuralını kullanır (`app/scraper/parsing.py →
  identify`): model, kapasite (yapısal veri + başlık; çelişki reddedilir; TB
  desteklenir) ve dışlanan ifadeler birlikte doğrulanır.
- Trendyol'da bağlantının rengi sayfanın renk seçicisindeki addır (varyant
  listesi); satıcının "Renk" özelliği yalnız yedek olarak kullanılır. Otomatik
  kabul de rengi bu addan okur; seçici adı varken satıcının genel rengi ve
  JSON-LD'deki kapasite yazan değer çelişki sayılmaz.
- Fiyat karşılaştırması aynı `product_id` içindeki takip edilen teklifler
  arasındadır; farklı kapasiteler karşılaştırılmaz.

Ayrıntılı kurallar: [teknik rehber, Kimlik kuralları](docs/teknik.md#kimlik-kuralları).

## 4. Mimari ve veri kararları

### Mimari

- Modüler yapı: scraper, keşif, kalıcılık, API/ekran, ML ve teslim ayrı
  sorumluluklardır; dosya sınırı tek sorumluluğa göre belirlenir.
- Pazaryeri HTTP istekleri yalnız `app/scraper/http.py` üzerinden, `curl_cffi`
  ve `impersonate="chrome120"` ile yapılır. Playwright, Selenium, `requests` veya
  pazaryeri için `httpx` kullanılmaz. İki istisna, `app/ui/api_client.py` ve
  `app/web_gateway.py`, HTTPX ile yalnız sabit `http://127.0.0.1:8000` yerel
  API adresine gider.
- HTTP katmanı: izinli alan adları, zaman aşımı, sınırlı tekrar, 3 sn istek
  aralığı, yönlendirme kontrolü, 8 MB yanıt sınırı, istek bütçesi;
  401/403/418/429 `blocked` sayılır, veri uydurulmaz, engel aşılmaz (vekil
  sunucu, adres döndürme, tarayıcı otomasyonu yok).
- Web ağ geçidi (`app/web_gateway.py`): tarayıcı tek adresle konuşur; izinli
  API yolları HTTPX ile sabit `127.0.0.1:8000`'e iletilir, gerisi derlenmiş
  `web/dist`'ten sunulur. Bu bilgisayarda `127.0.0.1:8504`'te, Docker'da
  konteyner içi 8501'de çalışır (4 Aralık).
- Scraper sözleşmesi `fetch(listing) -> PriceObservation`; platforma özgü işler
  `get_product_data` içindedir. Yeni site mevcut scraper'a koşul eklenerek değil
  kendi modülüyle eklenir.
- Keşif scraper'dan ayrıdır: keşif bağlantı bulur, scraper fiyat ve stok okur.
  Scraper/keşif içinde SQL veya ML yapılmaz. Scraper ile veritabanını yalnız
  toplama turu (`app/collection`) bağlar; SQL `app/database` içindedir.
- Siteye giden bütün girişler (tur, keşif, Cimri alımı, canlı kontrol araçları)
  ortak dosya kilidini (`data/scrape.lock`) paylaşır; aynı anda iki süreç siteye gitmez.
- Yerel API ve ekran: yalnız bu bilgisayarda (`127.0.0.1`); API ayrı salt okunur
  veritabanı hesabıyla (`API_DATABASE_URL`, `fiyat_takip_api`) 1–4 bağlantılık
  havuzdan okur; arayüz veritabanına doğrudan bağlanmaz. Veritabanı
  sorgularında sunucu tarafı önbellek yoktur; değişmez (SHA-256 mühürlü)
  gölge kayıt dosyaları `app/api/shadow_preview.py` içinde dosya imzasıyla
  (`st_size` + `st_mtime_ns`) süreç belleğinde önbelleklenir (21 Aralık).
  Başarılı `/api/v1` cevapları zayıf ETag ve `Cache-Control: no-cache` ile
  koşullu GET'e (`304`) izin verir (2 Aralık). Ekran 30 sn'de bir yenilenir,
  18 saatten eski fiyat uyarılır.

### Fiyat ve stok

- Para TRY kuruş cinsinden tam sayıdır (5724900 = 57.249,00 TL); zamanlar UTC.
  Veri Pydantic V2 strict ile doğrulanır.
- **Güncel fiyat** = sayfada gösterilen koşulsuz indirimli fiyat. Trendyol'da
  `discountedPrice` ile `sellingPrice`'ın küçüğü; Hepsiburada'da
  `discountedPrice`, yoksa `price`. Adet/sepet/kupon koşullu indirimler dahil
  değildir.
- **Üstü çizili fiyat** = sayfada çizili görünen fiyat; güncel fiyattan büyük
  değilse `null`. İndirim tahmininin referansı değildir.
- Her sayfa için yalnızca seçilen (en ucuz uygun) teklif döner; fiyat, satıcı,
  puan ve stok aynı tekliften alınır. Eşitlikte satıcı adına göre karar verilir.
- **Tükendi** yalnızca açık stok sinyaliyle verilir (Trendyol: sayfadaki uygun
  teklifler açıkça stok dışı; Hepsiburada: satıcı listesinde satılabilir teklif
  yok). Ağ/ayrıştırma hatası, engellenme ve çelişkili yanıt Tükendi değildir.
- **Kritik Stok** yalnızca açık kaynak sinyaliyle verilir; bu sinyal yalnız
  Trendyol'da vardır.
- İki tur ancak ürünün **cevap veren sayfa kümesi** aynıysa karşılaştırılır;
  hata cevap değildir, Tükendi gerçek cevaptır. Böylece okuma hatası sahte fiyat
  düşüşü üretmez.

### Katalog

- `config/discovery.json` kullanıcıya, `config/catalog.json` keşfe aittir.
- Kimlikler değişmez, yeniden kullanılmaz; görülmeyen kayıtlar silinmez.
  Tekrar çalıştırma çift kayıt üretmez.
- Katalogla çelişen aday yazılmaz, `catalog_conflict` olarak raporlanır;
  diğer geçerli adaylar eklenir.
- Katalog kilit altında yeniden okunur ve atomik olarak yazılır; `--dry-run`
  kataloğa yazmaz. Kısmi taramada doğrulanmış yeni kayıtlar eklenebilir.
- `complete` yalnızca kullanılan kaynakların tarandığını ifade eder; bütün
  pazaryerinin bulunduğunu kanıtlamaz.
- **Otomatik güvenli kabul:** haftalık keşif, aynı ürün koduna bağlı yeterli
  kimlik kanıtı (model, marka, kapasite, renk, yeni telefon kategorisi,
  NewCondition, gerekiyorsa ağ) bulunan adayları kendiliğinden kataloğa ekler.
  Eksik veya çelişkili adaylar gerekçeyle dışarıda kalır; süre dolması kabul
  nedeni değildir; stoksuzluk tek başına ret nedeni değildir.
- Etkin, tanımlı hedeflerin doğrulanan yeni kapasiteleri yeni ürün oluşturabilir;
  tanımlanmamış marka/model oluşturulmaz.
- Kalıcı kaldırılan bağlantının eski ürün bağı `config/discovery.json`
  `retired_listing_bindings` içinde korunur. Tam yeni kanıtla yalnız eski
  ürününe, eski `listing_id` ile dönebilir; başka ürüne taşınamaz. Katalogda
  bulunan pasif kayıt kendiliğinden açılmaz.
- Katalog Git'te kalır; otomatik eklemeler yerelde birikir, commit/push ayrı
  kullanıcı onayı ister. Otomatik Git işlemi yoktur.

## 5. Kararlar

Kalıcı kararlar, tarih ve kısa gerekçeyle. Kararın uygulanış ayrıntısı teknik
rehberde, o günkü tartışması arşivdedir.

Tarihli satırlardaki bölüm ve sıra adları kararın verildiği planı anlatır.
Bugünkü adım dizini [tamamlanan uygulama adımlarında](#tamamlanan-uygulama-adımları),
açık işler [güncel takip tablosundadır](#güncel-takip-tablosu).

| Tarih | Karar | Gerekçe |
|---|---|---|
| 24–25 Eylül | Trendyol model filtresi kullanılmaz; filtreler yalnız daraltma içindir, kimliği bizim kontrolümüz belirler. | Satıcı girişli, güvenilmez (iPhone 16e sayfaları "iPhone 16" etiketli); hiçbir marka 20 sayfa sınırına yaklaşmadı. |
| 24–25 Eylül | Güncel fiyat, sayfadaki koşulsuz indirimli fiyattır; birleştirme çakışmasında yalnız çakışan aday atlanır. | Kullanıcının tarayıcıda gördüğü satın alınabilir fiyat. |
| 27 Eylül | RAM ve garanti türü ürünü bölmez; yurt dışı sürümler ürün adından tanınıp kapsam dışı bırakılır. | Aynı kapasitenin farklı RAM'li sürümü görülmedi, satıcı girişleri tutarsız; garanti alanı güvenilmez (yurt dışı sürümde "Apple Türkiye Garantili" yazıyordu). |
| 27 Eylül | 4G/5G: başlıkta veya özellikte 5G yazan sayfa 5G, gerisi 4G (`network` + `exclude_terms`). | Alanı boş, başlıksız bir 5G sayfasının 4G'ye girme riski kabul edildi. |
| 27 Eylül | Trendyol rengi renk seçicisindeki addır (dili karışık, çevrilmez); POCO ayrı marka; reklam kartlarından doğan `count_mismatch` için kod değişikliği yok. | Kaynakta görülen gerçek davranış. |
| 28 Eylül | Veritabanı: PostgreSQL 17, `psycopg` 3 + ham SQL + numaralı migration, ORM yok; kullanıcının Windows bilgisayarı; günde 2 tur (10:00, 22:00); kaçan tur açılışta bir kez telafi edilir. | Kuralların veritabanında (CHECK, kısmi benzersizlik) garanti edilmesi; kullanıcının önceki deneyimi. |
| 28 Eylül | Her tur × sayfa için yalnız seçilen teklif saklanır; tek sonuç tablosu `listing_checks`; eski canlı kontrol çıktıları veritabanına aktarılmaz; elle veri eklenmez. | Satıcı bazlı geçmiş bilerek toplanmıyor; izlenemeyen eski çıktıların yanlış veri riski. |
| 30 Eylül | Cimri'nin erişilebilen bir yıllık geçmişi bir defa alınır, ayrı `market_history` tablosunda saklanır; amaç ML eğitimi. Seriler birleşmez; düzenli Cimri toplaması yapılmaz. | Kendi geçmişimiz geriye dönük toplanamaz; küçük kapsam farkları bu amaç için kabul edildi. Akakçe ilk örnekte HTTP 403 verdi. |
| 1 Ekim | Tur sonunda yalnız `network` hatası alan sayfalar bir kez yeniden okunur; ardışık 5 hatada durulur; 5xx ayrı kod almaz, `network` sayılır; `blocked` yeniden denenmez. | Bağlantı kopmaları tur içinde geri geliyordu (28 Eylül: 47 sayfa). |
| 6 Ekim | Toplama GitHub'ın bulut makinelerine taşınmaz (şimdilik). 22 Ekim denemesi aynı sonucu verdi. | Bulut denemesinde Trendyol HTTP 403 verdi; engel aşılmaz. |
| 6–7 Ekim | Kimlik kuralı değişiklikleri canlıda görülen gerçek örnek ve regresyon testi ister. Bakım 2, 4 ve 5'in önleyici düzeltmeleri için kullanıcı her maddeye ayrı istisna verdi; istisna diğer maddelere taşınmaz. | Yanlış ürün eşleşmesi sessiz veri bozulmasıdır. |
| 8 Ekim | Cimri grafiğinde aynı gün tabloda fiyat yoksa sayısal sıfır eksik (NULL) okunur, tabloyla çelişirse reddedilir; son günün fiyatı sayfadaki ilk teklif fiyatıyla değiştirilir (Cimri'nin kendi grafiği gibi). | Gerçek yanıtlar ve Cimri'nin grafik kaynak kodu incelendi. |
| 9 Ekim | API/ekran yalnız yerel; ayrı SELECT hesabı; HTTPX istisnası yalnız yerel istemci; 1–4 bağlantılık havuz; 30 sn yenileme, önbellek yok; 18 saatten itibaren eski veri uyarısı. İstatistik eşikleri: dip için 30 gün, değişkenlik için en az 14 geçiş/7 İstanbul günü, geçiş aralığı en çok 18 saat. Oran sınırlandırma (SlowAPI) dış erişim açılmadan önce ele alınacak. | Tek kullanıcı, yerel kullanım; eşikler proje kararıdır, evrensel yeterlilik iddiası değildir. |
| 13 Ekim | "Yenilio + (Outlet) + A/B/C Kalite" başlıklı ürünler kapsam dışı. | Gerçek kaynakta yenilenmiş kategorisinde oldukları görüldü. |
| 14 Ekim | Trendyol'da açık 5G model + açık 4G ürün özelliği → `identity`. | Gerçek örnek: 797850359. |
| 14 Ekim | Yeni keşif adaylarını tek tek tarayıcıda doğrulatmak rutin iş değildir; yerine yeterli kanıta dayalı otomatik kabul gelir. Her commit/push için ayrı açık onay gerekir; genel gönderim yetkisi yoktur. | Elle kontrol gün sürüyordu; gönderim kontrolü kullanıcıda kalmalı. |
| 16 Ekim | Başka modele dönen bağlantı (HBCV00008BCY51, S25 512 GB → S25+) pasife alınmak yerine katalogdan çıkarıldı; ürün ve geçmişi korunur. | Kullanıcı tercihi; kimlik bağı `retired_listing_bindings`'te korunuyor. |
| 19 Ekim | Cimri'den yeni alım/aktarım yapılmadı; mevcut kayıtlar korunur. 23 Ekim kararıyla değişti. | Resmî belgelerde projeye uygun kullanım doğrulanamadı; iki ürünün doğru Cimri sayfası bulunamadı. |
| 19 Ekim | Cimri geçmişi eksik diye ürün katalogdan çıkarılmaz; yeterli verisi olmayan ürün ileride ML tahmini dışında tutulur. | Kendi toplama verimiz ayrı değerlendirilir. |
| 19 Ekim | ML örnek kuralları: ürün başına günde bir örnek; kendi verimizde başlangıç fiyatı 22:00 turunun ürün minimumu, gelecek gün sonucu iki turda gözlenen minimum; 30 gün geçmiş + 7 gün gelecek; hedef `100 × gelecek_minimum ≤ 95 × başlangıç`; eksik etiket NULL; zaman bölümleri %70/%15/%15. | Bakım 5 veri denetimi; API gösterge eşikleri ML şartı sayılmaz. Örnek uygunluğu ve kapsam kuralı 28 Ekim kararlarıyla değişti. |
| 19 Ekim | 10:00 ve 22:00 turları korunur; sabah turunun katkısı veri birikince ölçülür. Tek tura geçiş ayrıca planlanır. | Sabah görülen düşük fiyat akşama kadar kaybolabilir; günlük örnek tek ölçüm gerektirmez. |
| 19 Ekim | Sürekli işletim, ML eğitiminden önce ayrıca planlanacak. | Bilgisayar uyuyunca/kapanınca turlar kaçıyor. |
| 19 Ekim | Haftalık keşif otomatik güvenli kabul moduna alındı (Bölüm 4, Katalog). | Kullanıcının ayrı katalog/otomasyon kabulü. |
| 20 Ekim | Test düzeni: canlı kontrol/denetim araçları `tools/` klasörüne taşınır; 29 Eylül'deki Cimri/Akakçe araştırma aracı (`market_history_probe`) ve testleri kaldırılır, görevini `python -m app.market_history capture` yapar; bulut deneme iş akışı korunur; Adım 3'ün her alt adımı ayrı commit. | Kullanıcı seçimi. |
| 22 Ekim | Otomatik kabulde Trendyol rengi renk seçicisindeki addır; seçici adı varken satıcının "Renk"i ve JSON-LD rengi karşılaştırılmaz, kapasite yazan değer renk sayılmaz. Hepsiburada değişmez. 25 Ekim keşfinden önce devreye alınır. | 19 Ekim raporu: 44 doğru Trendyol sayfası yalnız bu yüzden reddedilmişti; 109 sayfanın hepsinde seçici adı var ve hiç çelişmiyor. Değişiklik yalnız renk etiketini etkiler, ürün kimliğini değil. |
| 22 Ekim | Adım 4 kapsamı: katalog yazıcıları, zamanlanmış çalışma kopyası ve Cimri'nin kullanılmayan yolları sadeleşir; keşifteki eski kimlik kontrolü Adım 5'e taşınır; API'nin istek başı denetimi ve katalog okuma olduğu gibi kalır. | İnceleme: eski kimlik kontrolü ölü kod değil (rapor gerekçesi, Hepsiburada varyant kuyruğu); diğer iki madde gerekçesiyle "Bilerek değiştirilmeyen davranışlar"da. |
| 22 Ekim | Test dosyaları birbirinden içe aktarma yapmaz (bir test denetler); ortak fixture ve yardımcılar `tests/support/`'tadır. Yalnız `test_discovery.py` bölünür; tek konulu büyük dosyalar (toplama, Cimri, veritabanı) bölünmez. | Bölme, konu karışık olduğunda testi bulmayı kolaylaştırır; tek konulu dosyada yalnız dosya sayısını artırır. |
| 22 Ekim | Sürekli işletim için GitHub Actions + bulut PostgreSQL yolu kullanıcı isteğiyle yeniden sınandı ve kapandı: Hepsiburada okundu, Trendyol okunmadı. Toplama GitHub'a taşınmaz; engel aşılmaz. | `bulut-deneme.yml`: ilk denemede ürün verisi olmayan sayfa, teşhisli denemede HTTP 403 ve Cloudflare çerezleri; aynı iki sayfa aynı sabah evden okunmuştu. Sorun okuma kodunda değil, erişim engelinde. |
| 22 Ekim | Sürekli işletim: dizüstü sürekli açık kalır (prizde, oturum açık, ekran kilitli, kapak kapalı); prizdeyken kapak kapanınca uyumaz. Görevler ve 10:00/22:00 düzeni değişmez. 4 Kasım'da kullanıcı bilgisayarı geceleri çoğu zaman kapattığını, bazen açık bıraktığını bildirdi; karar fiilî durumla örtüşmüyor, güç ayarlarına yeni müdahale kararı yok. | Trendyol yalnız ev internetinden okunuyor; kullanıcı yeni cihaz alamıyor, eski cihazı yok. Uyku ve hazırda bekletme prizde zaten kapalıydı. |
| 23 Ekim | Cimri'den son bir defalık alım yapılır ve Cimri geçmişi ML eğitiminde kullanılır. Alım mevcut güvenli yolla (`python -m app.market_history capture`), kullanıcının terminalinden ve ayrı onayla, ML hazırlığına başlarken yapılır; sonrasında yalnız kendi verimiz birikir. Düzenli Cimri toplaması yine yoktur. | Kullanıcı kararı: proje yayınlanmayan bir staj projesi; Cimri'ye yazılan e-postaya yanıt gelmedi. Kullanım uygunluğu resmî olarak doğrulanmadı; bu bilinen sınır olarak kalır. |
| 26 Ekim | Galaxy S25 256 GB'ın `hepsiburada_hbcv0000atwvmc` bağlantısı kullanıcı onayıyla pasife alındı; katalog kaydı ve geçmişi korunur. | Tur 43–54'te kapasite doğrulanamadı; kullanıcının ekran görüntüsünde satış kapalı ve görünen bölümde kapasite yok. Ürün diğer bağlantılarıyla izleniyor. |
| 26 Ekim | Adım 5.2 davranışı koruyarak uygulanır: kullanılmayan aday üretimi kaldırılır; kabul kuralları, ayrıntılı retler ve Hepsiburada seçenek taraması korunur. | Kullanıcının kapsam seçimi ve uygulama onayı; eski yolun tamamını kaldırmak tarama kapsamını değiştirebilirdi. |
| 20 Ekim | Proje yapısı sadeleştirilecek (Bölüm 8). Plan, rehber ve kurallar yeniden düzenlenir; önceki "plan baştan yazılmaz" kuralı kaldırıldı, eski hâller arşivde. `app/market_history` kodu korunur; Git dışı inceleme kanıtları silinmeden proje dışına taşınır; renk kuralı Adım 5'te ele alınır. | Belgeler günlüğe dönmüştü (plan 374 KB, rehber 312 KB); karmaşa yönetimi zorlaştırıyordu. |
| 26 Ekim | Ekranın sıfır fiyat farkı ve satıcı bağlantısı iyileştirmeleri tek paket/commit olacak. Sıfır fark gri ve oksuz; doğrulanmış satıcı adresi yoksa açıklamayla ürün sayfası açılır. | Kullanıcının birlikte uygulama ve gösterim tercihleri; fiyat ve kabul kuralları korunur. |
| 26 Ekim | Geliştirme sırasından önce 18 oturumluk proje mühendisliği öğrenme turu yapılır; temelden, 20–30 dakikalık tek konularla, kod ve sistem değişikliği olmadan ilerlenir. | Kullanıcı projeyi pekiştirerek öğrenmek istiyor; otomatik görevler sürer, bekleyen dört işe turdan sonra dönülür. Sırası 27 Ekim kararıyla değişti. |
| 27 Ekim | Öğrenme turu geçici olarak beklemeye alınır; Claude araştırması için ML promptu tekrar hazırlanır. | Kullanıcı araştırmayı başlatmak istiyor; öğrenme programı ve geliştirme sırası korunur, kod/eğitim/alım başlatılmaz. |
| 27 Ekim | Kalan sıra: ekranın canlı kontrolü → ML raporlarının incelenmesi → öğrenme turu (Oturum 2'den) → son Cimri alımı → ML hazırlığı. | Kullanıcı öğrenmeyi ML modeline geçmeden önce tamamlamak istiyor; Cimri alımı 23 Ekim kararı gereği ML hazırlığına başlarken yapılır, tur bu ikisini ayırmaz. Sırası 28 Ekim kararıyla değişti. |
| 27 Ekim | Trendyol'da ana satıcının teklif adresi, kaydındaki satıcı kimliğinden üretilir. Önce canlı kanıt (kimlik alanı var mı, adres tarayıcıda o satıcıyı açıyor mu), sonra gerçek örnekli regresyon testiyle kod; uygulama planı ve gönderim ayrı onaylanır. | Tur 57'de 106 Trendyol fiyatının yalnız 3'ü adres aldı: ana satıcının kaydında satıcıya özel adres yok ([teknik rehber](docs/teknik.md#satıcı-teklifinin-adresi)). Kullanıcı özelliği bir kerede tamamlamak istiyor. |
| 28 Ekim | Öğrenme turu ML raporlarından önce yapılır. Kalan sıra: öğrenme turu (Oturum 2'den) → ML raporlarının incelenmesi ve ML planı → son Cimri alımı → ML hazırlığı. | Rapor incelemesi ML planına dönüşecek; kullanıcı kararları sistemi ve temel kavramları öğrendikten sonra vermek istiyor. Rapor, Cimri alımı ve ML hazırlığı art arda kalır. Oturum 17 kavramsal anlatılır. Aynı gün sonraki kararla değişti. |
| 28 Ekim | Öğrenme turu pasife alınır ve iş sırasından çıkar; kullanıcı istediğinde Oturum 2'den döner. Kalan sıra: ML raporlarının incelenmesi ve ML planı → son Cimri alımı → ML hazırlığı. | Kullanıcı projede ilerlemeyi öne alıyor; turun ML hazırlığından önce bitirilmesi şartı kalktı. |
| 28 Ekim | ML model yapısı: bütün ürünlerin satırlarını kullanan ortak model; ürün başına model yok. LightGBM baştan seçilmez: önce basit referanslar (sabit oran, basit kural, lojistik regresyon) kurulur, LightGBM ancak onları geçerse seçilir. Ürün kimliği sayı olarak verilmez; kategori olarak mı verileceği yoksa hiç mi verilmeyeceği ablasyonla belirlenir. Marka/aile bazlı model sonraki deneydir. | Cimri'de ürün başına ortalama ~31 olumlu örnek var, bazı ürünlerde 0–1. Ortak modeli literatür destekliyor (Montero-Manso & Hyndman 2021, M5); tek test dönemiyle model seçmek yanıltıcı (Ma & Fildes 2022). [Araştırma raporları](docs/arastirma/asama_08_ml/) ve kaynak denetimi. |
| 28 Ekim | Cimri ve kendi verimizin ML'deki rolü: model Cimri'de, yalnız iki kaynakta da hesaplanabilen girdilerle eğitilir ve seçilir. Kendi verimiz yalnız değerlendirme ve yeniden kalibrasyon için kullanılır (gölge mod: tahmin kaydedilir, gösterilmez). Kaynak bilgisi girdi olmaz; aynı ürün ve gün iki kaynaktan eğitime girmez; örtüşen günlerde iki kaynağın fiyat ve etiket uyumu ölçülür. | Ölçümler farklı: Cimri değeri Cimri mağazalarının günlük en düşüğüdür (`minPrice`; saati ve mağaza kümesi bilinmiyor), bizimki iki pazaryerinde 22:00 başlangıcıdır. Kendi verimiz eğitime yetmiyor. 30 Eylül (seriler birleşmez) ve 23 Ekim (Cimri eğitimde kullanılır) kararlarıyla uyumlu. |
| 28 Ekim | ML örnek uygunluğu: satır, sonucuna bakılmadan yalnız gözlem durumuna göre alınır. Gelecek 7 günün en az 6'sında fiyat gözlenmiş olmalı (gözlenen günlerde düşüş 1, yoksa 0; daha azsa NULL). Başlangıç günün 22:00 turundaki fiyattır; yoksa satır oluşmaz. Ürünün ilk gözleminden en az 30 gün geçmiş olmalı; aradaki eksik günler satırı atmaz, eksik gün oranı girdi olur. Bütün sayfaları Tükendi olan gün gözlenmemiş sayılır. Sıkı "37 günün hepsi kusursuz" kuralı duyarlılık analizi olarak kalır; hazard modeli ve eşik denemeleri sonraya bırakılır. | 28 Ekim salt okunur sayımı: 30 günün 9'unda tam iki zamanında tur yok; kusurlar bütün ürünleri vuruyor, sayfa hatası nadir (ürün×tur %97,5 hatasız). Sıkı kural kendi verimizde pratikte satır vermiyor ve yalnız sakin dönemleri bırakıyor. Sonuca göre seçim olumlu oranı şişirirdi. |
| 28 Ekim | ML kapsam kuralı: kendi verimizde birincil hedef `y_sabit`, yani gelecek minimumu yalnız başlangıçta takip edilen sayfalardan alınır. Sonradan eklenen sayfa satırı atmaz ve sahte düşüş üretmez; pasife alınan sayfa o günden sonra gözlenmemiş sayılır. Bütün izlenen sayfalardan hesaplanan `y_izlenen` ikincil rapordur; geçmişteki kapsam değişimi satırı atmaz, raporda izlenir. Cimri'de yalnız Cimri ürün kimliği değişimi satırı atar. | Keşif 43 sayfa ekledi, 60 ürünün 21'i etkilendi ve haftalık keşifle sürecek. Yeni ucuz sayfanın getirdiği düşüş gerçek indirim değildir. |
| 28 Ekim | ML ilk girdileri (yalnız 22:00 turunun bitişinde bilinen bilgi): son 1/7/14/30 gün fiyat değişim oranları; bugün / son 7 ve 30 günün en düşüğü; bugün / 30 gün ortalaması; 30 gün oynaklığı ve değişim sayısı; son ≥%5 düşüşten geçen gün (geçmiş fiyattan); haftanın günü; marka, aile, segment ve kapasite (kategori); geçmiş gün sayısı ve eksik gün oranı. "Ay" yalnız ablasyonda denenir. Kampanya takvimi, kur, enflasyon ve çıkış tarihi sonraya kalır. Stok, sayfa sayısı ve tur içi fark ilk modele girmez. Gelecek penceresine ait hiçbir bilgi girdi olmaz; TargetEncoder kullanılmaz. | Oranlar farklı fiyat düzeylerini karşılaştırılabilir yapar. Bir yıllık Cimri'de her ay bir kez geçer, "ay" ezbere yol açar. Kampanya tarihi ilan tarihi tutulmadan sızıntıdır. Stok ve sayfa bilgisi Cimri'de yok (Cimri'de eğitim kararı). sklearn 1.9.1 TargetEncoder zaman sıralı bölücüyü kabul etmiyor (her örnek doğrulamada tam bir kez olmalı). |
| 28 Ekim | ML bölme ve sızıntı: zaman sıralı %70/%15/%15 ve purge korunur; son %15 test, bütün seçimler dondurulduktan sonra tek kez kullanılır. Model seçimi ilk %85 içinde en az 4 ileri yürüyen katla yapılır (genişleyen eğitim, aylık doğrulama). Bütün ürünler aynı tarihte kesilir; kalibrasyon modelin eğitilmediği dilimde, ön işlemler yalnız eğitim kısmından öğrenilir. | Ardışık günlerin 7 günlük gelecekleri 6 gün ortaktır; rastgele bölme cevabı sızdırır. Tek dönemde iyi sonuç şans olabilir (Ma & Fildes 2022). Kampanya günleri bütün ürünleri birlikte etkiler. |
| 28 Ekim | ML başarı ölçütü: referans basamakları R0 (sabit oran), R1 (dipten uzaklık kovalarına göre basit kural), R2 (lojistik regresyon). LightGBM, R2'yi PR-AUC'de tarih bloklu bootstrap güven aralığıyla geçerse ve kalibrasyondan sonra Brier ile log loss'ta R2'den kötü değilse seçilir. Raporlananlar: PR-AUC (taban oranla), Brier, log loss, Brier skill, güvenilirlik diyagramı; marka ve ürün kırılımı (5'ten az olaylı hücre "yetersiz"); "yanlış bekle" TL kaybı ikincil rapor. | Olumlu oran ~%10; "hiç düşmez" diyen model %90 doğru görünür. PR eğrisi dengesiz veride ROC'tan bilgilendiricidir (Saito & Rehmsmeier 2015). Ardışık günler bağımsız değildir. Yalnız sabit referansı geçmek düşük bir çıtadır. |
| 28 Ekim | ML gösterim kapısı: Cimri deneyi (gösterim yok) → kendi verimizde gölge mod (tahmin kaydedilir, gösterilmez) → olasılık ekrana ancak gölge modda en az 60–90 günlük, bir kampanya ve bir sakin dönem içeren dönemde en az 30 farklı düşüş olayı, Brier skill > 0 ve büyük kalibrasyon sapması olmamasıyla çıkar. Ürün bazında geçmiş 30 günden azsa, son 14 günde eksik gün %30'u aşıyorsa veya ailesi eğitimde hiç görülmediyse "yetersiz veri" gösterilir. Ekran, olasılığın takip edilen sayfalara ve hangi 22:00 fiyatına göre olduğunu yazar. Model kaydı, yeniden eğitim ve geri alma ML hazırlığı planında. | Cimri'deki iyi sonuç, farklı ölçüm ve kapsam yüzünden kendi verimizde doğrulanmadan yeterli değildir. Eşikler proje tercihidir; gölge mod için 4 Kasım kararıyla sabitlendi. Kullanıcı bedeli kabul etti: ekranda olasılık en erken birkaç ay sonra çıkar. Sayımın başlangıcı 2 Kasım kararıyla değişti. |
| 28 Ekim | Son Cimri alımı Kasım başında, aktarım çakışması ve eşleştirme ön koşulları çözülünce yapılır; kalan sıra değişmez. Cimri serisi 9 Ekim 2025'ten alım gününe kadar uzanır (grafik alım gününden geriye en çok 366 gün verir); alım günü yarım gündür. | Kullanıcı projeyi bir ay bekletmek istemiyor. Bilinen bedel: Kasım 2026 kampanyaları Cimri verisine girmez; kendi verimizle örtüşme ~5 hafta kalır. |
| 28 Ekim | Cimri aktarımında yarım gün kuralı: günü, alım anının İstanbul tarihine eşit olan değer yarım gündür. Ortak günde yarım gün farkı çelişki sayılmaz; ilk satır korunur, fark raporlanır, ürünün yeni günleri eklenir. Tam gün farkı ve Cimri kimliği farkı çelişki kalır. Şema ve "kayıt değişmez" koruması değişmez. ML yarım günü gözlenmemiş gün sayar. | 8 Ekim satırları alım gününün 16:00 değeridir (57 satır, 5'i boş); gün sonu değeri farklı gelirse ürün tümden reddedilirdi. 8 Ekim alımları arasında 19.292 geçmiş gün değeri değişmedi. Arşivdeki 13:51 alımının önizlemesi eski kodla S24 256 GB'ı reddetti (çıkış 2), yeni kodla 1 yarım gün farkı raporladı (çıkış 0). Kullanıcı tabloyu değiştiren migration yerine bu yolu seçti. |
| 28 Ekim | Cimri eşleştirmesi 58/60: Galaxy S24 FE 128 GB, ana sayfası (`a2372356868`) ile eklenir; kimliğini son alımın kendi kontrolleri doğrular, tutmazsa ürün aktarılmaz. Galaxy S25 512 GB ve Redmi Note 14 Pro 5G 256 GB eşleştirmesiz kalır; yerlerine başka kapasite veya model konmaz. Ayrı doğrulama alımı yapılmaz. | Web aramasında S24 FE 128 GB için S25 128 GB ile aynı kalıpta ana sayfa bulundu; diğer ikisi için yine yalnız başka ürünlerin sayfaları çıktı. S25 512 GB'ın katalogda sayfası yok. Üç ürünün ailesi Cimri'de olduğu için ML engellenmez. |
| 28 Ekim | Kasım başındaki alımı beklerken önce E8DHJL kararı verilir, ardından ML hazırlığı (kalan sıra 4) mevcut Cimri verisiyle (9 Ekim 2025–8 Ekim 2026) planlanır. Alım gelince aynı adımlar uzatılmış veriyle yeniden çalıştırılır. | Kullanıcı projenin beklemesini istemiyor; model kararı gereği Cimri'de eğitilecek, mevcut bir yıllık veri hazırlığa başlamaya yeter. Sırası 2 Kasım kararıyla değişti. |
| 28 Ekim | `hepsiburada_hbcv0000e8dhjl` (Redmi Note 13 Pro 5G 256 GB) olduğu gibi katalogda kalır ve izlenir. | Başlık ve varyant 256 GB/8 GB RAM (512 GB sürüm 12 GB RAM). Fiyatı 20.999–23.999 TL (ortası 21.999) ile diğer 256 GB sayfalarıyla aynı aralıkta; 512 GB ürünün en ucuzu 23.999–25.999 TL. 26 turda hiç en ucuz sayfa olmadı. Ana kayıttaki 512 GB alanı satıcı hatası sayıldı; kesin kanıt değildir. |
| 28 Ekim | ML hazırlığının yapısı: hesaplama yeni `app/ml` paketinde (seriler, etiketler, girdiler, bölme, ölçütler, modeller, deney), SQL `app/database/ml_data.py`'de, komut `python -m app.ml`. Gerçek DB okuma hesabıyla bir kez parmak izli görüntü dosyasına okunur; etiket ve deney bu dosyadan ağsız çalışır. Kütüphaneler: numpy, scikit-learn, LightGBM (yeni `ml` grubu, kesin sürümler); pandas yok. Kendi verimizde gelecek gün, başlangıç sayfalarından o gün planlananların hepsi cevap verdiyse gözlenmiş sayılır. Adımlar 4.0–4.6 (Bölüm 9), her biri ayrı commit ve onay. | Mevcut klasör düzeni ve sorumluluk sınırları korunur. Görüntü dosyası aynı veriyle aynı sonucu verir ve testler DB istemez. Hata veren ucuz sayfa gerçek düşüşü saklayamaz. |
| 2 Kasım | 4.2 uygulama planı onaylandı: eksik diğer dilim varken tek sağlam tur gelecek günü sağlayabilir; günü aşan tur kendi diliminde eksik sayılır ve başka güne taşınmaz; başlangıç akşamında ürünün bütün planlanan sayfaları cevap vermelidir. 30 gün başlangıç dahil sayılır, eski sıkı çapraz kontrolde Cimri yarım gün maskesi iki tarafa da uygulanır. | Gözlenen minimumun anlamı korunur; kısmi akşam cevabının yanlış yüksek başlangıç üretmesi önlenir. Ayrıntılı bugünkü davranış teknik rehberde. |
| 2 Kasım | 4.3 uygulama planı onaylandı: fiyat değişimleri logaritmik oran, son ≥%5 düşüş ardışık takvim günleri arasındaki düşüş, aile nesil ve segment sürüm olacak. Girdiler etiketten bağımsız, eksikler NULL; ay ve ürün anahtarı çekirdek dışında tutulur. | Gelecek bilgisi karışmadan iki kaynakta ortak girdiler hazırlanır; formül ve sınırlar teknik rehberde sabittir. |
| 2 Kasım | Kalan sıra: bekleyen kayıt (1 Kasım keşfinin 7 sayfası ve 4.4 belgeleri) → Hepsiburada arama API'si düzeltmesi (8 Kasım keşfinden önce) → son Cimri alımı → 4.1–4.4 komutlarının uzatılmış veriyle yeniden çalıştırılması → 4.5 → 4.6. 4.5 ve 4.6 uzatılmış Cimri verisiyle yapılır. | API 1 Kasım'dan beri cevap veriyor ve canlı yanıtta iki kusur görüldü; düzeltmenin ilk canlı sınavı 8 Kasım keşfi. Alım 4.5'ten önce yapılınca modeller doğrudan güncel veriyle kurulur, aynı iş iki kez yapılmaz. |
| 2 Kasım | Hepsiburada arama API'si: ürünün ana kategori veya tanım adı yeni telefon diyorsa ürün geçer, biri aksesuar/yenilenmiş diyorsa elenir; ikinci sayfadan itibaren hedefe uyan yeni varyant yoksa sayfalama uyarısız durur, `repeated_page` yalnız sayfadaki bütün ürün kodları tekrarlanınca verilir. Ortak `phone_category` ve ürün sayfasındaki kimlik doğrulaması değişmez. | Canlı yanıtta iPhone'ların kategorisi "iPhone iOS Telefonlar" (tanımı "Cep Telefonu") olduğu için API'deki bütün iPhone'lar eleniyor, aksesuarla dolu ikinci sayfa "tekrar" sayılıyordu. Bilinen bedel: "tam" sonuç alaka sırası varsayımına dayanır. |
| 2 Kasım | Gösterim kapısının koşulları (60–90 gün, ≥30 farklı düşüş olayı, Brier skill > 0, büyük kalibrasyon sapması yok) değişmez; dönemin sayımı geriye dönük başlar. Yalnız Cimri'de seçilip dondurulan model, kendi verimizde ilk uygun başlangıç günü olan 27 Ekim'den itibaren her gün için yalnız o günün 22:00 turuna kadar bilinen veriyle tahmin üretir. Canlı gölge mod da başlar ve sayıma eklenir. Kendi verimizle yeniden kalibrasyon yapılırsa o günler değerlendirme sayımına girmez (ayrıntı gölge mod planında). Kapı Ocak başında karşılanmazsa olasılık ekrana çıkmaz. | Staj Ocak 2027'nin ilk veya ikinci haftasında bitiyor; o günkü takvimde canlı gölge modun Kasım sonunda başlaması ve yalnız ileriye dönük kaydın süreye yetmemesi bekleniyordu. Model kendi verimizi eğitimde ve seçimde görmediği için geriye dönük tahmin geçerli bir dışarıdan sınamadır; ancak zamanlayıcı ve kayıt gibi işletim parçalarını sınamaz. Kapının Ocak başında ancak sınırda karşılanabilmesi bilinen bedeldir. |
| 2 Kasım | Staj sonunda sunum yapılacak; içeriği ve biçimi sonra konuşulur. Hazırlığı takvimin son haftasındadır. | Kullanıcının staj gereksinimi. |
| 2 Kasım | 4.4 planı onaylandı: dört tam doğrulama ayı, her katta ayrı 30 gün kalibrasyon, olumlu pencere kümeleri ve %95 tarih bloklu güven aralığı; saklı testin puanlaması kapalı kalır. | Kullanıcı seçimleri: ölçülen ay kalibrasyonda görülmesin, tekrar eden olumlu satırlar olay diye sayılmasın; kesin kurallar teknik rehberde. |
| 2 Kasım | Sabah turunun katkısı ölçüldü; 10:00 ve 22:00 turları korunur (19 Ekim kararı sürer). | 2 Kasım görüntüsü, kendi serimiz (28 Eylül–25 Ekim başlangıçları, 4.2 kuralı, 30 gün şartı aranmadan): yalnız akşam turuyla kullanılabilir pencere 903'ten 508'e düşer (akşam turunun kullanılamadığı 7 gün); iki yolla da etiketlenen 508 pencerenin 8'inde (4 ürün) ≥%5 düşüşü yalnız sabah turu gördü. Veri ~5 hafta; ardışık pencereler bağımsız değil. |
| 3 Kasım | 4.5 seçim sonucunda dört kat hazır değilse “değerlendirilemedi”; dört kat hazırken hesaplanan bir koşul sağlanmıyorsa, başka koşul hesaplanamasa bile “karşılanmadı”; sağlanmayan koşul yokken eksik hesap varsa “değerlendirilemedi”; hepsi sağlanırsa “karşılandı”. | Kullanıcı sonuç görülmeden bu ayrımı onayladı: bilgi eksikliği ile sağlanmayan seçim koşulu ayrılır; NULL başarısız ölçüm sayılmaz. Kesin seçim yapılmaz; bugünkü davranış [teknik rehberde](docs/ml_teknik.md#modeller-ve-deney-python--m-appml-experiment). |
| 3 Kasım | 4.6 uygulama planı onaylandı: mevcut 2 Kasım kanıtlarıyla sabit ayarlı ilk Cimri deneyi kullanıcı terminalinde çalıştırılır; süre/çıkış kodu kaydedilir, çıktılar yeniden eğitim olmadan doğrulanıp yorumlanır. | Başarı koşulları sonuçtan önce sabit kalır; saklı test, kendi kaynak değerlendirmesi ve kesin model seçimi sonraki ayrı adımlardadır. |
| 3 Kasım | Adım 5 uygulama planı onaylandı. Dondurulan model deney seçiminden kurala göre türetilir (`met` → LightGBM + Platt, `not_met` → R2 + Platt; bugünkü sonuç `not_met` olduğundan R2 + Platt). Saklı testte yalnız dondurulan model ve R0 puanlanır. Model pickle ile saklanır ve yalnız ön kayıtlı manifest SHA-256'sı, dosya parmak izleri ve birebir kütüphane sürümleri denetlendikten sonra açılır; yüklenen model kayıtlı kalibrasyon tahminlerini üretmelidir. Dondurma kaydı test açılmadan Git'e işlenir. Test sonucu zayıf olsa da model değişmez, gölge moda geçilir. Saklı test bir kez açılır ve seçim veya ayar için bir daha kullanılmaz. | Kullanıcı seçimleri. Kural sonuçtan önce sabittir; sonuç görüldükten sonra model değiştirmek testi bilgi vermez hâle getirir ve Cimri'de dokunulmamış başka test kalmadı. "Tek açılış" kodla zorlanmaz, ön kayıt ve bu kuralla sağlanır. Ayrıntılı davranış [teknik rehberde](docs/ml_teknik.md#model-dondurma-ve-saklı-test-python--m-appml-freeze-final-test). |
| 4 Kasım | Gölge mod planı onaylandı (Bölüm 9, 6.0–6.5). Dondurulan R2 + Platt hiç değişmeden ve yeniden kalibrasyon olmadan kullanılır. Tahminler `data/ml/golge/` altında (Git dışı) değişmeyen, manifestli dosyalara yazılır; veritabanı tablosu ve migration yoktur. Günlük tahmin her gün 11:00'de, bilgisayar kapalıysa açılınca çalışır ve dünün 22:00 fiyatı için üretilir; kaçan gün sonraki çalışmada geç işaretiyle doldurulur. | Kullanıcı seçimleri. Ölçülen model, saklı testte sınanan modelin kendisi olur. Kullanıcı bilgisayarı geceleri çoğu zaman kapatıyor, gece görevi uygun değil; mevcut kod bir günü ancak ertesi takvim günü kapanmış sayar ve bu kural değişmez. Yeniden kalibrasyon sayım günlerini düşürürdü, 60 gün zaten sınırda. |
| 4 Kasım | Gölge mod değerlendirme kuralları sonuç görülmeden sabitlendi (28 Ekim kapısının koşulları sayıya çevrildi): satır = kendi verimiz, başlangıç 27 Ekim ve sonrası, geçmiş ≥ 30 gün, `y_sabit` etiketi 0/1; asıl sonuç yalnız "gösterilebilir" satırlarla (son 14 günde eksik gün ≤ %30, ailesi eğitimde görülmüş), tümü ikincil rapor; etiketli başlangıçların aralığı ≥ 60 takvim günü, Kasım'ın tamamını ve Kasım dışında en az 14 günü kapsar; ≥ 30 olumlu pencere kümesi; Brier skill > 0 (R0 = dondurulan modeldeki Cimri eğitim oranı); ortalama tahmin ile gerçekleşen oran farkı ≤ 0,05 ve en az 20 kayıtlı her güvenilirlik kovasında ≤ 0,15; sonuç üç durumlu (karşılandı / karşılanmadı / değerlendirilemedi). Kesin değerlendirme 5 Ocak 2027 görüntüsüyle bir kez yapılır; ara raporlar yalnız bilgi verir, kuralı, modeli veya tarihi değiştirmez. AP ve AP farkı aralığı yalnız bilgidir. | Kapı koşulları sonuç görülmeden sayıya bağlanmalı; sonradan eşik seçmek ölçümü anlamsız kılar. Eşikler proje tercihidir (28 Ekim kapısı gibi) ve plan onayıyla sabitlendi. 27 Ekim–28 Aralık 63 gündür ve Kasım kampanyalarını içerir. |
| 4 Kasım | Gölge mod 6.4 raporuna yalnız bilgi amaçlı kırılım eklenir: `missing_ratio_30d` dilimleri (≤ 0,10 ve üstü) ve 22 Kasım öncesi/sonrası. Ön kayıtlı kapı kuralları, model ve 5 Ocak 2027 tarihi değişmez. | 6.1 ölçümü: kendi satırlarında `missing_ratio_30d` eğitimden yaklaşık 5 sapma uzakta (ortalama 0,24 / 0,005) ve kaynağı 8 kusurlu gün; kapı kötü çıkarsa nedeni ayrılabilmeli. Kırılım karar değil açıklama aracıdır, sonuca bakıp kural değiştirilmez. |
| 5 Kasım | Gölge mod 6.3 ayrıntılı uygulama planı onaylandı: günlük komut ve görev kurulumu, kalıcı kanıt kopyaları ve ortak kayıt kilidi; yalnız 6.3 uygulanır. | Kullanıcının açık uygulama onayı; ilk resmi çalışma ve görev kurulumu kullanıcı terminalinde, gönderim ayrıca onaylanır. |
| 5 Kasım | 6.4 ayrıntılı uygulama planı onaylandı: süre ilk–son etiketli başlangıcın dahil takvim aralığıdır, Kasım'ın tamamı aralıkla kapsanır, Kasım dışında en az 14 farklı etiketli gün aranır. Süre/dönem/olay desteği yetersizse değerlendirilemedi; yeterli veride ölçülen başarısız performans koşulu karşılanmadı, eksik ölçü değerlendirilemedi, tümü sağlanırsa karşılandı. | Kullanıcı sayım ve üç durum yorumunu koddan önce açıkça onayladı; sayısal eşikler, model ve kesin tarih değişmedi. |
| 6 Kasım | Yol haritası öncelikleri onaylandı: R2 + Platt sabitken 6.5 haftalık performans/işletim izlemesi sürer (ilk kontrol 8 Kasım keşfi sonrası); sıradaki plan 7.1, ardından 7.2–7.4 gösterim işleri. 9.1 işletim paralel; 9.2 Docker kapsam/uygulama planı ve iş 8 sunum planda kalır. Model iyileştirmesi kalıcı sorun görülürse ayrı planlanır; 5 Ocak tarihi değişmez. | Kullanıcı önerilen sırayı kabul etti; kısa dönem sonucu nedeniyle yeni eğitime öncelik verilmedi. Bu karar ayrıntılı kod uygulaması veya commit/push onayı değildir. |
| 6 Kasım | 7.1 gösterim planı onaylandı: tek tahmin kartı; İstanbul takvimine göre yalnız dünün kaydı, eski orana dönüş yok; ayrı API ucu ve mevcut kayıttan okuma; 5 Ocak kesin raporuna bağlı komutla açılış ve kapatma. 7.1'in uygulaması yalnız kararların belgelenmesidir; API/CLI/ekran 7.2–7.4'te geliştirilir. | Kullanıcı planın uygulanmasını istedi. Seçili ürünün hangi fiyat/döneme göre değerlendirildiği açık kalır; geçersiz veya onaysız olasılık kullanıcıya çıkmaz. Commit/push onayı verilmedi. |
| 9 Kasım | [9.2 ayrıntılı Docker teslim planı](#docker-ve-teslim-hedefi-92) onaylandı: ayrı gerçek veri kopyası, tek PowerShell girişi, Docker'a özel gizli parola dosyaları ve ilk kurulumda internet; 9.3–9.7 sırası belirlendi. 9.2 yalnız planı ve çalışma kuralı istisnasını belgeler; geliştirmeler adım adım ilerler, gönderim ayrıca onaylanır. | Kullanıcı planın uygulanmasını istedi; canlı veri toplama ve dondurulan ML düzeni korunarak başka bilgisayarda tekrarlanabilir yerel web uygulaması teslim edilecek. |
| 11 Kasım | Belge düzenleme planı onaylandı: tamamlanan geliştirmeler, 6.5/9.1 düzenli takibi ve bekleyen kabul/teslim ayrı gösterilir; güncel işler tek tabloda tutulur. Eski ikincil ML hedefleri kapsamı netleştirilecek olarak açık kalır. Mevcut iş numaraları, dondurulan model ve kabul koşulları korunur. Adım 2, 3 ve 4 tamamlandı; gönderim/CI kaydı [geçmiştedir](docs/gecmis.md). | Yazılımın bitmesi ile işletim/kabulün sürmesi ayırt edilsin; uygulanmamış hedefler tamamlandı sayılmasın. Bu plan kararı yeni ML geliştirmesi veya commit/push onayı değildir. |
| 16 Kasım | 9.1 geçmiş tur gecikmeleri incelemesi kapatıldı. Windows Update'ten sonra otomatik oturum açma ve etkin saat ayarı önerildi; kullanıcı gerek görmedi, güç ve Windows ayarlarına müdahale yok. Yeni gecikme haftalık kontrolde aynı yöntemle incelenir. | 28 Eylül 22:00–16 Kasım 10:00 arasındaki 98 tur zamanının zamanında başlamayan 21'inin hepsi tur logları ve Windows olay günlüğüyle açıklandı: 15 uyku, 2 kapalı bilgisayar, 1 modern bekleme, 1 tur saatinden hemen önce açılış, 1 Windows Update sonrası kapalı oturum, 1 süren önceki tur (`IgnoreNew`). Kod veya görev ayarı kaynaklı gecikme yok; ayrıntı [teknik rehberde](docs/teknik.md#bilinen-sınırlar). |
| 16 Kasım | ML ikincil hedefleri: ay/ürün kimliği ablasyonu ve "yanlış bekle" TL kaybı raporu bu teslimin kapsamından çıkarıldı (gelecek çalışma); güvenilirlik diyagramı eklenecek. Grafik mevcut raporların kalibrasyon kovalarından ayrı görsel olarak üretilir; uygulama planı ayrıca onaylanır. | Model 4 Kasım'da dondu; ablasyon yeni eğitim ister ve 5 Ocak'a kadar modeli değiştiremez. TL kaybı için tanımlı satın alma kuralı ve maliyet yok; parasal fayda/kayıp iddiası kurulmaz. Grafik kalibrasyonu sunumda ve 5 Ocak raporunda anlaşılır gösterir; verisi raporlarda zaten var. |
| 16 Kasım | Güvenilirlik grafiği uygulama planı onaylandı: yalnız standart kütüphaneyle SVG dosyası; kaynak, manifestle doğrulanmış saklı test ve gölge değerlendirme (asıl sonuç) raporlarının kovaları; yeni `reliability-chart` komutu, yeni dosyaya yazar, rapor klasörüne yazmaz ve yazılanı kovalarla doğrular. Ekrana eklenmez. | Kullanıcı seçimi. Yeni paket gerekmez, internetsiz açılır, aynı rapordan aynı dosya çıkar. Gösterim kapısı kapalıyken ekranda model başarısı göstermek kafa karıştırırdı. |
| 17 Kasım | Tamamlanan yazılımı, kullanılan teknolojileri, mühendislik gerekçelerini ve takipteki işleri açıklayan görsel kişisel öğrenme sunumu hazırlanır; İş 8 final sunumundan ayrıdır. | Kullanıcı projeyi ve yazılım mühendisliğini öğrenmek istiyor; final teslimin kapsamı, eski öğrenme programının ilerlemesi ve mevcut model kararları değişmez. |
| 19 Kasım | Katalogdaki mevcut etkin sayfalara HTTP 301 ile yönlenen iki eski Trendyol kaydının pasife alınması onaylandı; kayıtlar ve geçmiş ürün bağları korunur. | Kullanıcının hedefli kaynak kaydı yönlendirmeyi doğruladı; hedefler zaten izleniyor. Kimlik kuralını değiştirmeden tekrarlayan eski adres okumaları durdurulur. |
| 20 Kasım | Haftalık yedek: her Pazar haftalık kontrolden sonra ve 5 Ocak 2027 kesin değerlendirmesinden sonra mevcut Export paketi, loglar ve keşif raporlarıyla birlikte E: sürücüsüne ve OneDrive'a kopyalanır; iki kopya `verify` ile doğrulanır. Yeni kod veya görev yoktur; komutlar [teknik rehberdedir](docs/teknik.md#haftalık-yedek). Docker parola dosyaları ve `artifacts/` yedeğe girmez. | Canlı DB, gölge kayıtları ve dondurulan model kanıtları yalnız C: diskindeydi; son paket 10 Kasım tarihliydi ve kaçan gözlem geri toplanamaz. E: ayrı fiziksel disk, OneDrive bilgisayar dışı kopyadır; kullanıcı seçimi. |
| 20 Kasım | Tatil işletimi: 24 Aralık–4 Ocak arasında bilgisayar evde, prizde ve oturumu açık kalır (kapak kapatılabilir); her sabah salt okunur [tur kontrolü](docs/ml_teknik.md#tatil-dönemi-tur-kontrolü) yapılır, plan 20 Aralık Pazar kontrolünde teyit edilir. Görev, güç ve Windows Update ayarı değişmez; bilgisayarı uykudan uyandırma eklenmez (16 Kasım kararı sürer). | 5 Ocak kapısının 60 gün koşulu, 27 Ekim'den sayıldığı için 25–28 Aralık arasında en az bir etiketli başlangıç ister: o akşamın 22:00 turu ve sonraki 7 günün en az 6'sında gözlem. 27 Ekim–19 Kasım'da 24 akşamın 23'ünde tur yapıldı; kullanıcı ek teknik önlem seçmedi, Windows Update kaynaklı aksama riski günlük kontrolle izlenir. |
| 20 Kasım | İş 8 sunumu: slayt + Docker kopyasından canlı demo; kitle teknik ekip (mimari, veri bütünlüğü, test/CI ve ML değerlendirme yöntemi öne çıkar). Tarih belli değil; kullanıcı tarihi ve kesin staj bitişini 4 Aralık'a kadar staj sorumlusundan öğrenir. Tarih 5 Ocak'tan sonraysa kesin değerlendirme sonucu sunuma eklenir; önceyse tahmin kartı kapalı gösterilir ve ara rapor anlatılır. Hazırlık 21–31 Aralık. | Kullanıcı seçimi. Sunum tarihi, kesin model sonucunun sunuma girip girmeyeceğini belirler; 4 Aralık, 21 Aralık hazırlığından önce iki hafta pay bırakır. |
| 20 Kasım | 9.7 ikinci fiziksel bilgisayar kabulü yapılmayacak; teslim sınırı olarak kapatıldı. Kanıt, bu bilgisayardaki temiz klasör/yalıtılmış ağ denemesi ve CI yapay Docker kabulüdür; ikinci bilgisayarda ilk kurulum ve internet kapalı kullanım doğrulanmamış sayılır, “tamamlandı” denmez. | 10 Kasım'dan beri ikinci bilgisayar erişimi yok; süresiz açık iş takvimi belirsizleştiriyordu. Kullanıcı kararı. |
| 20 Kasım | Proje denetiminin küçük bulguları: Galaxy S25 512 GB (`samsung_galaxy_s25_512gb`) katalogda pasife alınır, kaydı ve geçmişi korunur; teslim rehberine kısa klasör yolu notu eklenir; bağımlılık sürümleri ve uzun fonksiyonlar final teslime kadar değiştirilmez ([bilerek değiştirilmeyen davranışlar](#bilerek-değiştirilmeyen-davranışlar)). | 16 Ekim'den beri ürünün hiç sayfası yok; ekran bir aylık turu “fiyat doğrulanamadı” diye gösteriyordu. Keşif pasif ürüne sayfa eklemez, raporda çakışma olarak gösterir; ML etkilenmez. Teslimde proje yolu yaklaşık 110 karakteri aşarsa Prepare PowerShell 5.1 yol sınırına takılıyor. Kullanıcı seçimi. |
| 21 Kasım | Belge sadeleştirme (denetim R3): kapsam `docs/teknik.md` ve README. Mevcut hâller önce `docs/arsiv/` altına birebir kopyalanır; tarihli kabul/kanıt anlatıları rehberden çıkar (özetleri `docs/gecmis.md`'de); kural, komut, çıkış kodu ve bugünkü davranış kalır; dondurma ön kaydı, saklı test sonucu ve gölge değerlendirme kuralları aynı başlıkla kısa korunur. Hedef teknik ≤ 200 KB, README ≤ 15 KB, kırık bağlantı 0. 22 Kasım haftalık kontrolünden sonra başlar; bölüm grupları (ML; Docker ve bilinen sınırlar; veritabanı, Cimri, keşif ve dosya tablosu; README) ayrı alt adım ve ayrı onaylı commit olur. Kod ve plandaki kararlar tablosu değişmez. | `docs/teknik.md` 22 Ekim'de 158 KB'a inmişti, 20 Kasım'da 324 KB'tı (ML bölümü 91 KB). Tarihli anlatılar “oturum günlüğü yazılmaz” kuralıyla çelişiyor ve teslimi/sunumu okuyacak teknik ekip için okunurluğu düşürüyor. Kullanıcı seçimi. |
| 29 Kasım | Sürekli HTTP 404 döndüren Xiaomi Redmi Note 14 Pro 512 GB sayfası (`trendyol_1208111572`) kullanıcı onayıyla katalogda pasife alındı; kaydı ve geçmişi korunur. | 23–29 Kasım arası ağ erişimi olan 12 turun tamamında ve 29 Kasım canlı kontrolünde HTTP 404 döndürdü, 29 Kasım keşfinde görülmedi; ürün diğer 7 etkin sayfasıyla izleniyor. Sayfanın 404 vermesi ürünün akşam başlangıcı ve gölge tahmini üretmesini engelliyordu. |
| 30 Kasım | Belge bütçesini korumak için `docs/teknik.md` içindeki ML ve Docker teknik bölümleri `docs/ml_teknik.md` ve `docs/docker_teknik.md` alt rehberlerine ayrılır; belge boyutu, aktif yerel Markdown bağlantıları ve `.ps1` UTF-8 BOM denetimi `tools/doc_check.py` ile otomatikleştirilir. | `docs/teknik.md` 199.886 bayt ile 200 KB sınırına dayanmıştı; yeni geliştirmelerin belgelenmesi ve kırık bağlantı/BOM koruması için alt rehber ve otomatik denetim gerekiyordu. Kullanıcı onaylı profesyonelleştirme planı (Faz 0, Adım 0.1). |
| 30 Kasım | Faz 0 Adım 0.3 onaylandı. Uyarı yönetimi ve ortak ML hazırlığı test katmanında uygulanır. | Yapay verideki sınıf yetersizliğini gidermek ve dondurulmuş modeli koruyarak tekrar eden deney süresini azaltmak. |
| 2 Aralık | Sunum öncesi Modern Web Arayüzü ve Backend v2 planı ([docs/modern_web_gelistirme_plani.md](docs/modern_web_gelistirme_plani.md)) onaylandı: tek repo (`web/`), React 19 + TypeScript + Vite + Tailwind + TanStack Query + Apache ECharts, ana ekran yeni Web (`8503`), Streamlit yedek komut olarak kalır; `006_query_indexes.sql` sunum sonrasına ertelendi; 30 Kasım'dan beri 404 veren 48 Hepsiburada sayfası 6 Aralık Pazar haftalık kontrolüne kadar izlenir. | Kullanıcı seçimi: teknik ekip sunumunda Streamlit yerine modern web uygulaması ve güçlü FastAPI–frontend iletişimi sunmak; mevcut veri toplama, ML dondurması (5 Ocak 2027) ve canlı DB şeması korunur. |
| 2 Aralık | Faz A Adım A.2 planı onaylandı: başarılı `GET /api/v1/*` cevapları `no-store` yerine zayıf `ETag` + `Cache-Control: no-cache` alır (ETag `generated_at` ve `price_age_seconds` dışındaki içerikten); hata ve sağlık cevapları `no-store` kalır. API'ye geliştirme CORS'u eklenmez, Faz B'de Vite `server.proxy` kullanılır. OpenAPI sözleşme denetimi A.2.3'te CI'a eklenir. 9 Ekim kararındaki "önbellek yok" sunucu tarafı için sürer. | Tarayıcı her kullanımda tazeliği sorar, bayat veri gösterilmez; bu iki alan her istekte değiştiği için güçlü ETag hiç `304` vermezdi. Proxy, geliştirmeyi Faz C gateway'i gibi tek kaynaklı yapar ve API'ye ek ayar/saldırı yüzeyi eklemez. Kullanıcı seçimi. |
| 3 Aralık | Web arayüzü Node.js 26 LTS ile geliştirilir (plandaki 22 yerine); TypeScript 5.9.3 ve React Router v8 seçildi; paketler tam sürümle `package-lock.json`'da sabitlenir. Faz B Adım B.1 üç alt adıma bölündü (iskelet, API katmanı, biçimleme/tasarım); `Ctrl+K` hızlı arama B.3'e, CSV indirme B.2'ye taşındı; para Streamlit ile aynı kuruşlu biçimde (`57.249,00 TL`) gösterilir. | `winget` LTS paketi Ekim'de LTS olan 26'yı kurdu; 22 yalnız bakım alıyor. TypeScript 7'yi `typescript-eslint` ve `openapi-typescript` henüz desteklemiyor. Kullanılmayan kod önceden eklenmez; iki ekran aynı sayıyı aynı biçimde göstermeli. Kullanıcı seçimi. |
| 4 Aralık | Faz C Adım C.1 planı onaylandı: HTTPX istisnası aynı kısıtlarla (sabit `127.0.0.1:8000`, yönlendirme ve ortam proxy'si yok, zaman aşımı) `app/web_gateway.py`'ye genişletildi; ağ geçidi bu bilgisayarda `127.0.0.1:8504`'te çalışır. API'ye yalnız izinli yollar ve `GET` gider; arayüz dosyaları klasör dışına çıkma korumalı, sabit içerik türü ve CSP ile sunulur. | Teslimde Node.js olmayacak; tarayıcının tek adresle konuşması CORS'u gereksiz kılar (2 Aralık kararı). 8501 Streamlit, 8502 önizleme, 8503 Docker teslimi tarafından kullanılıyor. Standart kütüphaneyle iletim eşzamansız çalışmayı ve testi zorlaştırırdı. Kullanıcı seçimi. |
| 4 Aralık | Faz C Adım C.2 kararları: Docker teslim kopyası yalnız yeni web sitesini açar; Streamlit kodu ve paketi imajda kalır ama çalıştırılmaz, yedek ekran bu bilgisayarda native (8501) açılır. Web sitesinin teslim rozeti, veritabanı adı `_test` ile bitiyorsa "Test verisi" uyarısı gösterir. Web kaynakları kod parmak izine (`code_sha256`) girer. | Docker'da ikinci ekran seçeneği `teslim.ps1`, compose ve kabul testlerini büyütürdü. Streamlit'in gösterdiği test verisi uyarısı yeni ekranda kaybolmamalı. Parmak izi olmadan yalnız web değişikliğinde Prepare eski imajı kullanır. Kullanıcı seçimi. |
| 4 Aralık | C.3 (CI `frontend` işi: `npm ci`, `api:types:check`, tip, lint, biçim, test, derleme) C.2.2'ye katıldı; D.2'deki mimari, sunum demo rehberi ve ADR-0007 güncellemesi de C.2.2'de yapıldı. Adım sırasında bulunan eksikler sonraki adıma bırakılmaz, bildirilip aynı adımda tamamlanması önerilir ([AGENTS.md](AGENTS.md#kullanıcıyla-çalışma)). | Docker ekranı web'e geçince demo rehberi ve mimari şema yanlış ekranı anlatıyordu; CI web testlerini hiç çalıştırmıyordu. Kullanıcı eksiksiz adım istedi. |
| 6 Aralık | 30 Kasım 22:00'den beri kesintisiz HTTP 404 veren ve 6 Aralık 14:00 keşfinde de görünmeyen 38 Hepsiburada sayfası kullanıcı onayıyla katalogda pasife alındı (`active: false`); kayıtlar ve geçmiş korunur, `retired_listing_bindings` değişmez. Scraper değiştirilmedi. | Canlı teşhis, 404 yanıtında gerçek "Sayfa Bulunamadı" HTML'i (sıfır ürün kimliği) ve boş `LISTINGS_URL` döndüğünü gösterdi; kimliksiz 404'ten `Tükendi` uydurulmaz. Bu 38 sayfa 20 ürünün akşam başlangıcını bloke edip günlük gölge tahminini 50'den 30'a düşürmüştü; son 30 turda 20 ürünün 17'sinde hiç en ucuz olmamışlardı ve her ürünün 2–10 sağlam etkin sayfası sürüyor. |
| 6 Aralık | `006_query_indexes.sql` 5 Ocak 2027 sonrasına erteli kalır; Docker teslim kopyasında 30 sn yenileme `ETag / 304` ile mevcut hâlinde korunur; web görsel cilası yalnız gerçek veri provasında somut sorun çıkarsa ele alınır. AYPA TEKNOLOJİ (`hbcv00004x9zck`) incelemesi kod değişikliği olmadan kapandı. | Canlı DB şeması ve mevcut testler risksiz korunur; `ETag / 304` değişmeyen veriyi yeniden indirmiyor. Canlı tarayıcı doğrulamasında `?magaza=` bağlantıları (`CEP FIRSAT`, `FABRİKA TEKNOLOJİ`) doğru satıcıyı açtı; AYPA zaman farkıyla listeden çıkmıştı. |
| 9 Aralık | Tur 140–143'te sürekli HTTP 404 döndüren 3 Hepsiburada sayfası (`hepsiburada_hbcv00009z3zab`, `hepsiburada_hbcv0000t8cokp`, `hepsiburada_hbcv00009z3xxb`) kullanıcı onayıyla katalogda pasife alındı (`active: false`); kayıtlar ve geçmiş korunur, `retired_listing_bindings` değişmez. Scraper değiştirilmedi. | Canlı `live_scraper_check` teşhisi ve kullanıcının tarayıcı kontrolü üç sayfada da gerçek HTTP 404 doğruladı; bu sayfalar iPhone 17 Pro 512 GB/1 TB ve Pro Max 256 GB'ın akşam başlangıçlarını bloke ederek gölge kaydını 50'den 47'ye düşürüyordu. Her ürünün 5–7 sağlam etkin sayfası sürüyor; güncel katalog 9 Aralık 22:00 Tur 144'te veritabanına eşitlenecek. |
| 14 Aralık | Tur 144–152'de sürekli HTTP 404 döndüren ve 13 Aralık keşfinde görünmeyen 5 Hepsiburada sayfası (`hepsiburada_hbcv0000q9vkk4`, `hepsiburada_hbcv0000q9vfhe`, `hepsiburada_hbcv0000dhxjwe`, `hepsiburada_hbcv0000cqyidt`, `hepsiburada_hbcv00007a36vo`) ile etkin sayfası kalmayan Xiaomi 14T Pro 1 TB (`xiaomi_14t_pro_1024gb`, `pid=61`) kullanıcı onayıyla katalogda pasife alındı (`active: false`); kayıtlar ve geçmiş korunur, `retired_listing_bindings` değişmez. Canlıya dönen `hepsiburada_hbcv00006ya8b0` ve ilk kez 404 veren `hepsiburada_hbcv00007mieml` etkin bırakıldı. | 13 Aralık `live_scraper_check` canlı teşhisi ve 14 Aralık tarayıcı kontrolü beş sayfada da gerçek HTTP 404 doğruladı; keşif 1 TB için yeni sayfa bulamadı. 20 Kasım Galaxy S25 512 GB kararıyla tutarlı olarak sayfasız ürün ekran ve `ops_health` temizliği için pasife alındı; diğer üç ürün 2–10 sağlam etkin sayfayla sürüyor. Güncel katalog (59 etkin ürün, 356 etkin sayfa) 14 Aralık 10:00 Tur 153'te veritabanına eşitlenecek. |
| 14 Aralık | İş B (sürekli hata veren etkin sayfa erken uyarısı) onaylandı ve uygulandı (`2502823`): eşik 3 ardışık çevrimiçi zamanlanmış tur; kalıcı hata kümesi HTTP 404 (`http_error`), `identity`, `parse`, `invalid_host`, `blocked` (`network`/5xx hariç); uyarılar zenginleştirilmiş `tools/ops_health.py` (ürün, ilk hata turu, ardışık tur, kalan sağlam etkin sayfa, 0 ise "ürün okunamıyor") ve zamanlanmış hatalı tur sonu tek satırlık `UYARI:` çıktısındadır. Otomatik pasife alma ve ML değişikliği yoktur. | 30 Kasım'daki 404 dalgası haftalık kontrole kadar 6 gün boyunca 20 ürünün akşam başlangıcını durdurmuştu; 3 tur (≈ 1,5 gün) geçici 1–2 turluk hataları elerken sürekli hataları erken görünür kılar. |
| 14 Aralık | Haftalık keşifte tekrar canlı görünen pasif sayfaların raporlanması onaylandı ve uygulandı (`76309b7`): `DiscoveryReport.reappeared_passive_listings` ve `tools/ops_health.py` yalnız bilgi satırı olarak listeler (`review`/çıkış 2 tetiklemez, otomatik açma ve ekstra HTTP isteği yoktur). 13 Aralık keşfinde tekrar görünen 3 pasif sayfa (`hepsiburada_hbcv00005mll3u`, `hepsiburada_hbcv00009z3zab`, `trendyol_991304922`) 20 Aralık Pazar keşfinde kalıcı dönüş açısından teyit edilip değerlendirilir. | Keşif bu sayfaları `verified` bulup `existing_listings`'e koyuyor, kimse fark etmiyordu; geçici geri dönüşlere ve eski URL yönlendirmesine karşı acele açmadan haftalık teyit tercih edildi. |
| 15 Aralık | Tur 152–154'te 3 ardışık çevrimiçi turdur HTTP 404 döndüren ve 13 Aralık keşfinde görünmeyen `hepsiburada_hbcv00007mieml` (Samsung Galaxy S25 Ultra 1 TB, Gri Titanyum) sayfası kullanıcı onayıyla katalogda pasife alındı (`active: false`); kayıt ve geçmiş korunur, `retired_listing_bindings` ve scraper değişmez. Tur 154'te ilk kez 404 veren `hepsiburada_hbcv00007vxfp0` etkin bırakılıp izlenir. | İş B 3 tur erken uyarısı Tur 154 logunda ve `ops_health` raporunda tetiklendi; 13 Aralık keşfinde görülmedi ve kullanıcının 15 Aralık tarayıcı kontrolünde gerçek HTTP 404 doğrulandı. Ürün 6 sağlam etkin sayfayla sürüyor; güncel katalog (`61/59` ürün, `408/355` etkin sayfa) 15 Aralık 10:00 Tur 155'te veritabanına eşitlendi (`355` sayfa tarandı). |
| 15 Aralık | İş A ("günün en düşük fiyatı" kuralının salt okunur ölçümü) Claude Duet PR #4 (`c75d991`, `tools/ml_daily_min_study.py` + 8 sentetik test, `app/ml/` değişmeden) ile eklendi ve 15 Aralık canlı gölge görüntüsünde (`veri_20261215_110014_514184`, `--shadow-config config/shadow.json`) ölçüldü; dondurulan model, girdi kuralları, resmî gölge kayıtları ve 5 Ocak 2027 kesin değerlendirmesi değişmez. | İnceleme döneminde (`2026-10-27–2026-12-14`, `2.184` satır) `140/786` eksik gün kapandı, `missing_ratio_30d` ort. `0,1539 → 0,0503`'e (`> 0` payı `%100 → %31`) ve `log_return_*` NULL oranları 2,5–4× düştü; gösterilebilir `1.932 → 1.935` oldu, `r2_platt` olasılıkları ort. `0,0232` (maks `0,1350`, `196` satırda `≥ 0,05`) değişti. Etki büyük olduğu için 5 Ocak ön kaydı korunur; sonuç sunum ve 5 Ocak sonrası ayrı geliştirme planı için kanıt oldu (`artifacts/is_a_olcum_20261215/`). |
| 15 Aralık | Sunumun 5 Ocak 2027 öncesine denk gelmesi durumunda ML tahminini ekranda şeffafça gösterebilmek için "Gölge Mod Ön İzleme" ([plan](docs/golge_onizleme_plani.md)) onaylandı: resmî `/prediction` ucu, 5 Ocak kapısı ve `app/ml/` değişmez; ayrı salt okunur `/shadow-preview` ucu ve açık etiketli web kartı Claude Duet PR-1/PR-2 + yerel doğrulama ile geliştirilir. | Staj sunumunda ML tahmininin canlı ekranda görünmesi istenirken 4 Kasım ön kaydı ve 60 günlük resmî değerlendirme disiplini bozulmaz; `showable=False` ürünler yine gizlenir. |
| 16 Aralık | Tur 154–157'de 4 ardışık çevrimiçi turdur HTTP 404 döndüren `hepsiburada_hbcv00007vxfp0` (Samsung Galaxy S25 Ultra 256 GB, Gümüş Titanyum) sayfası tarayıcıda 404 doğrulaması ve kullanıcı onayıyla katalogda pasife alındı (`active: false`); kayıt ve geçmiş korunur, `retired_listing_bindings` ve scraper değişmez. Tur 156–157'de 2 tur 404 veren `hepsiburada_hbcv00009z403y`, `hepsiburada_hbcv00006ya8b0`, `hepsiburada_hbcv00008gizfi` ile 1 tur 404 veren `hepsiburada_hbcv00007vshaz` 3 tur eşiği kuralı gereği etkin bırakılıp Tur 158'de izlenir. | İş B 3 tur uyarısı Tur 156–157'de `7vxfp0` için tetiklendi ve kullanıcı tarayıcıda "404 Sayfa Bulunamadı!" doğruladı; ürün kalan 7 etkin sayfayla sürüyor (`61/59` ürün, `408/354` etkin sayfa; Tur 158'de veritabanına eşitlenecek). |
| 16 Aralık | Test altyapısı hızlı başarısızlık (Fail-Fast) planı onaylandı: `tests/conftest.py` içinde `db` ve `api_db` fixture'ları bir test URL'sine `psycopg.OperationalError` ile bağlanamazsa aynı `pytest` oturumunda o URL'yi tekrar denemeden anında hata verir; `tests/test_database.py`'nin `conftest` bölümüne birim testleri, `AGENTS.md`'ye tam `pytest` çalıştırma kuralı eklenir. `app/` üretim kodu ve CI'da hata verme (atlamama) davranışı değişmez. | Yerel PostgreSQL 38–70 ms'de cevap verirken ağ kapalı sandbox'ta 507 DB testi `localhost` (`::1` + `127.0.0.1`) için 20'şer sn bekleyip 2 saat 55 dakika sürüyordu; Fail-Fast bunu ~20–40 sn'ye indirir ve bozuk DB'yi gizlemez. |
| 16 Aralık | Gölge ön izleme PR-2 kararları: "Gölge Mod · Ön İzleme" rozet/not metni aynen; eski kayıt için ek uyarı yok, referans günü ve kayıt zamanı gösterilir; R0 farkı ×100 ile puan gösterilir; `web/src/api/schema.ts` elle düzenlenmez; Docker'da gölge kayıt bulunurluğu kabulde kontrol edilir; iş Claude Duet PR'ı olarak yapılır. | Kapsamı küçük tutar, sunumda resmî tahminle karışmayı önler; Docker paketi değişikliği ayrı karar ister. |
| 17 Aralık | Tur 156–159'da 3–4 ardışık çevrimiçi turdur HTTP 404 veren 4 uyarılı Hepsiburada sayfası (`hepsiburada_hbcv00006ya8b0`, `hepsiburada_hbcv00008gizfi`, `hepsiburada_hbcv00009z403y`, `hepsiburada_hbcv00007vshaz`) ile Tur 158–159'da 2 tur 404 veren 2 sayfa (`hepsiburada_hbcv00006ya8az`, `hepsiburada_hbcv000052wyq2`) tarayıcı + `tools.live_scraper_check` 404 doğrulaması ve kullanıcı onayıyla katalogda pasife alındı (`active: false`); kayıtlar ve geçmiş korunur, `retired_listing_bindings` ve scraper değişmez. | İş B 3 tur uyarısı 4 sayfa için tetiklendi; 6 sayfanın tamamında hem tarayıcıda hem canlı `live_scraper_check` teşhisinde gerçek HTTP 404 doğrulandı. İlgili 5 ürünün her biri 4–9 sağlam etkin sayfayla sürüyor (`61/59` ürün, `408/348` etkin sayfa; 17 Aralık 22:00 Tur 160'ta veritabanına eşitlenecek). |
| 18 Aralık | Tur 160–161'de 2 ardışık çevrimiçi turdur HTTP 404 döndüren ve tarayıcıda gerçek 404 doğrulanan `hepsiburada_hbcv00007mieup` (Samsung Galaxy S25 Ultra 1 TB, Siyah Titanyum) ve `hepsiburada_hbcv0000dhxkti` (Xiaomi Redmi Note 14 Pro 5G 256 GB, Siyah) sayfaları kullanıcı onayıyla katalogda pasife alındı (`active: false`); kayıtlar ve geçmiş korunur, `retired_listing_bindings` ve scraper değişmez. | İki sayfada da tarayıcıda gerçek HTTP 404 doğrulandı; ürünler sırasıyla 5 ve 1 etkin sayfayla sürüyor (`61/59` ürün, `408/346` etkin sayfa; 18 Aralık 22:00 Tur 162'de veritabanına eşitlenecek). |
| 18 Aralık | **Alıcı + Satıcı Karar Destek Platformu** 4 fazlı yol haritası, 4 uyarlama (TRY kuruş tam sayı, Windows+Linux süreç grubu uyumu, Marka+Model+Depolama hedef ekleme, 3 rollü DB güvenlik sınırı — eski "API tamamen salt okunurdur" kararının Faz 3'te yalnız yeni `seller_*`/`scrape_jobs` tabloları ve izinli `/api/v1/seller/*`, `/api/v1/jobs/*` yollarıyla sınırlı yazma alacak şekilde genişletileceği), iki araştırma raporunun `docs/arastirma/satici_platformu/` altına taşınması ve geliştirmelerin Claude Duet PR'larıyla ilerletilmesi onaylandı. Mevcut `app/ml/` dondurması ve 5 Ocak 2027 kesin değerlendirmesi korunur. | Kullanıcı projeyi mevcut alıcı fiyat takip sisteminden çift taraflı Alıcı + Satıcı karar destek platformuna büyütmek istiyor; araştırma raporları ve mevcut altyapı (`--target`, `--prefix`, `scrape.lock`) temel alınarak geriye dönük uyumlu faz planı ([satıcı platformu planı](docs/satici_platformu_plani.md)) oluşturuldu. |
| 21 Aralık | Canlı `/satici` kabulünde görülen zaman aşımı (`preview_for_products` tekrarlı disk okuması, yüksüz `11,83 sn`) nedeniyle `app/api/shadow_preview.py` içine dosya imzalı (`st_size` + `st_mtime_ns`) ve `threading.Lock` korumalı iki katmanlı bellek önbelleği (doğrulama hatası önbelleklenmez, `app/ml/` ve 5 Ocak 2027 kapısı değişmez) ve `*99 TL` metin düzeltmesi PR #11 (`3bedcfb`) ile eklendi. Veritabanı sorguları önbelleksiz kalır. | 54 ürünün en son gölge kayıtları 7 farklı `snapshot.json` dosyasına dağılıyordu; her 30 sn'lik yenilemede aynı değişmez dosyaların baştan okunması 15 sn ağ geçidi zaman aşımını aşıyordu. Önbellek sonrası canlı ölçümde `warm_batch=0,166 sn`, `warm_single=0,164 sn`. |
| 21 Aralık | Faz 3 (Satıcı Portföyü & Asenkron Telefon Ekleme) 4 adımlı planı ([Adım 3.1–3.4](docs/satici_platformu_plani.md#5-faz-3--onaylanan-4-adımlı-uygulama-planı-21-aralık-2026)) ve 2 mimari karar onaylandı: (1) `006` tabloları teslim şema doğrulamasında izinli tanınır ama dışarı verilen teslim paketinde (`Export`) satıcının kişisel alış maliyetleri ve iş kuyruğu taşınmaz (boş gelir); (2) siteden "+ Telefon Ekle" ile girilen hedef `config/discovery.json`'da yoksa worker kilit altında atomik ekleyip `discovery --target` → `catalog_sync` → `collection --prefix` hattını çalıştırır, otomatik Git commit yapmaz. | Satıcının gizli maliyet verisi teslim kopyasına sızmaz, mevcut 8 piyasa tablosu ve haftalık yedek doğrulaması bozulmaz; yeni telefon ekleme mevcut keşif/katalog mimarisiyle uyumlu ve kullanıcı kontrolünde kalır. |
| 22 Aralık | Faz 3 Adım 3.2 Claude Duet yerine yerelde yapılır. Kapsama üç kural eklendi: web geçidi yazma isteklerinde `Host` ve `Origin` denetler; aynı telefon için bekleyen iş varsa yeni iş yerine o iş döner; telefon zaten katalogdaysa `409` döner. | Kullanıcı kararı. Yazma açılınca başka bir sitenin yerel adrese istek göndermesi engellenir; tekrar eden istek çift keşif başlatmaz. |
| 22 Aralık | Faz 3 Adım 3.3 de yerelde yapılır. Arama önizlemedir; katalog ve `config/discovery.json` ancak istenen telefon kesin bulununca yazılır. Takipteki telefonla karışan ad ve 4G/5G belirsizliği reddedilir. Worker zamanlanmış saatlerden 15 dk önce iş başlatmaz, süren komutu 2 dk kala durdurur ve kaçan tura öncelik verir. | Kullanıcı kararı. Yanlış telefonun fiyatı başka ürüne yazılmaz, bulunamayan ad her hafta boşuna taranmaz; kilit dolu diye atlanan bir akşam turu 5 Ocak kapısının verisini eksiltirdi. |
| 22 Aralık | Faz 3 Adım 3.4 de yerelde yapılır. Worker ayrı pencere istemez: yerel web betiği onu siteyle birlikte açar ve kapatır. Portföy kaydı yalnız ekrandaki değerlerle hesaplanmış sonuçla yapılır; başka sekmede değişen kaydın üzerine yazılmaz. | Kullanıcı kararı. Worker açılmadan "Telefon Ekle" işleri sırada kalırdı; satıcı görmediği bir hesabı veya eski sürümü kaydetmez. |
| 22 Aralık | Faz 3'e Adım 3.5 (uyarı üretimi) eklendi ve yerelde yapılır. Worker yeni turda veya portföy değişince dört uyarı üretir; rakip uyarısı hedefin %3 altında açılır, fark %2'nin altına inince kapanır. Elle kapatılan uyarı durum bitmeden yeniden açılmaz. Düşüş riski uyarısı 5 Ocak 2027 sonrasına bırakıldı. | Kullanıcı kararı. Portföydeki uyarı listesi boş kalıyordu. Ölçümde kayıtların %2 eşiğinde %38'i, %3'te %28'i, %5'te %14'ü haftada en az bir uyarı alıyordu; kesin kabulü yapılmamış model satıcıya uyarı göndermez. |
| 25 Aralık | Tarayıcıda 404 doğrulanan `hepsiburada_hbcv00007vshax` (S25 Ultra 256 GB, 6 tur), `hepsiburada_hbcv000062n7c3` (Galaxy A55 256 GB, 5 tur) ve `hepsiburada_hbcv00007plqlt` (Redmi Note 14 Pro 4G 512 GB, 4 tur) katalogda pasife alındı (`active: false`); kayıtlar ve geçmiş korunur, `retired_listing_bindings` ve scraper değişmez. Redmi Note 14 Pro 5G 256 GB'ın tek etkin sayfası `hepsiburada_hbcv0000dhxgjg` (6 tur 404) 27 Aralık keşfine kadar etkin kalır; yeni sayfa bulunmazsa ürünle birlikte pasife alınması kararlaştırılır. | Kullanıcı kararı. Etkin 404 sayfası ürünün 22:00 başlangıç kaydını eksiltiyor, 25–28 Aralık akşamları 5 Ocak kapısı için kritik; üç ürün 5, 3 ve 4 etkin sayfayla sürüyor. Pasif ürüne keşif yeni sayfa eklemez. |
| 25 Aralık | S25+ satışına dönen üç Galaxy S25 256 GB sayfası (`hepsiburada_hbcv00007midnn`, `hepsiburada_hbcv00007miefk`, `hepsiburada_hbcv00007miemi`) katalogda pasife alındı (`active: false`); kayıtlar ve geçmiş korunur, `retired_listing_bindings` ve scraper değişmez. | Kullanıcı kararı. Tur 175 `identity` hatası verdi, kullanıcının ekran görüntülerinde üç başlık da S25+ yazıyor. İlk turda karar verildi, çünkü hata sürerse ürünün 22:00 başlangıç kaydı eksik kalırdı; ürün 10 etkin sayfayla sürüyor. |
| 25 Aralık | iPhone 18 Pro takibe alındı: 256 GB, 512 GB, 1 TB ve 2 TB (`pid=62–65`, 31 sayfa; hedef `apple_iphone_18_pro`). | Kullanıcı, Faz 3 canlı kabulünde siteden ekledi. Dondurulan model ve 5 Ocak 2027 değerlendirmesi etkilenmez: 30 günlük geçmiş oluşmadan olasılık üretilmez, aile eğitimde olmadığı için sonrasında da gösterilebilir sayılmaz. |
| 25 Aralık | "Telefon Ekle" yalnız seçilen depolamayı ekler (Claude Duet PR #12, `e1542d3`): yeni keşif hedefi depolama sınırı taşır, haftalık keşif bu sınırın dışında yeni ürün oluşturmaz, sonradan istenen depolama sınıra eklenir. Sınırı olmayan mevcut hedefler bugünkü gibi bütün depolamaları alır. Pasif telefon eklenmek istenirse "Bu telefon katalogda kapatılmış." denir, otomatik açılmaz. | Kullanıcı kararı. Form depolamayı zorunlu soruyor, ama iPhone 18 Pro 256 GB istenince üç depolama daha eklendi. Pasif telefon için çıkan "zaten takip ediliyor" mesajı yanlıştı. |
| 25 Aralık | iPhone 18 Pro 512 GB, 1 TB ve 2 TB takipte kalır. | Kullanıcı kararı. 23 sayfa turu yaklaşık 2 dakika uzatıyor; pasife alınıp sonra istenirse elle açmak gerekir ve aradaki fiyat geçmişi eksik kalırdı. |

**ML kararlarının güncelliği:** 28 Ekim ve 2 Kasım satırlarındaki yeniden
kalibrasyon seçeneği, mevcut dondurulan model için 4 Kasım kararıyla
kapatılmıştır. Güncel uygulama [gölge mod bölümündedir](#gölge-mod-kalan-sıra-6-4-kasım-planı).
Eski ikincil rapor/karşılaştırma hedeflerinin kapsamı 16 Kasım'da
[karara bağlandı](#ml-ikincil-hedeflerinin-kapsamı).

### Bilerek değiştirilmeyen davranışlar

Denetimlerde incelenip gerekçesiyle olduğu gibi bırakılan davranışlar:

- Tek bir satıcının bozuk fiyatı bütün sayfayı `parse` hatası yapar. Teklifi
  atlamak, bozuk teklif en ucuzsa daha pahalı bir "en ucuz" yazdırır ve sahte
  yükseliş üretirdi; hata vermek güvenli taraftır.
- Hepsiburada fiyat isteğindeki yedek değerler yanıtla karşılaştırılmaz:
  yanıttaki fiyatın satıcı listesinden farklı olması normaldir.
- HTTP 204 sonradan `parse` olur; 304 için koşullu istek gönderilmez. POST
  yönlendirmesinde 303 GET'e çevrilmez (hiç görülmedi).
- Hiç aday bulamayan Trendyol araması uyarısız "tam" sayılır; aksi hâlde
  satılmayan model her hafta "kısmi" görünürdü.
- Elle çalıştırılan keşif raporu sabit yola (`data/discovery_report.json`),
  zamanlanmış keşif tarihli dosyaya yazar.
- Tur tamamlandıktan sonra özet sorgusu düşerse çıkış 1 olur ama tur
  `completed` kalır; kayıtlar ve kilitler korunur.
- Scraper ve keşfin iki eklenti yükleyicisi farklı sözleşmeleriyle ayrı kalır.
- API her istekte okuma hesabının yetkisini ve şemayı denetler (~20 küçük
  sorgu). Tek kullanıcılı yerel kullanımda maliyeti fark edilmez; API
  çalışırken migration uygulanır veya izin değişirse ekran yanlış veri yerine
  açık bir 503 alır.
- Katalog altı yerde okunur ama iki ayrı kuralla: veritabanı eşitlemesi
  parmak izini satır sonundan bağımsız hesaplar, keşif yazma güvenliği için
  ham baytları karşılaştırır. Tek okuyucuda birleştirmek bu farkı bozar.
- Çekirdek paketler (pydantic, curl_cffi, psycopg, tzdata, beautifulsoup4,
  filelock) `pyproject.toml` içinde aralıkla kalır; yerel `.venv`, CI ve
  Docker kilidi küçük sürüm farkıyla çalışır, ML ve web paketleri her yerde
  aynıdır ([sürümler](docs/teknik.md#bilinen-sınırlar)). Final teslime kadar
  güncelleme veya sabitleme yapılmaz (20 Kasım): sabitleme Docker kilidinin
  yeniden üretilmesini ister ve 5 Ocak öncesi gereksiz risk taşır.
- Uzun fonksiyonlar (ör. Hepsiburada `get_product_data` 212 satır,
  `app/ml/__main__.py` `main` 176 satır, `app/ml/reporting.py` 1.313 satır)
  final değerlendirmeden önce bölünmez (20 Kasım): davranışı değiştirme
  riski taşır. Okunabilirlik için yeniden düzenleme gelecek çalışmadır ve
  ayrı plan ister.

## 6. Bilinen sınırlar (özet)

Ayrıntı ve kanıtları: [teknik rehber, Bilinen sınırlar](docs/teknik.md#bilinen-sınırlar).

- Hepsiburada arama API'si uzun süre HTTP 403 verdi, 1–2 Kasım'da cevap verdi
  (kalıcılığı belli değil); Hepsiburada taraması çoğunlukla "kısmi".
  Kalabalık aramalarda HTML'de ilk 36 kart görünür.
- Trendyol araması yalnız satıştaki sayfaları gösterir; stoktan çıkan sayfa
  yeniden keşfedilemez (önceden eklenmişse korunur). Reklam kartları 2–3 ürünü
  sayfalamadan düşürür.
- Bilgisayar uyuyunca, kapanınca veya oturum kapalıyken (ör. Windows Update
  yeniden başlatmasından sonra) o saatin turu kaçar; açılışta yalnız bir
  tur telafi edilir. İnternet kesilirse sayfalar `network` hatası alır (tur sonu
  ikinci okuma kurtarabilir). Kaçan gözlem geriye dönük toplanamaz.
- Hepsiburada bir sayfanın içeriğini başka modele çevirebilir; kimlik kuralı
  bunu `identity` ile yakalar.
- Bazı Hepsiburada sayfaları ara sıra izinli alan adı dışına
  (`www3.hepsiburada.com`) gidiyor (`invalid_host`); neden doğrulanmadı.
- Ürün adında söylemeyen yurt dışı sürüm ayırt edilemez.
- Fiyat ve stok iki tur arasında değişip geri dönebilir; geçmiş, turların anlık
  görüntüleridir.
- Cimri'nin kullanım uygunluğu doğrulanmadı; iki ürünün eşleştirmesi yok;
  Cimri serisi kendi ölçümümüzle aynı kapsamda sayılmaz.
- Siteler değişebilir; "bir daha bakmaya gerek yok" garantisi verilmez.
- İkinci fiziksel Windows bilgisayarında teslim kabulü yapılmadı (20 Kasım
  kararı). İlk kurulum ve internet kapalı kullanım yalnız bu bilgisayardaki
  temiz klasör, yalıtılmış Docker ağı ve CI yapay kabulüyle sınandı; başka
  donanımda veya Windows kurulumunda sorun çıkmayacağı kanıtlanmadı.

## 7. Açık kararlar

İşletim ve sunumun bekleyen koşulları
[güncel takip tablosundadır](#güncel-takip-tablosu). Docker teslim kapsamı
9 Kasım'da onaylanmıştır; yeniden kapsam kararı beklemiyor. Mevcut
[9.2 sözleşmesi](#docker-ve-teslim-hedefi-92) geçerlidir.

### ML ikincil hedeflerinin kapsamı

28 Ekim kararlarında anılan üç ikincil hedefin kapsamı 16 Kasım'da kullanıcı
kararıyla belirlendi. Mevcut sürümün çıktıları
[teknik rehberde](docs/ml_teknik.md#modeller-ve-deney-python--m-appml-experiment)
açıklanır:

- **Ay ve ürün kimliği karşılaştırması (ablasyon): kapsam dışı.** Uygulanmadı;
  mevcut çekirdek modele ay ve ürün kimliği girmez. Yeni model çalışması
  ayrıca planlanırsa gelecek çalışma olarak ele alınabilir.
- **Güvenilirlik diyagramı: eklendi.** Güvenilirlik kovaları raporlarda tablo
  olarak kalır; `python -m app.ml reliability-chart` saklı test ve gölge
  değerlendirme raporlarındaki aynı kovalardan ayrı bir SVG grafik üretir
  ([komut ve korumalar](docs/ml_teknik.md#güvenilirlik-grafiği-python--m-appml-reliability-chart),
  durum [takip tablosunda](#güncel-takip-tablosu)).
- **“Yanlış bekle” TL kaybı raporu: kapsam dışı.** Tanımlı bir satın alma
  kuralı ve maliyet tanımı olmadığı için parasal fayda/kayıp iddiası kurulmaz;
  gelecek çalışma olarak anılabilir.

Kapsam dışı maddeler tamamlandı sayılmaz. Bu karar yeni eğitim veya model
değişikliği onayı değildir; grafik de modeli ve resmi raporları değiştirmez.
Mevcut R2 + Platt, girdiler, eşikler ve 5 Ocak 2027 kesin değerlendirmesi
korunur.

## 8. Proje yapısının sadeleştirilmesi (tamamlandı)

Kullanıcı 20 Ekim'de projenin bütün yapısının incelenmesini ve daha düzenli,
yönetimi kolay hâle getirilmesini istedi. İnceleme sonucu: kod büyük ölçüde
sağlam; karmaşanın kaynağı günlüğe dönmüş belgeler, Git dışında birikmiş
kanıtlar ve birkaç gereksiz güvenlik katmanı. Her adım ayrı commit olur ve
kullanıcının ayrı onayıyla gönderilir; kod adımlarında bütün testler çalışır.
Zamanlanmış görevlerin komutları (`-m app.collection`, `-m app.discovery`) değişmez.

| Adım | İş | Durum |
|---|---|---|
| 1. Belgeler | Eski plan ve rehber `docs/arsiv/` altına olduğu gibi kopyalandı. İnce plan, yalnız bugünkü davranışı anlatan teknik rehber, `docs/gecmis.md`, kısa README ve sade `AGENTS.md`. | ✅ Tamamlandı (20 Ekim) |
| 2. Yerel klasörler | Biten incelemelerin kanıtları (`artifacts/`, eski `data/` kayıtları, `.scratch/`) silinmeden `C:\Users\Emir\Desktop\Staj_arsiv\2026-10-20\` klasörüne taşındı: 82 kayıt, 12.038 dosya; boyut ve SHA-256 parmak izleri taşıma öncesi ve sonrası eşleşti (`MANIFEST.json`). Kodun kullandığı `data/logs`, `data/discovery` ve rapor dosyası yerinde. Codex'in kısıtlı ortamında oluşmuş, bu hesabın içeriğini okuyamadığı beş `artifacts/b3_*` test klasörü taşınamadı ve yerinde bırakıldı (silmek için yönetici izni gerekir). | ✅ Tamamlandı (20 Ekim) |
| 3. Test düzeni | 3.1 araçlar `tools/`'a, 3.2 ortak test yardımcıları `tests/support/`'a taşındı; 3.3 `test_discovery.py` konularına göre beş dosyaya bölündü (kimlik, Trendyol, Hepsiburada, katalog, çalıştırma); 3.4 Streamlit testlerindeki 3 sn süre ve gerçek 6 sn beklemeler düzeltildi, canlı kataloğu okuyan test sabit kopyaya bağlandı; 3.5 3.2'de gözden kaçan kısa biçimli (`from test_…`) testler arası içe aktarmalar kaldırıldı ve bir testle korundu. Her alt adım ayrı commit. | ✅ Tamamlandı (22 Ekim) |
| 4. Kod sadeleştirme | 4.1 keşfin iki katalog/rapor yazıcısı tek yazıcıda birleşti; 4.2 tur ve keşfin zamanlanmış çalışma kopyası (log, başlık, hata, çıkış kodu) `app/console.py`'de toplandı; 4.3 Cimri kodunun kullanılmayan eski yolları kaldırıldı, alım ve aktarım korundu. Keşifteki eski kimlik kontrolü Adım 5'e taşındı; API kontrolü ve katalog okuma bilerek değiştirilmedi (Bölüm 5). Her alt adım ayrı commit. | ✅ Tamamlandı (22 Ekim) |
| 5. Renk ve aday üretimi | 5.1 Trendyol rengi renk seçicisindeki addır; seçici adı varken satıcının "Renk"i ve JSON-LD rengi karşılaştırılmaz. 5.2 Adaptörler yalnız kanıt kararı `verified` ise aday döndürür; diğer sayfalarda ayrıntılı ret ve Hepsiburada seçenek taraması denetimleri korunur, atıl aday üretimi kaldırılır. Kabul kuralları ve raporun son kontrolü değişmedi. | ✅ Tamamlandı (26 Ekim) |

## Öğrenme programı: proje mühendisliğini pekiştirme

**Durum (28 Ekim):** Pasif; iş sırasında değil. Kullanıcı istediğinde
Oturum 2'den sürdürülür (Oturum 1 tamamlandı).

Kullanıcı onaylı program: temelden, kendi projemiz üzerinden 18 öğrenme
oturumu. Her oturum yaklaşık 20–30 dakika; toplam yaklaşık 6–9 saat,
kullanıcının temposuna göre bölünür. Kod yazma, satır satır kod dersi, canlı
komut veya sistem değişikliği yapılmaz. Otomatik toplama ve keşif sürer.
Mevcut belgeler, şemalar, ekranlar ve kayıtlı örnekler kullanılır.

Her oturum: problem → yöntemin ve terimlerin açıklaması → seçim, alternatif
ve bedelleri → proje örneği → iki kısa senaryo ve kullanıcının özeti.
Oturum sonunda durulur; anlaşılmayan yer farklı örnekle pekiştirilir.
Sonraki oturuma kullanıcı devam etmek istediğinde geçilir. İlerleme yalnız
`DEVAM.md`'de; temel başvuru [teknik rehber](docs/teknik.md).

| Oturum | Konu ve projedeki karşılığı | Beklenen kazanım |
|---|---|---|
| 1 | Problem, gereksinimler ve başarı ölçütü: amaç, kapsam, kullanıcı beklentisi ve doğru sonuç | Bir ihtiyacı sınanabilir kabul ölçütüne çevirmek |
| 2 | Uçtan uca harita: keşif → katalog → toplama → DB → API → ekran; ayrı Cimri kolu | Bir fiyatın yolunu ve bileşenlerin sorumluluklarını anlatmak |
| 3 | Ürün ve veri kimliği: ürün, kapasite, renk sayfası, satıcı, teklif ve ölçüm | Model/kapasite ayrımını ve renklerin aynı ürüne bağını açıklamak |
| 4 | Modüller, sözleşmeler ve ayarlar: sorumluluklar, Pydantic ve yapılandırma | Bileşenler arasındaki veri anlaşmasının neyi koruduğunu açıklamak |
| 5 | HTTP ve ağ: GET/POST, HTTPS, durum kodları, zaman aşımı ve curl_cffi | Erişim hatasıyla hatalı kaynak verisini ayırmak |
| 6 | Keşif ve ayrıştırma: HTML/JSON, BeautifulSoup, adaptörler, kimlik kanıtı ve kabul | Bağlantı bulmakla doğru fiyatı okumayı ayırmak |
| 7 | Toplama yaşam döngüsü: tur, planlanan sayfa, sonuç, yeniden deneme ve yarıda kalma | Tek sayfa hatasının tura etkisini anlatmak |
| 8 | Veritabanı: PostgreSQL, ilişkiler, anahtarlar, kısıtlar, indeks ve görünüm | Tablo ayrımını ve hatalı kayıt engellerini açıklamak |
| 9 | Kayıt güvenliği: işlem, geri alma, kapanmış kayıt ve migration | Yarım işlem riskini ve uygulanmış migration'ın değişmezliğini açıklamak |
| 10 | Fiyat karşılaştırması: minimum, eksik veri, stok, kapsam, zaman ve Cimri | Fiyat hareketinin hangi koşullarda karşılaştırılabileceğini açıklamak |
| 11 | API ve erişim: FastAPI, Uvicorn, okuma hesabı, havuz ve HTTPX istemcisi | Ekranın DB'ye doğrudan bağlanmamasının gerekçesini anlatmak |
| 12 | Sunum: Streamlit, Altair, veri yaşı, grafik, uyarı ve satıcı bağlantısı | Doğru sayının bağlamı ve sınırlamalarıyla gösterilmesini değerlendirmek |
| 13 | İşletim: Windows zamanlayıcısı, kilit, log, çıkış kodu ve güç durumu | Başarısız veya kaçan turu hangi kanıtlardan araştıracağını seçmek |
| 14 | Test: pytest, birim/entegrasyon/regresyon, sahte kaynak ve _test DB | Testin kanıtını ve canlı doğrulama ihtiyacını ayırmak |
| 15 | Ortam: Python paketleri, .venv, sürümler, ayarlar ve Docker'ın olası rolü | Sistemi başka ortamda tekrarlamak için gerekenleri açıklamak |
| 16 | Teslim: Git, commit/push, Black, Flake8, CI; kod/belge/veri/artifacts ayrımı | Bir değişikliğin inceleme, doğrulama ve gönderim yolunu anlatmak |
| 17 | ML hazırlığı: girdi, etiket, geçmiş/gelecek, veri yeterliliği ve deney | Modelden önce çözülmesi gereken veri ve değerlendirme sorularını belirlemek |
| 18 | Bütüncül çalışma: kayıtlı bir ürünün yolculuğu ve hata senaryoları | Akışı anlatıp bir sorunu ilgili bileşene kadar daraltmak |

ML ve Docker kavramsal hazırlıktır; model seçimi, eğitim veya kurulum yapılmaz.
Son oturumda fiyatın kaynaktan ekrana yolu, hata/stok/kapsam durumlarının
beklenen davranışı ve sonuca güvenmek için gereken kanıtlar açıklanır.

## Tamamlanan uygulama adımları

Bu bölüm biten uygulamaların kısa dizinidir. Commit ve aynı SHA'nın CI
kanıtları [geçmiştedir](docs/gecmis.md); bugünkü komutlar ve davranışlar
[teknik rehberdedir](docs/teknik.md). Düzenli takip, bekleyen kabul ve kapsam
kararları [tek güncel tabloda](#güncel-takip-tablosu) izlenir.

**Numaraları okuma:** ana aşama **8 = ML**, ana aşama **9 = sürekli işletim ve
Docker**. ML içindeki iş 6 gölge mod, **6.0–6.5** onun alt adımlarıdır;
**6.6 yoktur**. ML'deki iş 7 Gösterim ve **7.1–7.4** alt adımları tamamlandı.
**İş 8 — Sunum**, proje kapanışıdır; ana aşama 8 değildir.

### ML hazırlığı ve ilk deney (4.0–4.6)

| Adım | İş | Durum |
|---|---|---|
| 4.0 | Bekleyen belge değişiklikleri | ✅ Tamamlandı (28 Ekim) |
| 4.1 | `ml` bağımlılık grubu, CI, salt okunur veri görüntüsü (`python -m app.ml snapshot`) | ✅ Tamamlandı (30 Ekim) |
| 4.2 | Günlük seriler ve etiketler; etiket raporu; sıkı varyantın eski araçla çapraz kontrolü | ✅ Tamamlandı (2 Kasım); gerçek görüntü, gönderim ve CI doğrulandı |
| 4.3 | Girdiler ve sızıntı testi | ✅ Tamamlandı (2 Kasım); gerçek görüntüde başlangıç eşleşmesi, gönderim ve CI doğrulandı |
| 4.4 | Zaman bölmesi (purge, ileri yürüyen katlar) ve ölçütler | ✅ Tamamlandı (2 Kasım); gerçek bölme/kat, gönderim ve CI doğrulandı |
| 4.5 | R0–R2, LightGBM, kalibrasyon ve deney raporu | ✅ Tamamlandı (3 Kasım); kod, belgeler, gönderim ve CI doğrulandı; gerçek deney 4.6'da |
| 4.6 | Son alımla uzatılmış Cimri verisiyle ilk deney; son %15 test açılmaz | ✅ Tamamlandı (3 Kasım); gerçek deney, doğrulama, yorum, belgeler, gönderim ve CI doğrulandı; kesin seçim yapılmadı |

4.1–4.4, son Cimri alımını içeren 2 Kasım görüntüsüyle yeniden doğrulandı.
İlk deney kesin model seçimi değildi; seçim ve saklı test sonraki aşamada
yapıldı. [Veri ve deney sözleşmesi](docs/ml_teknik.md#ml-hazırlığı).

### Dondurma ve saklı test (5.1–5.3)

| Adım | İş | Durum |
|---|---|---|
| 5.1 | `freeze` ve `final-test` komutları, saklı test için ayrı puanlama girişleri, güvenli model yükleme, testler ve belgeler | ✅ Tamamlandı (3 Kasım); kod, testler, belgeler, gönderim ve CI doğrulandı |
| 5.2 | Dondurma (ön kayıt): kullanıcı `freeze` komutunu çalıştırır, model SHA-256'sı ve özeti belgeye işlenir, commit/push, CI | ✅ Tamamlandı (4 Kasım); R2 + Platt donduruldu ve doğrulandı, [ön kayıt](docs/ml_teknik.md#4-kasım-2026-dondurma-ön-kaydı) gönderildi ve CI doğrulandı; bu adımda saklı test açılmadı |
| 5.3 | Saklı testin tek kez açılması: kullanıcı `final-test` komutunu ön kayıtlı SHA ile çalıştırır; sonuç doğrulanır, belgelenir, commit/push, CI | ✅ Tamamlandı (4 Kasım); bir kez açıldı, kayıtlı tahminlerden puanlar ve güven aralığı doğrulandı, [sonuç](docs/ml_teknik.md#4-kasım-2026-saklı-test-sonucu) belgelendi ve gönderildi, CI doğrulandı; model değişmedi |

### Gölge kayıt ve değerlendirme yazılımı (6.0–6.4)

| Adım | Tamamlanan çıktı | Uygulama ve doğrulama |
|---|---|---|
| 6.0 | Gölge mod planı ve ön kayıtlı değerlendirme kuralları | ✅ 4 Kasım; yalnız belge |
| 6.1 | Kendi verimizin salt okunur ön ölçümü | ✅ 4 Kasım; [tarihli bulgular ve riskler](docs/teknik.md#gölge-mod-ön-ölçümünün-riskleri-4-kasım-2026) |
| 6.2 | Değişmez günlük tahmin kaydı (`shadow-predict`) | ✅ 4 Kasım; yapay testler ve gerçek görüntüyle bağımsız deneme; resmi kayıt 6.3'te |
| 6.3 | Günlük görüntü/tahmin akışı ve 11:00 Windows görevi | ✅ 5 Kasım; ilk resmi kayıt, yinelenmeme ve görev kurulumu; ilk otomatik çalışma 6 Kasım'da doğrulandı |
| 6.4 | Kayıtlı tahminleri sonraki gerçek etiketlerle değerlendirme (`shadow-evaluate`) | ✅ 5 Kasım; ilk gerçek raporun girdi/etiket/puan/kapı denetimi; kesin karar verilmedi |

Komut, dosya, kilit ve çıkış kuralları [gölge mod rehberindedir](docs/ml_teknik.md#gölge-mod-tahmin-kaydı-python--m-appml-shadow-predict).
6.5'in düzenli takibi ve kesin değerlendirmesi bu yazılım tablosuyla kapanmaz.

### Gösterim yazılımı (7.1–7.4)

| Adım | Tamamlanan çıktı | Uygulama ve doğrulama |
|---|---|---|
| 7.1 | Tek kart, kayıt → API → ekran akışı ve gösterim onayı planı | ✅ 6 Kasım; yalnız belge |
| 7.2 | Ortak kayıt okuyucu, gösterim onayı, tahmin API'si ve yerel istemci | ✅ 6 Kasım; yerel testler |
| 7.3 | Tek tahmin kartı, tarih/kapsam ve kapalı/yetersiz veri/hata durumları | ✅ 6 Kasım; otomatik testler; görsel kabul 7.4'te |
| 7.4 | Bütün akış testleri, kullanım rehberi ve görsel kabul | ✅ 9 Kasım; yapay önizlemenin geniş/dar görünümü ve senaryo kartları kullanıcı görüntüleriyle, aralık/yenileme ve fiyat-grafik korunması kullanıcı teyidiyle doğrulandı |

Gerçek olasılık gösterimi kapalıdır; yazılımın bitmesi gösterim onayı değildir.
[Kartın davranışı ve görsel kabul](docs/teknik.md#tek-tahmin-kartı).

### Docker yazılımı ve yerel kabul (9.2–9.7)

| Adım | Tamamlanan çıktı | Uygulama ve doğrulama |
|---|---|---|
| 9.2 | Docker kapsamı, mimari/parola istisnası ve uygulama planı | ✅ 9 Kasım; yalnız belge; [kapsam ve hedef](#docker-ve-teslim-hedefi-92) |
| 9.3 | İmaj, Compose, sabit sürüm/kilit, kullanıcı ve ağ düzeni | ✅ 9 Kasım; imaj, ağsız sürüm/izin, veri dışlama ve servis sağlığı; gerçek veri aktarılmadı |
| 9.4 | Manifestli dışa aktarma, ayrı kopyaya DB/dosya aktarımı ve okuma rolü | ✅ 9 Kasım; yapay doğrulama ve ilk gerçek paket kabulü; kaynak/kopya eşleşmesi, yetki ve tekrar hazırlama |
| 9.5 | API/ekran bağlantısı, aktarım bildirimi ve kopyaya özel gösterim bakımı | ✅ 10 Kasım; yapay/gerçek kopya kabulü; Linux gösterim açma/kapatma yalnız yapay verilerle sınandı |
| 9.6 | Tek PowerShell girişi ve paket seçimi/geçişi/geri dönüş | ✅ 10 Kasım; yapay hata/kurtarma ve gerçek kopyanın yeniden açılışı |
| 9.7 | Bütün akış aracı, ayrı yapay Docker CI işi ve teslim rehberi | ✅ 10 Kasım; kod, yerel temiz klasör ve aynı SHA'nın CI test/biçim/Docker kabulü tamamlandı. İkinci fiziksel PC kabulü yapılmadı; 20 Kasım kararıyla [teslim sınırı](#6-bilinen-sınırlar-özet) |

Yerel kontrol, gerçek kopya ve yapay testin kanıt sınırları
[teknik rehberde](docs/docker_teknik.md#docker-kabul-senaryoları), alıcının kullanımı
[teslim rehberindedir](docs/teslim.md). Mevcut model, Windows görevleri ve
native kaynak korunmuştur; Windows dosya erişimi nedeniyle tekrarlanan
yerel denemeler README'nin test notlarında açıklanır.

**Takvim:** Gösterim ve Docker geliştirmeleri 6.5 kapanmadan tamamlandı.
Temel işler için **31 Aralık hedefi** korunur; tamamlanan uygulamalar yeniden
açık geliştirme işi sayılmaz. Öğrenme turu pasiftir (28 Ekim kararı).
Yeni işin amacı, dosyaları ve doğrulaması önceden açıklanır; her adım sonunda
durulur, commit/push onayı ayrıca alınır.

**Model performansına göre hareket:** günlük otomatik görev tahmin kaydeder;
performans değerlendirmesi ayrıca alınır. Haftalık raporda veri desteği,
R0 karşılaştırması, olasılık hatası ve kalibrasyon birlikte incelenir.
Kötü bir ara sonuçta veri/hesap hatası, eksik geçmiş ve kaynak farkları
kesin tarihi beklemeden araştırılır. Veri birikmesi model ağırlıklarını
değiştirmez veya başarının artacağını garanti etmez.

Daha geniş dönemde sorun sürerse ayrı model iyileştirmesi planlanır; önce
kapsam, kullanılacak veri ve yeni bağımsız değerlendirme dönemi kararlaştırılır.
Mevcut resmi kayıtlar korunur; açılmış Cimri saklı testi yeni ayar/seçim için
kullanılmaz, ayarlamada kullanılan günler tarafsız başarı kanıtı sayılmaz.
Girdi gruplarının tek tek katkısını çıkararak karşılaştıran deney henüz
yapılmadı. Kesin koşullar karşılanmazsa olasılık kapalı kalır; sonuç ve
sınırlar belgelenir.

## 9. Kapsam ve kabul koşulları

### Sürekli işletim (Aşama 9'un ilk bölümü)

Amaç, zamanında ve eksiksiz veri toplamayı görev/log/görüntü kanıtıyla
izlemektir. 22–23 Ekim'de güç ayarları uygulanıp bir kapak kapalı turla
sınandı; kullanıcı 4 Kasım'da bilgisayarı geceleri çoğu zaman kapattığını
bildirdi. Önceki ayarlar, her gece açık kalındığı kanıtı sayılmaz.
16 Kasım incelemesinde geç/kaçan 21 turun hepsinin nedeni (uyku, kapalı
bilgisayar, kapalı oturum, süren önceki tur) olay günlüğüyle doğrulandı ve
inceleme kapandı; güç veya Windows Update ayarına müdahale kararı yok.
Görev saatleri ve kaynak sınırları [teknik rehberdedir](docs/teknik.md#bilinen-sınırlar),
izlenecek açık işler [güncel tablodadır](#güncel-takip-tablosu).

### Docker ve teslim hedefi (9.2)

**9 Kasım'da onaylanan kapsam:** canlı sistemden ayrı gerçek veri kopyasıyla
yerel web uygulaması teslimi. Teslim; kod, veri paketi ve kullanım rehberidir.
İnternette herkese açık yayın veya `.exe` dağıtımı kapsamda değildir.

| Konu | Seçilen düzen |
|---|---|
| Ortam | Windows 11 x64, Docker Desktop/WSL2 Linux konteynerleri; canlı sistemden ayrı kopya |
| Veri | Gerçek fiyat geçmişi, dondurulan model ve doğrulanmış kanıt/kayıtların kopyası |
| Güncelleme | Kaynak bilgisayardan yeni paket hazırlama ve kontrollü aktarma |
| Kullanım | İlk hazırlıktan sonra tek PowerShell komutuyla başlatıp tarayıcıdan kullanma |
| İnternet | İlk kurulumda gerekli; hazırlanmış sistem sonraki açılışlarda çevrimdışı çalışabilir |

Docker kopyası veri toplamaz veya günlük tahmin üretmez; Windows'taki
toplama/keşif/gölge görevleri kendi düzeninde sürer. Teslim bilgisayarında
ayrıca Python/PostgreSQL kurulumu gerekmez; Export kaynak bilgisayarın
yerel araçlarını kullanır. Docker'a özel parola istisnasının tek kaynağı
[AGENTS.md](AGENTS.md#canlı-işler-ve-veri) dosyasıdır.

9.2–9.7 yazılımı, yerel kabul ve CI tamamlandı. Servis/ağ, sabit sürümler,
kalıcılık, paket bütünlüğü, parolalar ve geri dönüşün bugünkü sözleşmesi
[teknik rehberdedir](docs/docker_teknik.md#docker-imaj-ve-compose-temeli);
[zorunlu kabul senaryoları](docs/docker_teknik.md#docker-kabul-senaryoları) orada tutulur.
Alıcının kurulum/kullanımı ve yeni bilgisayardaki ilk kurulum kontrolleri
[teslim rehberindedir](docs/teslim.md#kabulün-kapsamı). İkinci fiziksel
Windows bilgisayarında kabul yapılmadı; 20 Kasım kararıyla
[teslim sınırıdır](#6-bilinen-sınırlar-özet) ve yapay/yerel/CI başarısı bu
kabulün yerine geçmez.

Aralık sunumunda fiyat ve grafikler çalışır; gerçek olasılık gösterimi
kesin değerlendirmeye bağlıdır. 31 Aralık temel geliştirme, 21–31 Aralık
sunum hedefi ve 5 Ocak 2027 kesin değerlendirme tarihi korunur.

### ML

Model Cimri'de, iki kaynakta ortak hesaplanabilen girdilerle eğitilip seçildi;
kendi verimiz dondurulan R2 + Platt'ın gölge değerlendirmesinde kullanılır.
Hedef, başlangıçta izlenen sayfalarda sonraki 7 günde en az %5 düşüştür
(`y_sabit`, en az 6/7 gelecek gün gözlenmeli); `y_izlenen` ikincil rapordur.
Girdi, zaman bölmesi, ölçüt ve model seçiminin kesin kuralları
[teknik rehberde](docs/ml_teknik.md#ml-hazırlığı), kalıcı kararları Bölüm 5'tedir.

4 Kasım'da model donduruldu ve saklı test bir kez açıldı;
[ön kayıt ve sonuç](docs/ml_teknik.md#4-kasım-2026-dondurma-ön-kaydı) korunur.
Mevcut model yeniden eğitilmez veya kalibre edilmez; yeni model ayrı plan
ve kullanıcı kararı gerektirir. Eski kararlardaki ek hedeflerin
[16 Kasım kapsam kararı](#ml-ikincil-hedeflerinin-kapsamı) ayrı bölümdedir.
Güncel veri sayıları [README Güncel kapsam](README.md#-güncel-kapsam) tablosundadır.

### Gölge mod (kalan sıra 6, 4 Kasım planı)

Dondurulan R2 + Platt her ürün/gün için "önümüzdeki 7 günde ≥ %5 düşer mi"
olasılığını değişmez kayda alır; sonuç penceresi kapandıktan sonra gerçek
etiketle karşılaştırılır. 6.0–6.4 yazılımı tamamlandı; 6.5 izleme ve kesin
değerlendirme olarak sürer. Olasılık gösterimi kapalıdır.

Günlük akışın 11:00 zamanı, bekleme/telafi, geçmişle sınırlı girdiler,
tekillik ve değişmez manifest kuralları [gölge mod rehberindedir](docs/ml_teknik.md#gölge-mod-tahmin-kaydı-python--m-appml-shadow-predict).
4 Kasım ön ölçümünün veri desteği, eksik gün, stok ve kaynak/girdi kayması
riskleri [tarihli sınır kaydıdır](docs/teknik.md#gölge-mod-ön-ölçümünün-riskleri-4-kasım-2026).
Gösterim kapısı için süre/olay desteği ve ön kayıtlı performans koşulları
birlikte sağlanmalıdır; erken iyi puan yeterli değildir.

#### 6.5 kontrol planı

**Amaç ve sınır:** mevcut günlük görevin gerçekten çalıştığını, değişmez
tahminlerin eksiksiz biriktiğini ve değerlendirme raporunun alınabildiğini
kanıtlamak. Yeni kod, görev veya model ayarı yoktur. R2 + Platt, kapı
eşikleri ve kesin tarih değişmez; ML kütüphaneleri Ocak'taki kesin
değerlendirmeye kadar güncellenmez. 6 Kasım'da onaylanan haftalık kontrol
takvimi sürer; ilk haftalık kontrol 9 Kasım'da tamamlandı.

9 Kasım raporunda kayıt eksikliği/yarım klasör yoktu ve eski kayıtlar
değişmemişti. Erken performans koşulları sağlansa da veri desteği yetersizdi;
gösterim kapalı kaldı. Sonuç sayıları README'dedir. Görev/log/manifest
doğrulamasının yöntemi, haftalık kontrol listesi ve sorunlarda izlenecek
sıra [teknik rehberdedir](docs/ml_teknik.md#gölge-işletiminde-kontrol-komutları).
Aşağıdaki tarihler İstanbul saatidir; canlı komutları kullanıcı çalıştırır.

| Ne zaman | Kontrol ve kanıt | Beklenen sonuç / doğrulama |
|---|---|---|
| 6 Kasım Cuma, 11:00 görevi tamamlandıktan sonra | Görevin son çalışma zamanı/durumu/sonucu, o çalışmanın `golge_*.log` dosyası, görüntü ve yeni tahmin manifesti | ✅ Doğrulandı: o günkü tetikleme, `Ready`, görev sonucu ve log çıkışı 0; görüntü/kayıt/model parmak izleri, tekillik, ertesi gün kayıt ve eski dosyaların değişmediği doğrulandı ([kanıtlar](docs/ml_teknik.md#günlük-gölge-çalışması-python--m-appml-shadow-daily)) |
| Her gün otomatik 11:00 | Mevcut görev görüntü ve tahmin üretir; ilk doğrulamadan sonra ayrıca her gün elle değerlendirme zorunluluğu yoktur | Bilgisayar kapalıysa uygun oturumda telafi; zamanında/geç kayıt bilgisi korunur |
| 8 Kasım Pazar'dan itibaren her Pazar, 14:00 keşfi gerçekten bittikten sonra | Keşif logu/raporu, haftanın gölge logları ve yeni salt okunur görüntüyle `shadow-evaluate` raporu | Kaynak sorunları ve gölge kayıt sağlığı ayrı incelenir. Hepsiburada arama düzeltmesi 8 Kasım keşfinde doğrulandı; kısmi kapsam sınırı izlenir |
| 21 Aralık haftası | Aynı komutlarla yeni ara rapor; sunum için veri yeterliliği, ölçümler ve sınırlar | Bilgi amaçlı sonuç; erken kapı kararı veya model ayarı yapılmaz |
| 24 Aralık–4 Ocak, her sabah 11:00 gölge görevinden sonra (plan 20 Aralık Pazar kontrolünde teyit edilir) | Bilgisayar evde, prizde ve oturumu açık; [tatil dönemi tur kontrolü](docs/ml_teknik.md#tatil-dönemi-tur-kontrolü) komutuyla son iki tur ve gölge kaydı | 25–28 Aralık akşam turlarından en az biri ve sonraki günlerin turları oluşur; aksama ertesi sabah görülür. Kaçan tur geri getirilemez |
| 5 Ocak 2027 Salı, çalışan işler tamamlandıktan sonra | **O gün alınmış tek kesin görüntüyle** kesin değerlendirme ve kanıt dosyalarının korunması; ardından [haftalık yedek](docs/teknik.md#haftalık-yedek) komutuyla son yedek | Ön kayıtlı üç durumlu kapı sonucu belgelenir; komut ekranı kendiliğinden açmaz |

**İlerleme ve kapanış:** ilk otomatik çalışma ile ilk haftalık kontrolün
kanıtları doğrulanınca durum "izleme sürüyor" olur; planın hazırlanması
6.5'i tamamlamaz. Ara raporlar korunur; 5 Ocak kesin sonucu belgelenince
işletim adımı kapatılır, kapı karşılanmadıysa veya değerlendirilemediyse
olasılık gösterilmez. 5 Ocak görüntüsünde son kapanmış gün 4 Ocak olduğundan
en geç 28 Aralık başlangıcının 7 günlük sonucu kapanmış olabilir; 27 Ekim–28
Aralık 63 gün olması veri/olay desteğini garanti etmez. Tek kesin
değerlendirme işletim kuralıdır; tarih alanı bunu teknik olarak zorlamaz.
Kanıtlar `data/` ve `artifacts/` altında kalır; yeni sınır teknik rehbere,
karar ana plana, süren iş yerel devir notuna yazılır. Her gönderim ayrıca
açık onay ister.

### Gösterim (kalan sıra 7, 6 Kasım planı)

7.1–7.4 yazılımı ve yerel/görsel kabulü tamamlandı. İlk sürümde seçili
telefon için tek tahmin kartı vardır; tahmin geçmişi listesi/grafiği yoktur.
Resmi kayıt ve kaynak görüntü doğrulanarak API'den karta taşınır; istek
sırasında model yükleme, eğitim veya yeni tahmin yapılmaz. Tahmin hatası
fiyat/grafik akışından ayrıdır. Tarih, kapsam, durumlar ve güncelliğin
bugünkü sözleşmesi [teknik rehberdedir](docs/teknik.md#tek-tahmin-kartı).

Gerçek gösterim **varsayılan kapalıdır**. Açılış; 5 Ocak 2027 günü alınmış
kesin görüntünün raporunu, ön kayıtlı modeli ve `met` sonucunu doğrulayan
mevcut `shadow-display` komutuyla, 5 Ocak veya sonrasında yapılabilir.
Değerlendirme komutu ekranı kendiliğinden açmaz. Yeni Docker kopyası kendi
onayıyla kapalı başlar; Windows onayı taşınmaz. Model, girdiler ve eşikler
korunur; koşullar karşılanmazsa olasılık kapalı kalır.
[Açma/kapatma sözleşmesi](docs/ml_teknik.md#tahmin-gösterim-onayı-python--m-appml-shadow-display),
[Docker kopyasında bakım](docs/docker_teknik.md#docker-servis-bağlantısı-ve-gösterim-bakımı).

## 10. Çalışma ve Git disiplini

Çalışma kuralları [AGENTS.md](AGENTS.md) dosyasındadır: adım adım ilerleme ve
her adımdan sonra durma, canlı komutları kullanıcının çalıştırması, gerçek
veritabanına yalnız okuma, her commit/push için ayrı açık onay, yazarın yalnız
kullanıcı olması (yapay zekâ imzası yok).
