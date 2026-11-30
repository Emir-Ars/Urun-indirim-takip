# ML teknik rehberi

Bu belge [ana teknik rehberin](teknik.md) makine öğrenmesi (ML) alt
rehberidir: sıkı ML veri denetimi, veri görüntüsü, etiket, girdi, zaman
bölmesi, deney, dondurma/saklı test, gölge tahmin, değerlendirme,
güvenilirlik grafiği ve tahmin gösterim onayı sözleşmelerini tutar.

- Ana teknik rehber (keşif, fiyat okuma, DB, API, ekran, bilinen sınırlar): [teknik.md](teknik.md)
- Docker teslim teknik rehberi: [docker_teknik.md](docker_teknik.md)
- Kararlar ve 5 Ocak 2027 kontrol planı: [proje_plani.md](../proje_plani.md)
- Uygulama geçmişi (tarih, commit, CI): [gecmis.md](gecmis.md#aşama-8-ml-gölge-mod-ve-tahmin-gösterimi)

## İçindekiler

- [ML veri denetimi](#ml-veri-denetimi)
- [ML hazırlığı](#ml-hazırlığı)
  - [Veri görüntüsü (`python -m app.ml snapshot`)](#veri-görüntüsü-python--m-appml-snapshot)
  - [Günlük seri ve etiketler (`python -m app.ml labels`)](#günlük-seri-ve-etiketler-python--m-appml-labels)
  - [Model girdileri (`python -m app.ml features`)](#model-girdileri-python--m-appml-features)
  - [Zaman bölmesi ve ölçütler (`python -m app.ml split`)](#zaman-bölmesi-ve-ölçütler-python--m-appml-split)
  - [Modeller ve deney (`python -m app.ml experiment`)](#modeller-ve-deney-python--m-appml-experiment)
  - [Model dondurma ve saklı test (`python -m app.ml freeze`, `final-test`)](#model-dondurma-ve-saklı-test-python--m-appml-freeze-final-test)
  - [Gölge mod tahmin kaydı (`python -m app.ml shadow-predict`)](#gölge-mod-tahmin-kaydı-python--m-appml-shadow-predict)
  - [Günlük gölge çalışması (`python -m app.ml shadow-daily`)](#günlük-gölge-çalışması-python--m-appml-shadow-daily)
  - [Gölge değerlendirmesi (`python -m app.ml shadow-evaluate`)](#gölge-değerlendirmesi-python--m-appml-shadow-evaluate)
  - [Güvenilirlik grafiği (`python -m app.ml reliability-chart`)](#güvenilirlik-grafiği-python--m-appml-reliability-chart)
  - [Tahmin gösterim onayı (`python -m app.ml shadow-display`)](#tahmin-gösterim-onayı-python--m-appml-shadow-display)
  - [Gölge işletiminde kontrol komutları](#gölge-işletiminde-kontrol-komutları)
  - [Gölge kayıtlarının kontrol sırası](#gölge-kayıtlarının-kontrol-sırası)
  - [Tatil dönemi tur kontrolü](#tatil-dönemi-tur-kontrolü)

## ML veri denetimi

Denetim, `tools/api_ui_check.py` içindeki hesap ve şema kontrollerini
kullanır. `API_DATABASE_URL` ile yalnız SELECT hesabına bağlanır. Tek
görüntüyü UTC, 5 saniye sorgu sınırı ve `REPEATABLE READ / READ ONLY` işlemle
alır. Başlamadan önce çalışan turu kontrol eder. Hesabın sonunda sekiz
nesneyi yeniden okuyup parmak izlerini karşılaştırır. Toplama ve keşif
bittiğinde komutu proje kökünde kullanıcı çalıştırır.

```powershell
$env:API_DATABASE_URL = "postgresql://fiyat_takip_api@localhost:5432/fiyat_takip"
$mlAuditOut = "artifacts\ml_denetim_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe tools/ml_data_check.py --output-dir $mlAuditOut
$LASTEXITCODE
```

Parolayı `pgpass.conf` sağlar. Araç doğrudan DB okur, API sunucusu
gerektirmez ve otomatik zamanlanmaz. Her deneme için yeni çıktı klasörü
kullanılır.

| Çıkış | Anlamı |
|---|---|
| 0 | Denetim doğrulandı; kullanılabilir örnek sayısı sıfır olabilir. ML hazır veya kullanım izni var anlamına gelmez. |
| 1 | Hesap/şema/girdi/DB/çıktı hatası; denetim tamamlanmadı. Ham hata ve bağlantı adresi yazdırılmaz. |
| 2 | Kaynak değişti; sonuç kesin kabul edilmedi. Bu görüntünün ağsız tekrarı da 2 kalır. |
| 130 | Kullanıcı durdurdu; tamamlanmış sonuç değildir. |

Tamamlanan denetim (çıkış 0 veya 2) `snapshot.json`, `rules.json`,
`source_check.json`, `windows.jsonl`, `daily.jsonl`, `report.json` ve
`report.md` üretir. `manifest.json` çıktıların SHA-256 değerlerini taşır.
Görüntü yalnız analiz alanlarını içerir. DSN, parola, satıcı, tur notu
ve ham hata metni dışarıda tutulur. `failure.json` varsa kısmi çıktılar
sonuç olarak kullanılmaz. Kaynak ve analiz hesaplayıcıları ayrı parmak
izleriyle kaydedilir (`analysis_verifier_sha256`). Parmak izi yerel
bütünlük kontrolüdür.

Kaydedilmiş görüntüyü ağsız tekrarlamak için şu komutu kullan.

```powershell
.venv\Scripts\python.exe tools/ml_data_check.py --snapshot "$mlAuditOut\snapshot.json" --output-dir "${mlAuditOut}_tekrar"
$LASTEXITCODE
```

Tekrar görüntünün sabit tarihiyle hesaplar. Aynı kod ve kurallarla
`report.json`, `windows.jsonl` ve `daily.jsonl` birebir eşleşmelidir.
`source_check.json` çalışma biçimini kaydeder. Geçersiz parmak izi, fazladan
alan, tekrarlı veya bozuk kimlik, plan–kontrol ve sonuç–fiyat çelişkisi
reddedilir.

**Sıkı sayım.** İstanbul 10:00 ve 22:00 dilimlerini yalnız zamanlanmış
turlar doldurur. Tur başlangıcı önceki en yakın dilime atanır. Bu nedenle
ertesi gün 09:00 başlangıcı önceki 22:00 dilimindedir. Eksik veya tekrarlı
dilim, yarıda kalma, günü aşan bitiş, planlanmamış ürün ya da eksik/hatalı
sayfa cevabı kalite kusurudur. İki turda ürünün kendi planlanan sayfa
kimlikleri eşleşmelidir.

Başlangıca akşam turunun ürün minimumu, gelecek güne iki turda görülen
minimum fiyat yazılır. Sabah fiyatı, akşam stoksuzsa gelecek minimumuna
girebilir. Başlangıcı yalnız akşam fiyatı sağlar. `Tükendi` geçerli cevaptır.
Cimri ayrı sayılır. Pencerede Cimri ürün kimliğinin değişmesi örneği eler.

Başlangıç günü `d` için `d−29…d` boyunca 30 başlangıç fiyatı, `d+1…d+7`
boyunca 7 günlük minimum gerekir. Kendi verimizde kapsam 37 gün boyunca
sabit ve cevaplar tam olmalıdır. Eksik veri, düşüş gözlense bile NULL etiket
üretir. Tam pencere kuruşla `100×gelecek_minimum ≤ 95×başlangıç` ise 1,
aksi halde 0 etiketini alır. İstanbul'da henüz kapanmamış gün dışarıda kalır.
API'nin 18 saat, 14 geçiş ve 7 gün gibi gösterge eşikleri ayrı hesaplara aittir.

Ürün ve kaynak raporunda tur, sonuç, süre, eksik gün veya fiyat aralığı,
kapsam dönemi, azami tur boşluğu ve pencere sınıfı sayıları bulunur.
`calendar_days` dönem uzunluğu, `observed_days` en az bir kontrol sonucu
veya kaydı bulunan nominal gün sayısıdır. Cimri'de NULL fiyatlı kayıt
gözlem sayılır. Bir pencerenin birden çok elenme gerekçesi olabilir.
İlk pencere sonu ve ertesi gün denetim tarihi etkin, sayfası olan ürün
ve güncel kapsam için koşullu hesaplanır. Cimri'nin veri yaşı ve ML kullanım
belirsizliği raporlanır.

Her kaynakta ortak uygun günlerin ilk taban %70'i eğitim, taban %85'e
kadarı doğrulama ve kalanı testtir. Tarih sınırları bütün ürünlerde ortaktır.
Hedef sonu sonraki dolu bölümün ilk başlangıcına eşit veya daha geç olan
önceki satırlar `purged` olur. Sınırlar temizleme öncesi, gün sayıları
sonrasıdır. Raporda boş ve tek sınıflı bölümler görünür. Çakışmayan 37 günlük
pencereler en erken olandan açgözlü seçilir. Ürünler arası bağımsızlık
ayrıca kanıt ister. `numerical_candidate` sayım engeli bulunmadığını belirtir.

## ML hazırlığı

ML akışı `app/ml` paketindedir. Tek salt okunur görüntüden etiket,
girdi, bölme ve deney ağsız yürür. Aynı görüntü, kod ve ortam aynı
çıktıları üretir. NumPy, scikit-learn ve LightGBM sürümleri için
`pyproject.toml` içindeki `ml` grubuna bak. Sıkı referans sayımı
[ML veri denetimindedir](#ml-veri-denetimi).

- [ML planı](../proje_plani.md#ml-hazırlığı-ve-ilk-deney-4046) ve [kalıcı kararlar](../proje_plani.md#5-kararlar)
- [Uygulama ve kabul geçmişi](gecmis.md#aşama-8-ml-gölge-mod-ve-tahmin-gösterimi)
- [Sadeleştirme öncesi ayrıntılı kayıt](arsiv/teknik_2026-11-23.md#ml-hazırlığı)

### Veri görüntüsü (`python -m app.ml snapshot`)

Toplama turu ve keşif çalışmıyorken proje kökünde kullanıcı terminalinden:

```powershell
$env:API_DATABASE_URL = "postgresql://fiyat_takip_api@localhost:5432/fiyat_takip"
.venv\Scripts\python.exe -m app.ml snapshot --output-dir "artifacts\ml_veri_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
$LASTEXITCODE
```

Parolayı `pgpass.conf` sağlar. Komut önce çıktı klasörünün henüz bulunmadığını,
okuma hesabını, migration uyumunu ve tamamlanmamış tur bulunmadığını
kontrol eder. Tek `REPEATABLE READ / READ ONLY` işlem (UTC, 5 saniye
sorgu sınırı) kullanır. Tarama kilidi yerine veritabanındaki `running`
kaydına bakar. `snapshot.json` yeniden okunur ve doğrulanır. Özet,
yolu ve SHA-256'yı, şema ve okuma anını, ürün/sayfa etkinliğini, tur
durumlarını, sayfa sonuçlarını ve Cimri kayıt/eksik fiyat sayılarını verir.

| Çıkış | Anlamı |
|---|---|
| 0 | Görüntü yazıldı, yeniden okunup doğrulandı. |
| 1 | Klasör var, adres tanımlı değil, okuma hesabı değil, şema hazır değil, bağlantı/sorgu ya da dosya hatası. Mesaj stderr'e `Görüntü alınmadı: …` diye yazılır. |
| 2 | Argüman hatası. |
| 3 | Tur sürüyor; klasör oluşturulmaz. Tur bitince yeniden çalıştırın. |

**Dosya.** `format_version=1` zarfı `payload` ve `sha256` alanlarını taşır.
Parmak izi, sıralı anahtarlı ve boşluksuz UTF-8 JSON içeriğine aittir.
Zaman UTC (`…Z`), fiyat tam sayı kuruştur. Ürün, platform, sayfa, tur,
sayfa sonucu ve Cimri satırları birincil anahtara göre sıralı ve tekildir.
Pasif ürün ve sayfalar, yarıda kalan turlar ve henüz kontrol edilmemiş
sayfalar görüntüde korunur. Satıcı, teklif adresi, ham hata, tur notu
ve bağlantı adresi görüntüye alınmaz.

Okuyucu zarfı, parmak izini, alanları ve tabloların bağlarını doğrular.
Turun sonuç satırı sayısı planlanan sayfa sayısıyla eşleşir. Fiyat yalnız
`offer` sonucunda bulunur. Sonuçlu satırın kontrol anı tur aralığında
olmalıdır. `running` tur ve geçersiz Cimri ürün bağı reddedilir. ML
modüllerinin komut dosyası dışında DB, ağ ve pazaryeri katmanı yüklememesi
`tests/test_ml_dataset.py` ile sınanır.

### Günlük seri ve etiketler (`python -m app.ml labels`)

Etiket komutu görüntü **klasörünü** ve parmak izini doğrular. İstanbul'da
görüntü anından önce kapanmış son güne kadar hesaplar. Kaynaklar ayrı
işlenir. Hesap tarihsel tur planlarını kullanır. Sonraki katalog,
eşleştirme ve etkinlik değişiklikleri geçmişi yeniden yazmaz.

```powershell
$mlLabelSnapshot = "artifacts\ml_veri_20261102_201315_398"
$mlLabelOut = "artifacts\ml_etiket_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe -m app.ml labels --snapshot $mlLabelSnapshot --output-dir $mlLabelOut
$LASTEXITCODE
.venv\Scripts\python.exe tools/ml_label_check.py --snapshot $mlLabelSnapshot --labels-dir $mlLabelOut
$LASTEXITCODE
```

Çapraz kontrole `labels` çıkışı 0 ise geç. Her iki komut ağsız çalışır.
Yeni görüntü ayrı `snapshot` işlemidir.

**Kendi serimiz.** Yalnız zamanlanmış turlar, başlangıçlarına göre önceki
en yakın İstanbul 10:00/22:00 dilimine atanır. Tekrarlı, yarıda kalan ya da
kendi gününde bitmeyen dilim eksiktir. İlk gözlem, ürünün ilk gerçek fiyat
veya stoksuzluk cevabının nominal günüdür.

Başlangıç için aynı gün biten tekil 22:00 turunda ürünün bütün planlı
sayfaları `offer` veya `sold_out` dönmeli ve en az bir fiyat olmalıdır.
İlgili sayfada hata veya cevapsızlık gelecek günün minimumunu geçersiz
kılar. Gelecek minimumu için tek sağlam dilim yeterlidir. Bütün teklifler
stoksuzsa veya kullanılabilir turda ilgili sayfa planlanmamışsa minimum
NULL kalır. Kalite gerekçeleri duruma göre ayrı kaydedilir.

**Cimri:** ilk kayıtlı tarih geçmişi başlatır. Eksik tarih ve NULL fiyat
doldurulmaz. `day == captured_at` İstanbul tarihi olan kayıt yarım gündür;
görüntü daha sonra alınmış olsa bile fiyatı kullanılmaz. Ham kayıt fiyatı
günlük kanıtta kalır. Geçmiş ve gelecek boyunca birden fazla Cimri ürün
kimliği varsa pencere elenir.

**Örnek ve etiket:** fiyatı olan her geçerli başlangıç için geçmiş
`d−29…d`, gelecek `d+1…d+7`'dir. İlk gözlem günü birinci gündür; ilk uygun
başlangıç en erken `ilk gün + 29` olur. Geçmiş fiyat boşlukları satırı
otomatik elemez; 30 gün içindeki eksik başlangıç sayısı/oranı ve geçmiş
kapsam değişimleri kaydedilir. Başlangıcı olmayan gün `windows.jsonl`'a
girmez; gerekçesi `daily.jsonl` ve raporda kalır. Geçmişi henüz 30 gün
olmayan fiyatlı başlangıçlar tanılama için NULL etiketle saklanır.

Yedinci gelecek gün kapanmış ve en az altı günde güvenilir fiyat varsa
`100 × gelecek_minimum ≤ 95 × başlangıç` için etiket 1, aksi halde 0'dır.
Daha az gözlemde düşüş görülmüş olsa bile NULL'dır. Eşik tam sayı kuruşla
hesaplanır; eksik fiyat taşınmaz veya sıfır yapılmaz.

Kendi verimizde `primary`, `y_sabit`'tir: başlangıç akşam turunda planlanan
sayfa kümesi sabitlenir. Gelecekte yalnız bu kümeden o gün planlanan
sayfalar kullanılır; onların bütün cevapları aranır. Sonradan eklenen
sayfa bu minimuma girmez. Planlanmayan/eski pasif sayfanın fiyatı taşınmaz;
hiç ilgili sayfa planlanmadıysa o gün eksiktir. `tracked`, `y_izlenen`'dir:
o gün izlenen bütün sayfalar kullanılır. Gözlenen gün sayıları ve uygunluk
gerekçeleri iki hedef için ayrı tutulur. Cimri'de `primary` günlük
minimumdur, `tracked` NULL'dır. Kapsam fark oranının paydası yalnız iki
etiketi de hesaplanabilen pencerelerdir; olumlu satır sayısı bağımsız olay
sayısı değildir.

**Dosyalar.** `daily.jsonl` günlük fiyat, tur ve kalite gerekçelerini,
`windows.jsonl` başlangıç kapsamını, geçmişi ve iki hedefin gelecek
kanıtını taşır. `strict_windows.jsonl` tam 37 gün ve sabit kapsam
referansıdır. `report.json` ve `report.md` ürün, kaynak ve kapsam farkı
özetidir. Manifest (biçim 1, kural 2) görüntü SHA-256'sı ve beş çıktının
parmak izleriyle en son yazılır. Yarım veya uyuşmayan çıktı yeni klasörle
tekrarlanır. Aynı görüntü aynı dosyaları üretir.

`primary`, `tracked`, `target_end` ve `future_scope_change_days` gelecek
bilgisi taşır ve model girdilerine alınmaz.

**Sıkı çapraz kontrol.** `ml_label_check.py` aynı görüntüde eski
`own_series`, `market_series` ve `windows_for` hesaplarıyla anahtar,
fiyat, etiket ve gerekçeleri karşılaştırır. İki tarafta Cimri yarım günü
NULL yapılır. Eski envanterin kullanılmayan URL alanı `None` kalır.
Çapraz kontrol sıkı pencereye uygulanır. 6/7 kuralı ayrı sonuç verir.

| Çıkış | `labels` | `ml_label_check.py` |
|---|---|---|
| 0 | Dosyalar yazıldı, parmak izleri doğrulandı; sıfır etiket olabilir. | Bütün sıkı pencere kayıtları eşleşti. |
| 1 | Görüntü, mevcut klasör, veri veya dosya hatası. | Görüntü/manifest/dosya hatası ya da sıkı sonuç uyuşmazlığı. |
| 2 | Argüman hatası. | Argüman hatası. |
| 130 | Kullanıcı durdurdu. | Kullanıcı durdurdu. |

Yapay testler komutların ağ/DB açmadığını doğrular. Gerçek görüntüyle
yapılan çapraz kontrolün sonuçları
[uygulama geçmişindedir](gecmis.md#aşama-8-ml-gölge-mod-ve-tahmin-gösterimi).

### Model girdileri (`python -m app.ml features`)

Komut aynı görüntüyü doğrular ve `labels` ile ortak seri katmanını
kullanır. Kendi serisinde 22:00 başlangıcı, Cimri'de yarım günü
maskelenmiş fiyat kullanılır. Takvimi görüntü belirler. Girdiler
etiketler, canlı katalog ve çalışma anından bağımsız hesaplanır.

```powershell
$mlFeatureSnapshot = "artifacts\ml_veri_20261102_201315_398"
$mlFeatureOut = "artifacts\ml_girdi_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe -m app.ml features --snapshot $mlFeatureSnapshot --output-dir $mlFeatureOut
$LASTEXITCODE
```

Çıkış 0 rapor yolunu, kaynağa göre satır ve tanınmayan aile sayılarını
ve doğrulama sonucunu verir. Geçerli başlangıç yoksa sıfır satır başarıdır.
Çıkış 1 girdi, dosya veya mevcut klasör hatası, 2 argüman hatası, 130
kullanıcı kesmesidir.

**Satır şeması.** `metadata`, ürün kimliği ve anahtarı, kaynak,
başlangıç günü ve anı ile ayı taşır. `anchor_at` kendi serimizde akşam
turunun UTC bitişi, Cimri'de NULL'dır. Etiket dosyası zamanı `+00:00`,
girdi dosyası `Z` ile yazabilir. Bölmede birleştirme ürün/kaynak/gün
anahtarıyla yapılır. Ay ve ürün anahtarı çekirdek girdilere eklenmez.

`features` sabit alanlıdır (Pydantic `strict`, `extra=forbid`). Kaynak,
kimlik, ham fiyat, tarih ve gelecek alanları çekirdekten çıkarılır.
Eksikler NULL, sayılar sonlu olmalıdır. Kodlama, ölçekleme ve eksik
doldurma modelin eğitim aşamasına aittir.

`d` başlangıç günü ve `p(d)` geçerli başlangıç fiyatı olmak üzere:

| Çekirdek alan | Hesap ve eksik davranışı |
|---|---|
| `log_return_1d`, `log_return_7d`, `log_return_14d`, `log_return_30d` | `ln(p(d)/p(d−k))`. Tam lag tarihinde fiyat yoksa NULL; yakın tarihe geçilmez. |
| `ratio_min_7d` | `p(d)/min(p(d−6…d))`; mevcut fiyatlarla, başlangıç dahil. |
| `ratio_min_30d` | `p(d)/min(p(d−29…d))`; mevcut fiyatlarla. |
| `ratio_mean_30d` | `p(d)/ortalama(p(d−29…d))`; mevcut fiyatlarla. |
| `volatility_30d` | İki ucu da `d−29…d` içinde fiyatlı ardışık takvim günlerinin log değişimlerinin örnek standart sapması; en az iki geçiş gerekir, yüzdeyle çarpılmaz. |
| `change_count_30d` | Aynı geçerli geçişlerde fiyatın farklı olduğu durumların sayısı; hiç geçiş yoksa NULL. |
| `days_since_drop_30d` | Aynı geçişlerde `100×sonraki ≤ 95×önceki` olan son düşüşün bitişinden bugüne gün. Geçiş var/düşüş yoksa 31, geçiş yoksa NULL. |
| `drop_observed_30d` | Geçerli geçişlerde uygun düşüş görüldüyse true, görülmediyse false; hiç geçiş yoksa NULL. |
| `history_days` | İlk kaynak gözleminden başlangıca kadar takvim günü sayısı, başlangıç dahil; 30'a kırpılmaz. İlk gözlem tanımı 4.2 serisiyle aynıdır. |
| `missing_ratio_30d` | `d−29…d` içindeki eksik başlangıç fiyatı sayısı / 30. |
| `weekday` | Kategori dizgisi: Pazartesi `"0"`, Pazar `"6"`. |
| `brand`, `family`, `segment`, `capacity` | Marka, nesil, sürüm ve GB kapasitesi kategorileri; kapasite de dizgidir (örn. `"128"`). |

Minimum ve ortalama için tek fiyat yeterlidir. Takvim boşlukları
geçiş kurulmasını engeller. `d−30` sadece 30 günlük lag'e girer. Oynaklık,
değişim ve 30 günlük özet penceresi `d−29…d` aralığıdır. Cimri'de diğer
kaynak ürün kimliklerinin fiyatı NULL olur. Kendi kapsam değişikliği
geçmiş fiyatı silmez. API istatistik eşikleri bu hesaba uygulanmaz.

**Aile ve segment.** iPhone nesli, Galaxy S/A numarası, Xiaomi T ve
Redmi Note numarası ile POCO X numarası aileyi verir. Pro/Pro Max/Plus/mini/Air,
Ultra/FE/Plus/Edge, Pro/Pro Plus ve POCO Pro ilgili ailenin segmentleridir.
Redmi'nin son 4G/5G eki yalnız bu kategoride çıkarılır. Ek yoksa `standard`,
desen tanınmazsa marka + tam model ve `unknown` yazılır. Ürün kimliği ve ağ
kuralları bu kategorilerden bağımsızdır.

**Zaman sınırı.** Hesap en çok `d−30…d` fiyatlarını okur. Kendi serimizde
geçmiş turun bitişi başlangıç anını aşamaz. 0, 1 veya NULL etiketli bütün
geçerli başlangıçlar girdi oluşturur. Cimri'nin tarihsel ölçüm ve ilk
erişilebilirlik saati bilinmediğinden bu girdi tarihsel erişim kanıtı
sağlamaz.

**Dosyalar.** `features.jsonl` sıralı, tekil ve tipli satırlar,
`feature_schema.json` alan ve hesap sözleşmesi, `report.json` ve
`report.md` kaynak/ürün dökümüdür. En son yazılan manifest biçim ve kural
sürümü 1, giriş SHA-256'sı ve dört çıktı parmak izi taşır. Yazılan dosyalar,
şema, satır tipleri ve sıra tekrar doğrulanır. Yarım veya parmak izi
uyuşmayan çıktı yeni klasörle tekrarlanır.

**Sızıntı denetimi.** Yapay testler gelecek verisini değiştirip ortak
geçmiş girdilerin sabit kaldığını, geçmiş fiyat değiştirilince ilgili
girdinin değiştiğini sınar. Anahtarlar aynı görüntünün geçerli etiket
başlangıçlarıyla karşılaştırılır. `features` komutu etiket, DB, ağ ve
eğitim modüllerini yüklemeden çalışır.

### Zaman bölmesi ve ölçütler (`python -m app.ml split`)

Komut etiket ve girdi klasörlerini ağsız birleştirir. Manifestleri,
kural/şema sürümlerini, dosya parmak izlerini, ortak görüntü SHA-256'sını ve
başlangıç anahtarlarının tekil, sıralı ve birebir eşleşmesini doğrular.
Hedef sonu başlangıç + 7 gündür. Girdi uyuşmazlığında çıktı oluşmaz.

```powershell
$mlSplitLabels = "artifacts\ml_etiket_20261102_201553_161"
$mlSplitFeatures = "artifacts\ml_girdi_20261102_201744_673"
$mlSplitOut = "artifacts\ml_bolme_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe -m app.ml split --labels-dir $mlSplitLabels --features-dir $mlSplitFeatures --output-dir $mlSplitOut
$LASTEXITCODE
```

Çıkış 0; rapor yolu, ortak SHA-256, durum, kat ve başlangıç/saklı test
kayıt sayıları beklenir. `limited` (sınırlı), hesaplama hatası değil,
veride uygunluk engeli olduğunu belirtir. Çıkış 1 dosya/veri/mevcut klasör
hatası, 2 argüman hatası, 130 kullanıcı kesmesidir. Test açma seçeneği yoktur.

**Ana bölme.** Eğitim havuzu 0 veya 1 etiketli Cimri satırlarıdır. NULL
girdi dışlama nedeni değildir. Tekil uygun günlerin ilk `N×70//100`'ü
eğitim, `N×85//100`'e kadarı doğrulama, kalanı `test_reserved` olur.
Aynı tarihteki ürünler aynı bölümdedir. Kendi serimiz değerlendirme veya
etiketsiz, etiketsiz Cimri başlangıçları `unlabelled` olarak ayrılır.

**Purge.** Önceki bölümde hedef sonu, sonraki bölümün başlangıcından
kesinlikle önce olmalıdır. Erken düşüş hedef sonunu kısaltmaz. Ana bölmede
çıkarılanlar `purged_train` ve `purged_validation` olur. Girdi
pencerelerinin örtüşmesi tek başına dışlama nedeni değildir.
`first_anchor` ve `last_anchor` nominal sınırlar, rapor sayıları temizleme
sonrası üyelerdir. Kesin üyeler `assignments.jsonl` içindedir.

**Katlar.** İlk %85, saklı test sınırına göre temizlenir. Uygun aralıktaki
son dört tam takvim ayı, boş aylar dahil seçilir. Eğitim geçmişi genişler.
Kalibrasyon doğrulama ayından önceki 30 gündür. Eğitim, kalibrasyon ve
doğrulama hedef sonları sırasıyla kalibrasyon, doğrulama ve sonraki ay
başlangıcından önce olmalıdır. Katlar ana %70 kesimine göre kurulmadığından
uygun `purged_train` satırı bir kata girebilir. Dört tam ay olmadığında
veya bir dilim boş/tek sınıflı olduğunda kat durumu sınırlıdır. Bölme
sınırları ve eşikler sabittir.

**Saklı test.** Bölme raporu yalnız tarih aralığını ve kayıt sayısını,
atamalar anahtar ve rolü verir. `evaluation_targets` olağan doğrulama,
kat doğrulaması veya kendi değerlendirmesini seçer. Saklı test, sınırda
temizlenen satır ve bozuk kat üyeliği reddedilir. Genel puanlama
`test_reserved` rolünü kabul etmez.

**Ölçüt arayüzü.** `Target` anahtar, 0/1 etiket, rol, marka ve aileyi,
`Probability` aynı anahtar ve sınıf 1 olasılığını taşır.
`score_predictions(targets, probabilities, references, role=...)`
dizileri sırayla eşleştirir ve geçersiz/tekrarlı anahtarı, etiketi veya
[0,1] dışında veya sonlu olmayan olasılığı reddeder. Her kat ve birleşik puanlamadaki her
satır kendi eğitim diliminin R0 oranını kullanır.

| Alan | Anlamı ve sınırı |
|---|---|
| `average_precision` | scikit-learn average precision; trapez PR alanı değil. Taban olumlu oranla birlikte; boş/tek sınıfta NULL. |
| `brier` | `mean((p−y)^2)`, ikili [0,1] ölçeği. |
| `log_loss` | Float64, labels=[0,1]; yalnız bu hesapta olasılıklar makine epsilon sınırlarına kırpılır. |
| `reference_brier`, `brier_skill` | R0 vektörünün Brier kaybı ve `1−model_Brier/R0_Brier`; sıfır referansta skill NULL ve gerekçe. |
| `calibration` | On eşit genişlikli kova; son kova 1'i içerir. Sayı/ortalama tahmin/gerçekleşen oran; boşta ortalamalar NULL, 20'den az kayıtta düşük destek. |
| `breakdowns`, `macro` | Marka/aile/ürün kırılımı; yeterli ürünlerin eşit ağırlıklı ortalaması ve ölçüt başına kapsama. Ana sonuç bütün satırları ağırlıklandırır. |

Boş toplulukta puanlar NULL'dır. Tek sınıfta Brier ve log loss
hesaplanabilir. AP ve model seçimi için iki sınıf gerekir.

**Olumlu pencere kümeleri.** Aynı ürün ve kaynakta çakışan olumlu
`[d+1,d+7]` aralıkları ortak uç ve zincirleme örtüşme dahil birleştirilir.
Beşten az kümede skor yerine `insufficient_clusters` ve destek sayısı
yazılır. Küme sayısı bağımsız düşüş sayısından farklıdır. Makro ortalamada
yalnız yeterli ürünler kullanılır ve ölçüt başına kapsama yazılır.

**Güven aralığı.** `paired_bootstrap`, aynı doğrulama hedeflerinde
modelleri eşleştirir. 14 takvim günlük hareketli blok, 2.000 tekrar,
tohum 42 ve %95 güven düzeyi kullanılır. Boş günler korunur ve bloklar
eşit olasılıkla başlar. Örnek özgün takvim gün sayısına kırpılır, sonra
bu günlerdeki tüm ürünler alınır. İki model aynı örnekleri kullanır.
Tek sınıflı tekrarlar atlanır. En az 28 takvim günü ve 1.800 geçerli tekrar
gerekir. Aralık, AP farkının doğrusal %2,5 ve %97,5 yüzdelikleridir.
Bölme komutu planı çıkarır. Tahmin ve bootstrap ölçümü deneyde yapılır.

**Dosyalar.** `assignments.jsonl` anahtar ve rolü, `folds.json` kat
üyelerini ve dönemleri, `metrics_schema.json` hesap şemasını,
`report.json`/`report.md` uygunluğu taşır. En son yazılan manifest
biçim/bölme/ölçüt sürümü 1, ortak görüntü SHA-256'sı, iki giriş manifesti
ve beş çıktı parmak izi taşır. Dosya şeması, tekil anahtarlar, kat sınırı
ve saklı test sözleşmesi yeniden doğrulanır. Yarım çıktı yeni klasörle
tekrarlanır. X/y kopyası veya saklı test sınıf dağılımı üretilmez.

### Modeller ve deney (`python -m app.ml experiment`)

Komut etiket, girdi ve bölme kanıtlarını okuyarak her hazır katta
yeniden eğitim yapar. Puanlar, dört ileri yürüyen katın doğrulama
aylarına aittir. Ana %15 doğrulama, saklı test ve kendi serimiz ayrı
tutulur.

**Kanıt zinciri.** Giriş manifestleri, parmak izleri, ortak görüntü ve
başlangıç anahtarları doğrulanır. `assignments.jsonl`, `folds.json`,
`report.json` ve `report.md` yeniden üretilen planla bayt bayt,
`metrics_schema.json` kodun şemasıyla eşleşmelidir. Bu denetim
eğitim ve çıktıdan önce çalışır. Saklı test, etiketsiz, kendi kaynaklı,
girdisi eksik veya kat/purge sınırını aşan üye reddedilir.

```powershell
$mlExperimentLabels = "artifacts\ml_etiket_20261102_201553_161"
$mlExperimentFeatures = "artifacts\ml_girdi_20261102_201744_673"
$mlExperimentSplit = "artifacts\ml_bolme_20261102_202101_484"
$mlExperimentOut = "artifacts\ml_deney_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
$mlExperimentTimer = [System.Diagnostics.Stopwatch]::StartNew()
.venv\Scripts\python.exe -m app.ml experiment --labels-dir $mlExperimentLabels --features-dir $mlExperimentFeatures --split-dir $mlExperimentSplit --output-dir $mlExperimentOut
$mlExperimentExit = $LASTEXITCODE
$mlExperimentTimer.Stop()
$mlExperimentRun = [ordered]@{
    output_dir = $mlExperimentOut
    exit_code = $mlExperimentExit
    elapsed_seconds = $mlExperimentTimer.Elapsed.TotalSeconds
}
$mlExperimentRun | ConvertTo-Json | Set-Content -Encoding UTF8 ($mlExperimentOut + '_run.json')
Write-Output "Cikis kodu: $mlExperimentExit"
Write-Output "Sure (saniye): $($mlExperimentTimer.Elapsed.TotalSeconds)"
Write-Output "Klasor: $mlExperimentOut"
```

Kabuk süre ve çıkışı `ml_deney_<tarih-saat>_run.json` dosyasına kaydeder.
Bu dosya deney manifestinin dışındadır. Terminal uyarıları ayrı okunur.

Çıkış 0; rapor yolu, görüntü SHA-256, değerlendirilen kat ve doğrulama satırı
sayısı, ham/kalibre modellerin AP/Brier/log loss puanları ve seçim önerisi
beklenir. Çıkış 0 model başarısı anlamına gelmez; seçim sonucu
“karşılanmadı” veya “değerlendirilemedi” olduğunda da komut başarılıdır.
Çıkış 1 veri/dosya/eksik ML bağımlılığı/mevcut klasör hatası, 2 argüman
hatası, 130 kullanıcı kesmesidir. Test açma veya ayar arama seçeneği yoktur.

**Eğitim ve ön işlemler:** bütün modeller aynı çekirdek girdileri kullanır;
ay, ürün anahtarı/kimliği ve kaynak bilgisi modele verilmez. Her katta
modeller ve öğrenilen dönüşümler yalnız eğitim diliminden, kalibratörler
ayrı 30 günlük kalibrasyon diliminden öğrenir. Doğrulama etiketleri eğitim
ve kalibrasyona girmez.

| Model | Bugünkü kural |
|---|---|
| R0 | Eğitim diliminin olumlu oranını her satıra verir; kalibre edilmez. |
| R1 | `ratio_min_30d` için üst sınırları dahil 1,00 / 1,02 / 1,05 / 1,10 ve üzeri kovalar. Her kovada `(olumlu + 20 × R0) / (satır + 20)`; boş kova R0'a döner. |
| R2 | Sayısal eksikler eğitim medyanıyla doldurulur, eksiklik göstergeleri eklenir ve ölçeklenir; tamamen boş sütun korunur. Kategoriler one-hot, bilinmeyen kategori yok sayılır. L2 lojistik regresyon: C=1, lbfgs, en çok 1000 yineleme. |
| LightGBM | Sayısal eksikler NaN kalır; kategoriler eğitimden öğrenilen kodlara, bilinmeyenler NaN'a dönüşür. İkili amaç, 200 ağaç, öğrenme oranı 0,05, 15 yaprak, yaprakta en az 100 satır, L2=1; sınıf ağırlığı yok. Tek iş parçacığı, tohum 42, `deterministic=True`, `force_row_wise=True`. |

Platt sigmoid kalibrasyonu için R1, R2 ve LightGBM `FrozenEstimator`
ile sabitlenir. Olasılıklar `[1e-9, 1−1e-9]` aralığına kırpılıp log-odds'a
çevrilir. Kalibratör ayrı dilimde öğrenir. Eğim, kesişim ve sıralamanın
korunması raporlanır. Ham ve kalibre yedi vektör puanlanır. Ayarlar
`models.py` içindeki `MODEL_RULES` ve deney manifestindedir. Hiperparametre
araması yapılmaz.

**Ölçüm ve seçim önerisi:** kat puanları ve birleşik doğrulama puanları,
taban olumlu oranı, R0'a göre Brier skill, güvenilirlik kovaları,
marka/aile/ürün kırılımları ve yeterli ürünlerin makro ortalamaları
hesaplanır. Her satır kendi katının R0 olasılığını taşır. AP farkının
yukarıda tanımlanan tarih bloklu güven aralığı üç çiftte hesaplanır:
LightGBM + Platt − R2 + Platt (seçim), R1 + Platt − R0 ve
R2 + Platt − R1 + Platt (bilgi).

LightGBM + Platt için dört hazır kat, AP farkı güven aralığının alt sınırının
0'dan büyük olması, birleşik Brier ve log loss değerlerinin R2 + Platt'tan
büyük olmaması birlikte aranır. Sonuç şu sırayla belirlenir:

| Durum | Sonuç |
|---|---|
| Dört kat hazır değil | `not_evaluable` — Değerlendirilemedi. |
| Dört kat hazır, hesaplanan koşullardan en az biri sağlanmıyor | `not_met` — Karşılanmadı; başka koşulun aralığı/puanı NULL olsa bile. |
| Dört kat hazır, sağlanmayan koşul yok, en az bir koşul hesaplanamıyor | `not_evaluable` — Değerlendirilemedi. |
| Bütün koşullar sağlanıyor | `met` — Karşılandı. |

NULL ölçüm gerekçesiyle saklanır. Seçim önerisi `decides_model=False` ve
`model_frozen=False` olarak raporlanır. Son model ve saklı test için
[dondurma adımlarını](#model-dondurma-ve-saklı-test-python--m-appml-freeze-final-test) izle.

**Çıktılar:** yeni klasöre yazılır; var olan klasöre dokunulmaz.

| Dosya | İçerik |
|---|---|
| `predictions.jsonl` | Yalnız hazır katların doğrulama anahtarı, ayı, etiketi ve yedi model olasılığı. Eğitim, kalibrasyon, saklı test ve kendi serimiz tahminleri yazılmaz. |
| `models.json` | Kat başına R0 oranı, R1 kovaları, R2 katsayıları/yakınsama bilgisi, LightGBM ağaç sayısı/kazanç önemleri ve Platt katsayıları. Yeniden yüklenebilir eğitilmiş model dosyası değildir. |
| `report.json` | Kat ve birleşik puanlar, bütün kırılımlar, güvenilirlik kovaları, güven aralıkları, seçim koşulları/gerekçeleri, kural ve kütüphane sürümleri. |
| `report.md` | Puanlar, kat AP'leri, fark aralıkları, seçim sonucu, güvenilirlik tabloları, ürün makro/marka özeti ve sınırların Türkçe görünümü. |
| `manifest.json` | En son yazılan tamamlanma kaydı; görüntü SHA-256, etiket/girdi/bölme manifestlerinin SHA-256 değerleri, bölme/ölçüt/deney kuralları, kütüphane sürümleri ve dört çıktı parmak izi. |

Okuyucu parmak izlerinin yanında tahminlerin hazır kat üyeleriyle tam
eşleşmesini, etiketleri ve [0,1] olasılıklarını doğrular. Rapor
bayrakları dondurma, saklı test ve kendi seri puanlamasının deney
kapsamı dışında olduğunu gösterir. Yarım deneme yeni klasör gerektirir.

#### Gerçek deneyin ilk değerlendirmesi

3 Kasım Cimri deneyinde LightGBM + Platt'ın AP farkı güven aralığı
sıfırı içerdi ve seçim sonucu `not_met` oldu. Ön kayıt kuralıyla
[R2 + Platt donduruldu](#4-kasım-2026-dondurma-ön-kaydı).

Birleşik R0, kat başına eğitim oranını taşır. Kat içi sıralamayı koruyan
kalibrasyon katlar arası ölçeği ve birleşik AP'yi değiştirebilir.
Markalar arası AP, farklı taban oranlarıyla yorumlanır. Ürün makrosu
yalnız destekli ürünleri kapsar. Bu ilk ölçüm Cimri dönemine aittir.
[Deney kayıtları, puanlar ve yorumlar](arsiv/teknik_2026-11-23.md#gerçek-deneyin-ilk-değerlendirmesi)


### Model dondurma ve saklı test (`python -m app.ml freeze`, `final-test`)

İki komut da etiket, girdi ve bölme klasörlerini ağsız okur.
Çıkış 0 başarı, 1 girdi/dosya/veri veya mevcut klasör hatası, 2 argüman
hatası, 130 kullanıcı kesmesidir. `freeze` model seçimini deneyden
türetir. `final-test` için dondurulan modelin ön kayıtlı SHA-256 değeri
gerekir.

| Deney seçim sonucu | Dondurulan model |
|---|---|
| `met` | LightGBM + Platt |
| `not_met` | R2 + Platt (en güçlü referans) |
| `not_evaluable` | Dondurulmaz; çıkış 1. |

T, saklı testin ilk günüdür. Geliştirme satırı, ana bölmede eğitim,
doğrulama veya `purged_train` rolündeki etiketli Cimri satırıdır ve hedef
sonu T'den öncedir. Saklı test, `purged_validation`, etiketsiz ve kendi
kaynaklı üyeler geliştirme diliminde reddedilir.

| Dilim | Kural |
|---|---|
| Eğitim | Geliştirme satırı, başlangıç < T − 30 gün ve hedef sonu < T − 30 gün. Doğrulama dönemi de buna girer, bu yüzden dondurulan model kat modellerinden daha geniş veriyle kurulur. |
| Kalibrasyon | T − 30 gün ≤ başlangıç < T ve hedef sonu < T. |

R0 ve seçilen model, kat modelleriyle aynı `fit_models` ve `MODEL_RULES`
ayarlarıyla kurulur. Eğitim dilimi yukarıdaki son model dilimidir.

#### `freeze`

```powershell
$mlFreezeOut = "artifacts\ml_model_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe -m app.ml freeze --labels-dir <ETIKET> --features-dir <GIRDI> --split-dir <BOLME> --experiment-dir <DENEY> --output-dir $mlFreezeOut
```

Önce `experiment` bölümündeki kanıt zinciri doğrulanır ve bölme
bayt bayt yeniden üretilir. Deney klasörü doğrulandıktan sonra model
seçilir. Yalnız geliştirme dilimleri kullanılır. Model yazımının sonunda
aşağıdaki yükleme denetimi yapılır. Manifest en son yazılır.

| Dosya | İçerik |
|---|---|
| `model.pkl` | Dondurulan model ve R0 (pickle, protokol 5). |
| `model.json` | Seçimin gerekçesi (deney sonucu ve değerleri), dilim sınırları ve sayıları, R0 oranı, R2 katsayıları/yakınsama veya LightGBM önemleri, Platt eğimi/kesişimi ve sıralamanın korunup korunmadığı, deneydeki birleşik doğrulama puanları. |
| `calibration_predictions.jsonl` | Kalibrasyon dilimindeki anahtar, etiket, R0 ve model olasılıkları; yükleme denetiminde kullanılır. |
| `report.md` | Türkçe özet. |
| `manifest.json` | Görüntü SHA-256, etiket/girdi/bölme manifestlerinin SHA-256 değerleri, deney manifestinin SHA-256'sı, bölme/ölçüt/model/son kuralları, kütüphane sürümleri, dosya parmak izleri ve `test_opened=false`. |

Çıktıda model, dilim sayıları, Platt sıralama bilgisi ve ön kayda
girecek **model manifest SHA-256** değeri bulunur. Sıralamanın korunmaması
raporlanır ve çıkış 0 kalır. Aynı girdi, kod ve ortam `model.pkl` dahil
aynı baytları üretir.

#### 4 Kasım 2026 dondurma ön kaydı

Deney seçim koşulu karşılanmadığı için **R2 + Platt** donduruldu. Bu
ön kayıt saklı test açılmadan Git'e gönderildi ve model seçimi bu
SHA-256 ile sabitlendi. Model klasörü
`artifacts/ml_model_20261104_104617_170/` (Git dışında).

Ön kayıtlı **model manifest SHA-256** değeri aşağıdadır.

```text
89c819ed7c9f5eaf0dcc11c8f403a4439f53cfad2527d973646b71474fba4cf2
```

Kanıtlar: `artifacts/ml_etiket_20261102_201553_161/`,
`artifacts/ml_girdi_20261102_201744_673/`,
`artifacts/ml_bolme_20261102_202101_484/` ve
`artifacts/ml_deney_20261103_135053_501/`.

| Dilim | Satır | Olumlu | İlk başlangıç | Son başlangıç | En geç hedef sonu |
|---|---:|---:|---|---|---|
| Eğitim | 14.923 | 1.517 | 7 Kasım 2025 | 27 Temmuz 2026 | 3 Ağustos 2026 |
| Kalibrasyon | 1.254 | 148 | 4 Ağustos 2026 | 26 Ağustos 2026 | 2 Eylül 2026 |

Saklı test 3 Eylül 2026'da başlar. R2 yakınsadı, Platt sıralamayı
korudu ve 1.254 kalibrasyon kaydının olasılığı yeniden üretildi.
`test_opened=false`. Python 3.13.15, NumPy 2.5.3, scikit-learn 1.9.1 ve
LightGBM 4.7.0 sürümleri manifestte kayıtlıdır.
[Ön kaydın ayrıntılı kanıtı](arsiv/teknik_2026-11-23.md#4-kasım-2026-dondurma-ön-kaydı)


#### Model yükleme (pickle güvenliği)

`load_frozen_model` sırayla şu denetimleri yapar.

1. Beklenen manifest SHA-256 değeri 64 onaltılık hanedir ve
   `manifest.json` parmak iziyle eşleşmelidir.
2. Biçim, tamamlanmış durum, görüntü ve etiket/girdi/bölme manifestleri,
   kurallar, model adı ve dosya kümesi uyuşmalıdır. `test_opened=false`
   ve Python, NumPy, scikit-learn, LightGBM sürümlerinin birebir eşitliği
   aranır.
3. Dört dosyanın parmak izi, `model.json` seçim sonucu ve model
   eşleşmesi doğrulanır. Kalibrasyon sıralı ve tekildir. Saklı test
   anahtarı reddedilir.
4. Bu denetimlerden sonra pickle açılır ve beklenen sınıf doğrulanır.
5. Kanıttan kurulan kalibrasyon diliminde anahtar, etiket ve olasılıklar
   kayıtla birebir eşleşmelidir.

Sürüm değişirse yükleme reddedilir. Yeniden dondurma yeni model ve SHA-256
üretir ve ayrı kullanıcı kararı gerektirir. Gölge çalışması mevcut
model ve sürümleri kullanır.



#### `final-test`

```powershell
$mlFinalSha = "<ön kayıtta yazılan model manifest SHA-256>"
$mlFinalOut = "artifacts\ml_son_test_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe -m app.ml final-test --labels-dir <ETIKET> --features-dir <GIRDI> --split-dir <BOLME> --model-dir <MODEL> --expected-model-sha256 $mlFinalSha --output-dir $mlFinalOut
```

Komut yeni çıktı klasörü, kanıt zinciri ve ön kayıtlı SHA-256
kontrolünden sonra modeli açar. Hata olursa çıkış 1 ile saklı testten
önce durur. Yalnız bölme raporundaki sayıyla eşleşen etiketli Cimri test
satırları alınır. `score_reserved_test` ve `reserved_test_bootstrap`
yalnız saklı test rolünde model ve R0'ı puanlar. AP, Brier, log loss,
Brier skill, kovalar, kırılımlar, makro ortalama ve 14 günlük bloklarla
%95 AP farkı aralığı hesaplanır.

**Okuma koşulları.** Brier skill > 0 ve AP farkı güven aralığının alt
sınırı > 0 birlikte aranır. Hesaplanan bir koşul sağlanmazsa `not_met`,
böyle bir koşul yokken eksik hesap varsa `not_evaluable`, ikisi sağlanırsa
`met` olur. Rapor `decides_model=false` ve `model_changed=false` taşır.
Geçerli raporda komut çıkışı 0'dır.

| Dosya | İçerik |
|---|---|
| `predictions.jsonl` | Yalnız saklı test anahtarları, etiket, R0 ve model olasılığı. |
| `report.json` | Kurallar, model manifest SHA-256, puanlar, aralık, okuma sonucu, deneydeki doğrulama puanları; `test_opened=true`, `own_source_scored=false`, `model_changed=false`. |
| `report.md` | Türkçe özet: puanlar, fark aralığı, okuma koşulları, doğrulama aylarıyla yan yana tablo, güvenilirlik, makro/marka, sınırlar. |
| `manifest.json` | En son yazılan tamamlanma kaydı; `test_opened=true`, model manifest SHA-256 ve dosya parmak izleri. |

Yazım sonrası anahtarlar ve etiketler saklı test üyeleriyle birebir
eşleşmeli, olasılıklar [0,1] aralığında ve rapor bayrakları tutarlı olmalıdır.

**Tek açılış işletim kuralıdır.** Ön kayda alınan SHA-256 testten önce
Git'te korunur. `final-test` komutu teknik olarak aynı çıktıyı yeniden
üretebilir. Saklı testi yeniden çalıştırma. Model veya ayar seçimi
geliştirme verisiyle yapılır. Yaklaşık sekiz haftalık Cimri dönemindeki 14 günlük blok
sayısı sınırlıdır. Örtüşen pencereler bağımsız düşüş sayısını vermez.
Kendi serimiz gölge modda değerlendirilir. Doğrulama puanları ise
farklı eğitim dilimindeki kat modellerine aittir.


#### 4 Kasım 2026 saklı test sonucu

Saklı test, [ön kayıtlı modelle](#4-kasım-2026-dondurma-ön-kaydı)
bir kez açıldı. Brier skill ve AP farkı aralığının alt sınırı pozitifti.
Okuma koşulu `met` oldu. Dosya bütünlüğü, üyelik, ölçütler ve güven
aralığı kayıtlı olasılıklardan doğrulandı. Kanıt klasörü
`artifacts/ml_son_test_20261104_112007_023/`. Kapsam ve puanlar
[README'dedir](../README.md#-güncel-kapsam).

Ürün düzeyi ve POCO marka kırılımı için olumlu küme desteği yetersizdi.
0,2–0,3 ve 0,3–0,4 kovalarında gerçekleşme ortalama tahminden yüksekti.
Sonuç bu Cimri dönemiyle sınırlıdır. Kendi kaynağımızda gösterim
[ayrı gölge kapısına](#gölge-değerlendirmesi-python--m-appml-shadow-evaluate)
bağlıdır.
[Saklı testin ayrıntılı kanıtı](arsiv/teknik_2026-11-23.md#4-kasım-2026-saklı-test-sonucu)


### Gölge mod tahmin kaydı (`python -m app.ml shadow-predict`)

Komut [dondurulan modelle](#4-kasım-2026-dondurma-ön-kaydı) kendi
serimizde sonraki 7 günde en az %5 fiyat düşüşü olasılığını kaydeder.
Tahmin dosyalarını değerlendirme `shadow-evaluate`, günlük üretim
`shadow-daily` ile yapılır. `shadow-predict` yalnız görüntü klasöründen
ağsız çalışır. Tarama kilidini almadan, aktif tur sırasında da çalışabilir.
[Gölge mod planı](../proje_plani.md#gölge-mod-kalan-sıra-6-4-kasım-planı)

```powershell
$mlShadowOut = "artifacts\golge_deneme_$(Get-Date -Format yyyyMMdd_HHmmss_fff)"
.venv\Scripts\python.exe -m app.ml shadow-predict --snapshot <GORUNTU_KLASORU> --output-dir $mlShadowOut
$LASTEXITCODE
```

`--snapshot` bir [veri görüntüsü](#veri-görüntüsü-python--m-appml-snapshot)
klasörüdür; `--output-dir` yeni bir klasördür. İsteğe bağlı `--config`
(varsayılan `config/shadow.json`) ve `--records-dir` (varsayılan ayardaki
`records_dir`, yani `data/ml/golge`) verilebilir.

**Model.** `load_experiment_inputs` etiket, girdi ve bölmeyi,
`load_frozen_model` ön kayıtlı SHA-256, dosya parmak izleri, kütüphane
sürümleri ve kalibrasyonun yeniden üretimini doğrular. Varsayılan ayar
`data/ml/golge/kanitlar/{labels,features,split,model}/` altında orijinal
kanıtların birebir kopyalarını bekler. Eksik veya değişmiş kanıt
çıkış 1 verir.

**Satırlar.** `feature_rows` ile `start_day` ve sonrasındaki kayıtsız
başlangıçlar için tek satır üretilir. Son gün, görüntü anından önceki
kapanmış İstanbul günüdür.

| Gerekçe kodu | Anlamı |
|---|---|
| `history_below_30` | Geçmiş 30 günden az (`history_days`); **olasılık verilmez** (`probabilities` NULL). |
| `recent_missing_over_30_percent` | `d−13…d` içinde 22:00 fiyatı olmayan gün sayısı 14 günün %30'unu aşıyor (en az 5 gün); olasılık yazılır, satır gösterilebilir sayılmaz. |
| `family_not_in_training` | Ürün ailesi dondurulan modelin eğitim diliminde yok; olasılık yazılır, gösterilebilir sayılmaz. |

Gerekçe yoksa satır `showable` olur. `missing_days_14` eksik gün
sayısıdır. Olasılık anahtarları `r0` ve model adıdır (`r2_platt`).
`recorded_after_days`, görüntünün İstanbul tarihi eksi başlangıç
günüdür. 1 ertesi gün, daha yüksek değer geç veya geriye dönük kayıttır.
Girdiler başlangıcın 22:00 turuyla sınırlıdır.

**Çıktı klasörü.** Yeni klasöre yazılır, `manifest.json` en son oluşur:

| Dosya | İçerik |
|---|---|
| `predictions.jsonl` | Ürün ve güne göre sıralı, tekil satırlar: anahtar, `anchor_at`, `recorded_after_days`, girdiler, `missing_days_14`, gerekçeler, `showable`, olasılıklar. |
| `report.md` | Türkçe özet: sayılar, gerekçe dağılımı ve günlük döküm. |
| `manifest.json` | Biçim/kural sürümü, model adı ve manifest SHA-256'sı, görüntü SHA-256'sı ve okuma anı, son kapanmış gün, başlangıç günü, kütüphane sürümleri, özet ve dosya parmak izleri. |

Yazımdan sonra parmak izi, alan ve sıra, [0,1] olasılık aralığı,
gerekçe/`showable` uyumu ve satır özeti doğrulanır. Parmak izi yenilenmiş
tutarsız veri de reddedilir.

**Resmî kayıt.** `records_dir` altında doğrudan `tahmin_` önekini ve
tamamlanmış manifesti taşıyan klasörler geçerlidir. Kayıtlı ürün/gün
yeniden tahmin edilmez. Aynı anahtarın iki klasörde olması, başka model
veya uyumsuz SHA-256 çıkış 1 verir. Diğer yollar deneme çıktısıdır. Yeni
satır yoksa çıkış 0 ile klasör oluşturmadan durur.

Envanter, model doğrulama, tahmin ve yazım `records_dir/tahmin.lock`
altında yürür. Deneme dahil `shadow-predict` ile `shadow-daily` bu
kilidi kullanır. Meşgul kilit beklemeden çıkış 3 verir. Süreç bitince
işletim sistemi kilidi bırakır. Kilit dosyası diskte kalabilir.

| Çıkış | Anlamı |
|---|---|
| 0 | Kayıt yazılıp doğrulandı veya yeni kayıt yoktu. |
| 1 | Klasör var; ayar, görüntü, model/SHA, kanıt klasörü, kayıt klasörü ya da dosya hatası; ML kütüphaneleri eksik. |
| 2 | Argüman hatası. |
| 3 | Aynı resmi kayıt dizininde başka bir gölge tahmin yazıcısı çalışıyor. |
| 130 | Kullanıcı durdurdu (manifestsiz klasör kalır, kayıt sayılmaz). |

Kendi seri girdileriyle Cimri eğitim girdilerinin dağılımı farklıdır.
Bu durum olasılık ölçeğini etkileyebilir. `showable` kayıt yeterliliğidir.
Gösterim kararı için gölge değerlendirmesi ve onay gerekir. Kayıt parmak
izleri yerel bütünlüğü denetler.
[İlk deneme ve bağımsız doğrulama](arsiv/teknik_2026-11-23.md#gölge-mod-tahmin-kaydı-python--m-appml-shadow-predict)


### Günlük gölge çalışması (`python -m app.ml shadow-daily`)

`app/ml/daily.py` önce `API_DATABASE_URL` okuma hesabıyla `snapshot`,
ardından görüntüden `shadow-predict` çalıştırır. Veritabanı salt okunur
kullanılır. Tahmin aşaması ağsız ve mevcut modelle çalışır.

```powershell
# Kullanıcı ortamına bir kez; parola yalnız pgpass.conf'ta kalır.
[Environment]::SetEnvironmentVariable('API_DATABASE_URL', 'postgresql://fiyat_takip_api@localhost:5432/fiyat_takip', 'User')
$env:API_DATABASE_URL = [Environment]::GetEnvironmentVariable('API_DATABASE_URL', 'User')
.venv\Scripts\python.exe -m app.ml shadow-daily
$LASTEXITCODE
```

`--config AYAR_DOSYASI` varsayılan `config/shadow.json` yerine geçer.
`--scheduled` sadece log başlığını işaretler. `run_logged`, stdout,
stderr ve son çıkışı `data/logs/golge_<yerel tarih-saat>.log` dosyasına
yazar. `LOG_DIR` klasörü değiştirir. Log açılamazsa komut veri okumaz.
`pythonw.exe` ile de log yazılır.

**Bekleme.** Ortak tarama kilidi sadece görüntü okumasında tutulur.
Kilit doluysa veya DB'de `running` tur çıkış 3 üretirse komut 5
dakikada bir, monoton saatle en çok 90 dakika yeniden dener. Süre dolarsa
çıkış 3 ile tahmin aşamasına geçmeden durur. Diğer görüntü hataları
tekrar denenmez. Yarım turu toplama akışı uzlaştırır.

**Dosyalar.** Zaman damgası İstanbul saatinde, mikrosaniye içerir. Varsayılan
kayıt dizini `data/ml/golge/` altında:

| Yol | İçerik |
|---|---|
| `kanitlar/{labels,features,split,model}/` | Dondurulmuş modelin değişmeyen kanıtları. |
| `goruntuler/veri_<zaman>/snapshot.json` | O çalışmada alınan ve tahmin manifestinde SHA-256'sı kayıtlı görüntü. |
| `tahmin_<zaman>/` | Yukarıdaki değişmez resmi tahmin dosyaları; manifest en son yazılır. |
| `tahmin.lock` | Elle ve günlük tahmin yazıcısının ortak kilit dosyası. |

İlk çalışma 27 Ekim 2026'dan son kapanmış güne kadar kayıtsız
başlangıçları doldurur. Sonraki çağrılar yeni görüntü ve log alır.
Aynı başlangıçlar yeniden yazılmaz. Tahmin kilidi meşgulse çıkış 3 ile
hemen durur, 90 dakikalık bekleme burada uygulanmaz.

| Çıkış | Anlamı |
|---|---|
| 0 | Görüntü ve tahmin doğrulandı veya bütün başlangıçlar zaten kayıtlıydı. |
| 1 | Log, okuma adresi/rolü, görüntü, ayar, kanıt, model veya dosya hatası. |
| 2 | Argüman hatası. |
| 3 | 90 dakika sonunda tur/keşif/DB `running` sürüyor veya kayıt yazıcısı meşgul. |
| 130 | Kullanıcı durdurdu; tamamlanmamış tahmin klasörü resmi kayıt sayılmaz. |

**Windows görevi.** İlk elle çalışmanın sonucu doğrulandıktan sonra kullanıcı
kurar; betik UTF-8 BOM'ludur ve yönetici izni istemez:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\golge_zamanlayici_kur.ps1
# Geri almak için:
powershell -ExecutionPolicy Bypass -File scripts\golge_zamanlayici_kur.ps1 -Kaldir
```

Görev `\FiyatTakip\GolgeTahmin`, her gün 11:00'de
`.venv\Scripts\pythonw.exe -m app.ml shadow-daily --scheduled` çalıştırır.
Çalışma klasörü proje köküdür; konsol penceresi açılmaz. `StartWhenAvailable`
açıktır, kaçan tetikleme uygun oturumda telafi edilir; komut eksik günleri
bulur. Kullanıcının oturumu açık olmalıdır (`Interactive`, `Limited`);
ikinci tetikleme atlanır (`IgnoreNew`), süre sınırı 2 saattir, pilde de
çalışır. Bilgisayarı uyandırmaz. Kullanıcı ortamında `API_DATABASE_URL`
tanımlı değilse kurulmaz; kaldırma için bu değişken aranmaz. Tekrar kurulum
aynı görevi günceller; fiyat toplama ve keşif görevlerine dokunmaz.

İlk elle çalışma, yinelenmeme, görev kurulumu ve ilk otomatik
çalışma tarihli kanıtlarıyla arşivlenmiştir.
[İşletim kabul kayıtları](arsiv/teknik_2026-11-23.md#günlük-gölge-çalışması-python--m-appml-shadow-daily)
· [Güncel işletim kapsamı](../README.md#-güncel-kapsam)


### Gölge değerlendirmesi (`python -m app.ml shadow-evaluate`)

`app/ml/shadow_evaluation.py` kayıtlı olasılıkları yeni görüntünün
etiketleriyle karşılaştırır. Yalnız dosya okur ve mevcut olasılıkları
puanlar. Gölge görevinin ilk otomatik çalışmasını beklemeden geçerli
tahmin kayıtlarıyla değerlendirilebilir.

```powershell
$env:API_DATABASE_URL = [Environment]::GetEnvironmentVariable('API_DATABASE_URL', 'User')
$shadowStamp = Get-Date -Format yyyyMMdd_HHmmss_fff
$shadowSnapshot = "data\ml\golge\goruntuler\veri_degerlendirme_$shadowStamp"
$shadowReport = "data\ml\golge\degerlendirme_$shadowStamp"
.venv\Scripts\python.exe -m app.ml snapshot --output-dir $shadowSnapshot
if ($LASTEXITCODE -eq 0) {
    .venv\Scripts\python.exe -m app.ml shadow-evaluate --snapshot $shadowSnapshot --output-dir $shadowReport
    $LASTEXITCODE
}
```

`--snapshot` ve `--output-dir` zorunludur. Çıktı klasörü yeni olmalıdır.
`--config AYAR` varsayılan `config/shadow.json` yerine geçer. Sonucu
görüntünün okuma anı belirler.

**Kanıt zinciri.** `load_experiment_inputs` ve `verify_model_outputs`
ön kayıtlı manifesti ve dosya parmak izlerini doğrular. R0 için
dondurulan Cimri eğitim oranı JSON'dan okunur. Envanter `tahmin.lock`
altında belleğe alınır, sonra kilit bırakılır. Kayıt manifestlerinin
SHA-256 değerleri rapora alınır. Başka model, yinelenen anahtar, bozuk
başlık ve kayıt görüntüsünden eski görüntü reddedilir. Yarım klasörler
sağlık raporunda görünür.

Girdi yeniden hesaplanır. Ürün/gün, `product_key`, `anchor_at`,
özellikler, eksik gün, aile, geçmiş, `showable` ve ilk kayıt anından
hesaplanan `recorded_after_days` eşleşmelidir. Uyuşmazlık raporu
durdurur. Olasılık ilk resmi dosyadan alınır.

**Asıl topluluk**, geçmişi en az 30 gün olan, olasılığı kayıtlı,
`y_sabit` etiketi 0/1 ve `showable` olan `own_evaluation` satırlarıdır.
Tüm uygun satırlar ve `y_izlenen` ayrı puanlanır. İki etiketi de
bulunan gösterilebilir kayıtlar kapsam farkı için eşleştirilir.
NULL etiket puan dışındadır. Gösterim kapısı asıl topluluğa dayanır.

AP, Brier, log loss, Brier skill, güvenilirlik ve kırılımlar mevcut
`METRIC_RULES` ile hesaplanır. Tek sınıfta AP NULL, Brier ve log loss
hesaplanabilir. Desteksiz ürün ve marka hücreleri yetersiz görünür.
`own_evaluation_bootstrap` mevcut tarih bloklu AP farkını yalnız
`own` ve `own_evaluation` için hesaplar. Kısa dönem veya tek sınıfta
aralık gerekçeli olarak NULL kalır. AP farkı ve aralığı bilgi amaçlıdır.

**Kapı koşulları.** Asıl sonuçta ilk ve son etiketli başlangıç arasında
iki uç dahil en az 60 takvim günü, aralığın içinde 1–30 Kasım 2026'nın
tamamı, Kasım dışında en az 14 farklı etiketli gün ve en az 30 olumlu
pencere kümesi gerekir. Kasım içindeki boş günler ayrıca raporlanır.

Veri desteği yetersizse sonuç `not_evaluable` olur. Destek yeterliyse
Brier skill > 0, ortalama olasılık ile gerçekleşme farkı ≤ 0,05 ve en
az 20 satırlı her kovada fark ≤ 0,15 aranır. Destekli kova yoksa kova
koşulu belirsizdir. Hesaplanan bir performans koşulu sağlanmazsa
`not_met`, böyle bir sonuç yokken koşul belirsizse `not_evaluable`,
hepsi sağlanırsa `met` olur. Yuvarlama toleransı mutlak 1×10⁻¹²'dir.

Kasım ve diğer günler, `missing_ratio_30d ≤ 0,10` ve `> 0,10`,
22 Kasım öncesi ve sonrası bilgi amaçlı kırılımlardır. İşletim kuralı,
kesin değerlendirmeyi bir kez 5 Ocak 2027 görüntüsüyle yapmaktır.
`final_date_matches` görüntünün İstanbul tarihini doğrular. Tek
çalıştırma ve arayüz açılışı ayrı işletim adımlarıdır.

**Kayıt sağlığı.** Görüntünün İstanbul tarihi başlangıçtan bir gün sonraysa kayıt ertesi
gün sayılır. Daha geç kayıt, yalnız en erken kayıt görüntüsündeyse ilk
toplu doldurmadır. Diğerleri geç kayıttır. Eksik resmî tahmin, başlangıç fiyatı olmayan gün,
henüz gözlenmemiş ürün/gün, NULL etiket ve yarım klasör ayrı sayılır.

**Çıktılar.** Aynı girişler aynı baytları verir; manifest en son yazılır:

| Dosya | İçerik |
|---|---|
| `evaluations.jsonl` | Ürün/gün sıralı kayıtlar, ilk girdiler/olasılıklar, kaynak klasör/zaman, yeterlilik, gerçek birincil/ikincil etiket ve gelecek pencere kanıtları. |
| `report.json` | Kaynak manifestleri ve SHA'lar, kurallar, topluluklar, R0/model puanları, aralık, koşullar, kırılımlar ve kayıt sağlığı. |
| `report.md` | Türkçe puan, koşul, güvenilirlik kovası ve günlük sağlık tabloları. |
| `manifest.json` | Tamamlanma/kural sürümleri, giriş zinciri ve çıktı dosyalarının SHA-256'ları. |

Okuyucu parmak izi, satır sırası ve tekilliği, topluluk sayısı, kapı,
özet ve Türkçe raporu çapraz doğrular. Parmak izleri yerel bütünlük
kontrolüdür.

| Çıkış | Anlamı |
|---|---|
| 0 | Geçerli rapor yazılıp doğrulandı; kapının sonucu karşılandı/karşılanmadı/değerlendirilemedi olabilir. |
| 1 | Klasör var; ayar, görüntü, model/kanıt, kayıt/girdi uyumu veya dosya hatası; eksik bağımlılık. |
| 2 | Argüman hatası. |
| 3 | Kayıt kilidi meşgul; daha sonra yeniden denenir. |
| 130 | Kullanıcı durdurdu; manifesti oluşmamış çıktı tamamlanmış rapor sayılmaz. |

İlk gerçek değerlendirme ve bağımsız puan denetimi arşivdedir.
[İlk değerlendirme kanıtı](arsiv/teknik_2026-11-23.md#gölge-değerlendirmesi-python--m-appml-shadow-evaluate)
· [Güncel ara rapor](../README.md#-güncel-kapsam)


### Güvenilirlik grafiği (`python -m app.ml reliability-chart`)

`app/ml/reliability.py` saklı test veya gölge raporundaki kovaları
aynı değerlerle bağımsız SVG'ye çevirir. Sunum ve ara/kesin rapor için
kullanılabilir.

```powershell
.venv\Scripts\python.exe -m app.ml reliability-chart --report <RAPOR_KLASORU> --output "artifacts\ml_grafik_<tarih>\<ad>.svg"
```

| Rapor klasörü | Çizilen kovalar |
|---|---|
| Saklı test (`final-test` çıktısı; manifestte `test_opened`) | Dondurulan modelin saklı test kovaları |
| Gölge değerlendirme (`shadow-evaluate` çıktısı; manifestte `kind: shadow_evaluation`) | Dondurulan modelin asıl sonuç (gösterilebilir, etiketli) kovaları; kapı da bu kovaları kullanır |

**Okuma.** Yatay eksen ortalama olasılık, dikey eksen en az %5
düşüşün gerçekleşme oranıdır. Nokta köşegenin üstündeyse tahmin düşük,
altındaysa yüksektir. En az 20 satırlı kovalar dolu daireyle çizilir ve
birbirine bağlanır. Daha az satırlı kovalar boş dairedir. Çubuklar satır sayısını,
başlık rapor türü, dönem, satır sayısı ve `final_date_matches` durumunu
gösterir.

**Doğrulama.** Manifest `complete` olmalı ve `report.json` parmak iziyle
eşleşmelidir. On kovanın sınır, [0,1] aralığı, sayı, destek işareti,
ortalama ve toplamları doğrulanır. Çıktı rapor klasörü dışında yeni
bir `.svg` olmalıdır. Nokta ve çubukların `data-*` değerleri rapora
karşı yeniden okunur. Doğrulanamayan çıktı silinir. Aynı rapor aynı
baytları verir. Komut ML kütüphaneleri, DB ve ağ katmanı yüklemez.

| Çıkış | Anlamı |
|---|---|
| 0 | Grafik yazıldı ve rapordaki kovalarla doğrulandı. |
| 1 | Dosya var, uzantı `.svg` değil, rapor klasörüne yazma, eksik/değişmiş/desteklenmeyen rapor veya tutarsız kova. |
| 2 | Argüman hatası. |
| 130 | Kullanıcı durdurdu; yazılmış ama doğrulanmamış grafik silinir. |

[İlk grafikler ve görsel kabul](arsiv/teknik_2026-11-23.md#güvenilirlik-grafiği-python--m-appml-reliability-chart)


### Tahmin gösterim onayı (`python -m app.ml shadow-display`)

Gösterim varsayılan kapalıdır. Açılış yalnız 5 Ocak 2027 veya sonrasında,
İstanbul tarihi tam 5 Ocak olan kesin görüntünün raporuyla yapılır:

```powershell
.venv\Scripts\python.exe -m app.ml shadow-display --evaluation <KESIN_RAPOR_KLASORU>
```

Açma komutu değerlendirme dosyalarını, satır özetlerini ve kapıyı
doğrular. Asıl grubun puanları kayıtlı olasılıklardan yeniden hesaplanır.
Model kanıt zinciri ve R0 JSON üzerinden denetlenir. Raporun model
kimliği, `met` sonucu ve kaynak görüntünün SHA-256'sı/zamanı eşleşmelidir.
Görüntü, kayıt kökündeki `goruntuler/*/snapshot.json` dosyaları içinde
bulunmalıdır.

Onay atomik olarak `records_dir/gosterim_onayi.json` dosyasına yazılır.
Dosya model ve kesin rapor manifest SHA-256 değerlerini, rapor yolunu,
model adını, eğitim ailelerini ve UTC onay/güncelleme anlarını taşır. Aynı onay yinelenebilir. Farklı model veya
rapor, mevcut onay kapatılmış olsa da başka onaya dönüştürülemez.
Parmak izi yerel bütünlüğü doğrular.

```powershell
.venv\Scripts\python.exe -m app.ml shadow-display --disable
```

Kapatma bağları koruyarak `enabled=false` yazar. Zaten kapalıysa
başarıyla döner. İki eylemden biri seçilir. İkisi de isteğe bağlı
`--config <AYAR_DOSYASI>` alır. `gosterim_onayi.lock` elle verilen
onay eylemlerini sıraya koyar.

| Çıkış | Anlamı |
|---|---|
| 0 | Gösterim açıldı/kapatıldı veya aynı durumda kaldı |
| 1 | Tarih, rapor, model, kaynak veya dosya doğrulanamadı; onay değiştirilmedi |
| 2 | Eksik/çelişkili komut parametresi |
| 3 | Gösterim onayı kilidi meşgul |
| 130 | Kullanıcı durdurdu |

API açık gösterimde model bağını ve onaylı rapor parmak izlerini her
okumada kontrol eder. Model veya kayıt ayarı değiştiğinde eski onay
geçersizdir. Bozuk rapor güvenli 503 döndürür. Geliştirme testleri
yapay rapor ve klasör kullanır.

#### Gösterimi işletme sırası

1. Yerel [API'yi](teknik.md#salt-okunur-fastapi) ve [ekranı](teknik.md#başlatma-ve-test-önizlemesi)
   aç. Tahmin ucu eklenmeden önce başlamış süreçleri yeniden başlat.
   Onay olmadan kartta “Tahmin gösterimi kapalı” beklenir. Gerçek gösterim
   için doğrulanmış kesin rapor kullan.
2. Günlük `shadow-daily` ve [6.5 izlemesini](../proje_plani.md#65-kontrol-planı)
   sürdür. Kayıtları, kaynak görüntüleri, model kanıtını ve raporu bir
   arada koru. API onaylı raporu kayıtlı yolundan açar.
3. **5 Ocak 2027'de** günlük gölge görevinin bittiğini kontrol et. Aynı
   İstanbul tarihli görüntüyle [kesin raporu](#gölge-değerlendirmesi-python--m-appml-shadow-evaluate)
   yeni klasöre yaz.
4. Yalnız rapor sonucu `met` ise rapor klasörünü `shadow-display --evaluation`
   komutuna ver ve çıkış 0'ı kontrol et. Diğer iki sonuçta gösterim kapalı
   kalır. Onayı doğrulayıcı komut yazar. Model ve eşik değişikliği ayrı karar
   ve değerlendirme planı ister.
5. Gösterim açılınca Elle Yenile'ye bas veya bir sonraki başarılı otomatik
   okumayı bekle. `available` için İstanbul takvimindeki dünün yeterli
   kaydı gerekir. Gece yarısında eski oran kaldırılır. Yeni günlük tahmin
   yazılana kadar `unavailable` beklenebilir.
6. Sorunda `shadow-display --disable` çalıştırıp ekranı yenile.
   `closed` ve `forecast=null` beklenir. Tahmin kartının 503'ü fiyat
   ekranını durdurmaz. Dosya ve parmak izlerine müdahale etmeden kaynak
   uyuşmazlığını incele. Aynı doğrulanmış raporla yeniden açılabilir.

Açık API'de yalnız tahmin durumunu okumak için şu komutu kullan.

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/products/apple_iphone_15_128gb/prediction' -MaximumRedirection 0 -TimeoutSec 10 | Select-Object state, reasons, forecast
```

Kapalı gösterimde `state=closed` ve boş `forecast` beklenir.
Diğer durumlar [API sözleşmesindedir](teknik.md#salt-okunur-fastapi).

#### Otomatik doğrulamanın kapsamı

`tests/test_api_ui_integration.py`, `_test` DB ve yapay tahmin/onayla
gerçek kayıt okuyucu, FastAPI, yerel istemci ve Streamlit AppTest'i
süreç içinde sınar. Gün değişimi, ürün ve aralık seçimi, yeni/eksik
tahmin, yetersizlik, bozuk kayıt veya kaynak, düzelme ve CLI kapatma
kontrol edilir. İstek sırasında model eğitimi, tahmin veya pickle
yüklemesi testi düşürür. `tests/test_prediction.py` kütüphane/ağ
sınırını, `tests/test_ml_shadow_display.py` kesin rapor ve onay
bağlarını denetler. Canlı ve görsel kabul ayrı kanıtlarla değerlendirilir.


### Gölge işletiminde kontrol komutları

Kontrol takvimi ve kabul ölçütleri [6.5 planındadır](../proje_plani.md#65-kontrol-planı).
Aşağıdaki komutlar proje kökünde görevi ve yerel dosyaları yalnız okur;
görevi başlatmaz veya yeniden kurmaz:

```powershell
$shadowTask = Get-ScheduledTask -TaskPath '\FiyatTakip\' -TaskName 'GolgeTahmin'
$shadowTaskInfo = Get-ScheduledTaskInfo -TaskPath '\FiyatTakip\' -TaskName 'GolgeTahmin'
$shadowTask | Select-Object TaskName, State
$shadowTaskInfo | Select-Object LastRunTime, LastTaskResult, NextRunTime
$shadowLog = Get-ChildItem -LiteralPath 'data\logs' -Filter 'golge_*.log' |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($shadowLog) {
    $shadowLog.FullName
    Get-Content -LiteralPath $shadowLog.FullName -Encoding UTF8 -Tail 30
}
```

En yeni log elle çalışmaya da ait olabilir. Dosyanın başlığındaki tarih ve
`(zamanlanmış)` ifadesi, görev zamanı ve sondaki `Çıkış kodu: 0` birlikte
okunur. Kısa görünüm başlığı içermiyorsa tam log okunur:

```powershell
if ($shadowLog) {
    Get-Content -LiteralPath $shadowLog.FullName -Encoding UTF8
}
```

Haftanın logları için `Select-Object -First 1` sınırını kaldır ve
tarihleri seç. `Running` durumunda son çıkış henüz yazılmamış olabilir.
Kontrol sırasında görevin kendi süresinde bitmesini bekle.
[Günlük bekleme ve kilit kuralları](#günlük-gölge-çalışması-python--m-appml-shadow-daily)

[Değerlendirme komutlarını](#gölge-değerlendirmesi-python--m-appml-shadow-evaluate)
toplama ve keşif tamamlandıktan sonra kullanıcı çalıştırır. `snapshot`
çıkış 3 verirse diğer iş bitince yeni klasörle tekrar dene. Yakın tarihli
görevin doğrulanmış görüntüsünü de kullanabilirsin. Kapsamı görüntünün
okuma anı belirler. Her rapor için yeni bir çıktı klasörü seç.

Başarılı değerlendirmeden sonra aynı komut bloğunun `$shadowReport`
değişkeniyle özet alanları okunabilir. Bu okuma, raporu yeniden üretmez:

```powershell
$shadowReview = Get-Content -LiteralPath (Join-Path $shadowReport 'report.json') -Raw -Encoding UTF8 |
    ConvertFrom-Json
$shadowReview.summary
$shadowReview.health.timing
$shadowReview.health.missing_records.Count
$shadowReview.health.incomplete_folders
$shadowReview.gate
```

Günlük ayrıntı `health.per_day`, kaynak manifestleri `input.records`
alanındadır; okunabilir tablolar `report.md` içindedir. Çıkış kodlarının
anlamı ilgili komut bölümündedir. Geçerli bir raporun kapısı
`not_evaluable` veya `not_met` olabilir; bu sonuçlar komut hatası değildir.

### Gölge kayıtlarının kontrol sırası

Takvim ve kapanış koşulları [6.5 planındadır](../proje_plani.md#65-kontrol-planı).

**İlk otomatik çalışma.** Görev zamanı, log tarihi, `(zamanlanmış)`
başlığı ve çıkış 0 aynı çalışmaya ait olmalıdır. Görev sürüyorsa bekleme
satırlarını incele. Yeni tahmin yoksa uygun başlangıçların zaten
kayıtlı olduğunu kontrol et. Elle denemeden önce görev/log kanıtını
koru. 10:00 ve 22:00 fiyat turları için bilgisayar açık, uyanık ve
oturum açık olmalıdır. Kilit ekranı uygundur. Kaçan fiyat turunun geçmiş
gözlemlerini gölge görevi geri getiremez.

**Haftalık raporda bakılacaklar:**

- Her günün zamanlanmış logunu ve son çıkışını kontrol et. Eksik,
  kapanmamış veya hatalı logu araştır. Keşif bitişini log/görevle doğrula.
  Yeterli kimlik kanıtıyla kabul edilen sayfalar otomatik eklenir.
- `health.missing_records` boş olmalı. `no_start_price`,
  `not_yet_observed` ve NULL etiket ayrı okunur. Beklenen kayıt sayısı
  geçerli başlangıçlara bağlıdır.
- Yarım klasörleri, ertesi gün kayıtlarını, ilk toplu doldurmayı ve geç
  kayıtları incele. Önceki kayıt manifestleri `input.records` içindeki
  karşılıklarıyla eşleşmelidir.
- Asıl topluluğun veri desteğini ve kapı sonucunu oku. Kısa dönemde
  NULL aralık veya “Değerlendirilemedi” geçerli sonuçtur. Ara rapor
  model, eşik ve kesin tarih için karar oluşturmaz.
- [Haftalık yedeği](teknik.md#haftalık-yedek) al ve iki `verify` çıktısında
  paket SHA-256 değerini karşılaştır.

**Sorun çıkarsa izlenecek sıra:**

| Belirti | Yapılacak kontrol / sonraki adım |
|---|---|
| Log yok veya son çıkış satırı yok | Önce görev zamanı, durumu, sonucu ve varsa log korunur; çalışan iş ile hiç başlayamayan/kesilen iş ayrılır. Eylem, çalışma klasörü ve ortam değişkeninin varlığı incelenir; parola yazdırılmaz. |
| Çıkış 1 | Logdaki somut girdi, izin, bağlantı, sürüm veya SHA hatası incelenir. Eski tahmin/kanıt dosyaları değiştirilmez; yeniden dondurma veya kalibrasyon çözüm sayılmaz. |
| Çıkış 2 | Komut argümanları ve görev eylemi belgelenen komutla karşılaştırılır. |
| Çıkış 3 | Günlük komutta 90 dakikalık tur/DB beklemesi ile kayıt kilidi ayrılır; değerlendirmede kayıt kilidi beklenmeden hata verir. Diğer iş bittikten sonra kullanıcı kontrollü yeniden dener. Kilit dosyasının varlığı tek başına etkin kilit değildir; dosya silinmez. |
| Çıkış 130 veya yarım klasör | Kesinti kanıtı korunur; manifesti olmayan çıktı tamamlanmış sayılmaz. Gerekirse yeni çıktı klasörüyle yeniden denenir; resmi kayıtların üzerine yazılmaz. |
| Eksik tahmin, değişmiş manifest veya girdi uyuşmazlığı | Kaynak görüntü ve loglarla neden araştırılır; hatalı/eksik çıktıyla kapı kararı verilmez. Veri uydurulmaz, eski kayıt değiştirilmez. |

Bu çıkışlar uygulamanındır; Windows görev sonucu ayrıca yorumlanır. Sorun
nedeni bulunmadan tekrar tekrar çalıştırmak kontrolün yerine geçmez.

### Tatil dönemi tur kontrolü

5 Ocak kesin değerlendirmesinde süre koşulu (en az 60 takvim günü) ilk
etiketli başlangıç olan 27 Ekim'den sayılır. Bu yüzden **25–28 Aralık
arasında en az bir etiketli başlangıç** gerekir. Bunun için o akşamın 22:00
turunda ürünün bütün planlanan sayfaları cevap vermeli ve sonraki 7 günün
en az 6'sında fiyat gözlenmelidir (günün bir tam turu yeterlidir). 5 Ocak
görüntüsünde en geç 28 Aralık başlangıcı etiketlenebilir. Bu koşul
sağlanmazsa model sonucu ne olursa olsun kapı “değerlendirilemedi” olur.

24 Aralık–4 Ocak arasında bilgisayar evde, prizde ve oturumu açık kalır;
kapak kapatılabilir ([20 Kasım kararı](../proje_plani.md#5-kararlar)).
Windows ayarı ve görev değiştirilmez. Her sabah 11:00 gölge görevinden sonra
proje kökünde aşağıdaki salt okunur komut çalıştırılır. Son iki fiyat turunu
ve son gölge kaydını gösterir:

```powershell
& {
    [Console]::OutputEncoding = [Text.Encoding]::UTF8
    $son = @(Get-ChildItem data\logs -Filter 'tur_*.log' | Sort-Object Name -Descending | Select-Object -First 2) +
        @(Get-ChildItem data\logs -Filter 'golge_*.log' | Sort-Object Name -Descending | Select-Object -First 1)
    foreach ($log in $son) {
        $ozet = Get-Content -LiteralPath $log.FullName -Encoding UTF8 |
            Select-String -Pattern 'tamamlandı:|Yeni kayıt:|başarısız|başlatılmadı|tamamlanamadı|Çıkış kodu'
        "$($log.Name): $(($ozet | ForEach-Object { $_.Line.Trim() }) -join ' | ')"
    }
}
```

Beklenen: dünün `22-00` ve bugünün `10-00` tarihli tur logları, ikisinde de
`tamamlandı` ve `Çıkış kodu: 0` ya da `2` (tur tamamlandı, bazı sayfalarda
hata), ayrıca bugünün `golge_` logunda `Çıkış kodu: 0`. Eksik tarih, çıkış
1 veya 3 ya da sonu olmayan log aksama demektir: önce bilgisayarın açık,
prizde ve oturumunun açık olduğu sağlanır, sonra neden yukarıdaki sıra ve
[bilinen sınırlarla](teknik.md#bilinen-sınırlar) araştırılır. Kaçan tur geriye dönük
toplanamaz. Tur, başlangıç saatine göre dilime yazılır: gece yarısından
sonra biten akşam turu o günün başlangıcını vermez; ertesi sabah 10:00'dan
önce başlayan telafi turu önceki akşamın dilimine yazılır ve gün aşımı
nedeniyle kullanılmaz; 10:00'dan sonra başlayan telafi turu o günün sabah
dilimi sayılır.
