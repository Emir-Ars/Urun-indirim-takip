# 📱 Akıllı Telefon İndirim Takip Sistemi

[![CI](https://github.com/Emir-Ars/Urun-indirim-takip/actions/workflows/ci.yml/badge.svg)](https://github.com/Emir-Ars/Urun-indirim-takip/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)

Trendyol ve Hepsiburada’daki akıllı telefonları keşfeder, fiyat ve stok
sonuçlarını PostgreSQL’de saklar ve yerel ekranda karşılaştırır. Canlı
Windows sistemi toplama ve gölge tahmini sürdürür. Docker kopyası
hazırlanmış veriyi tarayıcıdan sunar.

Resmî indirim olasılığı gösterimi kapalıdır; web ekranı kayıtlı son gölge
tahminini **Gölge Mod · Ön İzleme** etiketiyle gösterebilir. Resmî gösterim
kararı [5 Ocak 2027 kesin değerlendirmesine](proje_plani.md#65-kontrol-planı)
bağlıdır.

## ✨ Özellikler

- **Keşif ve katalog.** Telefonlar marka, model ve kapasite düzeyinde
  izlenir. Haftalık keşif, yeterli kimlik kanıtı olan sayfaları
  kataloğa ekler. Eksik veya çelişkili adaylar gerekçeleriyle raporlanır.
- **Fiyat ve stok.** Uygun satıcı teklifleri arasından seçilen fiyat,
  satıcı ve stok durumu tur ve sayfa bazında kaydedilir. Fiyat düşüşü
  yalnız cevap veren sayfa kümeleri eşleştiğinde karşılaştırılır.
- **Yerel API ve ekran.** Salt okunur API güncel teklifleri,
  istatistikleri ve iki ayrı geçmişi sunar. React web ekranı katalog,
  telefon detayı, grafikler, tahmin kartı ve karşılaştırma gösterir;
  tarayıcı yalnız yerel ağ geçidiyle konuşur. Streamlit yedek ekrandır.
  Bir defalık Cimri geçmişi projenin kendi ölçümlerinden ayrı tutulur.
- **Gölge tahmin.** Dondurulan R2 + Platt modeli, her uygun başlangıç
  için sonraki 7 günde en az %5 fiyat düşüşü olasılığını bir kez kaydeder.
  Sonraki görüntüyle gerçekleşen fiyatlar ve gösterim koşulları ölçülür.
  [Güvenilirlik grafiği](docs/ml_teknik.md#güvenilirlik-grafiği-python--m-appml-reliability-chart)
  rapor kovalarını SVG'ye çevirir (`python -m app.ml reliability-chart`).
- **Docker teslimi.** Ayrı PostgreSQL, FastAPI ve web ekranı kopyası
  hazırlanmış paketle açılır. Yeni paket yüklenebilir ve önceki
  pakete dönülebilir.

## 🔄 Çalışma akışı

```mermaid
flowchart LR
    A["Telefon hedefleri"] --> B["Keşif ve kimlik doğrulama"]
    B --> C["Doğrulanmış katalog"]
    C --> D["Fiyat ve stok toplama"]
    D --> E[("PostgreSQL fiyat geçmişi")]
    E --> F["Yerel salt okunur API"]
    F --> G["Yerel web ağ geçidi"]
    G --> H["Web telefon ekranı"]
    E --> I["Salt okunur veri görüntüsü"]
    I --> J["Dondurulan modelle gölge tahmin"]
    J --> K["Değişmez tahmin kayıtları"]
    I --> L["Kayıtlı tahminleri değerlendirme"]
    K --> L
    K -->|Onaylı güncel kayıt| F
    L --> M["Kapı ve sağlık raporu"]
    E --> N["Export: veri, model ve kayıt paketi"]
    K --> N
    N --> O["Prepare: Docker DB, API ve web ekranı"]
    classDef targets fill:#fff3bf,stroke:#b08900,color:#1b4332
    classDef processing fill:#d8f3dc,stroke:#2d6a4f,color:#1b4332
    classDef records fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef preview fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class A targets
    class B,D,F,G,J,L processing
    class C,E,I,K records
    class H,M,O preview
    class N records
```

Katalog hangi sayfaların izleneceğini belirler. Kapanmış sonuçlar ve
kayıtlı tahminler korunur. Tahmin kartı ayrı API ucundan okur ve tahmin
hatası fiyat ekranını durdurmaz.
[Kurallar ve hata kodları](docs/teknik.md)

## 🛠️ Teknolojiler

| Alan | Araçlar |
|---|---|
| Keşif ve fiyat okuma | Python 3.13, curl_cffi, BeautifulSoup4, Pydantic |
| Veritabanı ve API | PostgreSQL 17, Psycopg 3, FastAPI, Uvicorn |
| Yerel ekran | React, TypeScript, Vite, Tailwind CSS, ECharts; HTTPX ağ geçidi; yedek Streamlit, Altair |
| Model ve ölçüm | NumPy, scikit-learn, LightGBM |
| İşletim ve teslim | Windows Görev Zamanlayıcı, Docker Desktop, Compose |
| Doğrulama | pytest, Black, Flake8, GitHub Actions |

## 🚀 Hızlı başlangıç

### Teslim kopyasını kullanma

Windows 11 x64, Docker Desktop/WSL2, uygun proje sürümü ve ayrı veri
paketi gerekir. [Teslim rehberindeki](docs/teslim.md) Prepare işlemi
bittikten sonra proje klasöründe çalıştır.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\teslim.ps1 -Action Start
```

Hazır mesajından sonra ekran **http://127.0.0.1:8503** adresindedir.
Teslim kopyasına yeni veri, kaynak bilgisayardan alınan paketle aktarılır.

### Kaynak sistemi geliştirme ve veri toplama

Canlı Windows sistemi için proje klasöründe geliştirici ortamını kur.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev,web,ml]"
.venv\Scripts\python.exe -m pytest -q
```

Canlı veritabanıyla yerel web arayüzünü (**http://127.0.0.1:8504**) tek komutla açmak için (masaüstü kısayolu için `-KisayolOlustur`):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\yerel_web.ps1
```

[Kurulum ve çalıştırma komutları](docs/teknik.md#komutlar), veritabanı,
zamanlanmış görev, API ve ekran adımlarını içerir. İki test bağlantısı
aynı `_test` veritabanını kullanır. Ayar eksikse ilgili yerel testler
atlanır. [Test ortamı](docs/teknik.md#test-ortamı-ve-sınırı)

Model ve kanıt dosyaları Git dışındadır. Gerekli yollar
[gölge tahmin rehberindedir](docs/ml_teknik.md#gölge-mod-tahmin-kaydı-python--m-appml-shadow-predict).

## 📊 Güncel kapsam

Katalog 18 Aralık 2026'da doğrulandı. Ölçüm tarihleri ilgili satırlardadır.

| Alan | Durum |
|---|---|
| Kaynaklar ve keşif hedefleri | Trendyol ve Hepsiburada. 25 hedefin 24'ü etkin. Apple 9, Samsung 8, Xiaomi 6, POCO 2. |
| Katalog | 61 ürünün 59'u ve 408 bağlantının 346'sı etkin (Hepsiburada 249/191, Trendyol 159/155). Sayfası olmayan Galaxy S25 512 GB 20 Kasım'da ve Xiaomi 14T Pro 1 TB 14 Aralık'ta; sürekli HTTP 404 döndüren `trendyol_1208111572` 29 Kasım'da, 38 Hepsiburada sayfası 6 Aralık'ta, 3 Hepsiburada sayfası 9 Aralık'ta, 5 Hepsiburada sayfası 14 Aralık'ta, `hepsiburada_hbcv00007mieml` 15 Aralık'ta, `hepsiburada_hbcv00007vxfp0` 16 Aralık'ta, 6 Hepsiburada sayfası 17 Aralık'ta ve 2 Hepsiburada sayfası 18 Aralık'ta pasife alındı. |
| Bağlantıların markalara dağılımı | Apple 189, Samsung 133, Xiaomi 81, POCO 5. Pasif bağlantılar dahil. |
| Görev saatleri (İstanbul) | Fiyat turu her gün 10:00 ve 22:00. Gölge tahmin 11:00. Otomatik kabul yapan haftalık keşif Pazar 14:00. |
| Cimri geçmişi | 4 Kasım denetimi. 58 ürün, 22.595 kayıt, 14 üründe 699 eksik fiyat. 9 Ekim 2025–2 Kasım 2026. S24 FE 128 GB 3 Kasım 2025'te, diğer 57 ürün 9 Ekim'de başlar. Ürünlerin kendi ilk ve son kayıtları arasında kayıtsız gün yok. Galaxy S25 512 GB ile Redmi Note 14 Pro 5G 256 GB eşleştirmesi bulunamadı. Son alım 2 Kasım. |
| Kendi toplama geçmişi | 18 Aralık 11:00 görüntüsü, 28 Eylül 15:39–18 Aralık 10:30. 161 turun 160'ı tamamlandı, biri yarıda kaldı; 58.169 sayfa sonucu var (Tur 160'ta 348 etkin sayfa eşitlendi; 18 Aralık bakımındaki 346 etkin sayfa 22:00 Tur 162'de eşitlenecek). |
| Fiyat boşlukları | 4 Kasım denetiminde, 3 Kasım'a kadar kapanmış 2.199 ürün-günün 1.796'sında fiyat, 310'unda yalnız stoksuz sonuç, 16'sında fiyat yerine hata, 77'sinde kontrol yok. ML için 22:00 başlangıç fiyatı 776, günlük minimum 463 ürün-günde bulunamadı. Son iki sayı farklı ölçümlerdir. |
| Haftalık işletim ve yedek | 7–13 Aralık'ta 14/14 ve son 14 günde 28/28 zaman dilimi tamamlandı; 13 Aralık keşfi 6 yeni sayfa ekledi. 14–17 Aralık'ta 13 sayfa + Xiaomi 14T Pro 1 TB pasife alındı; haftalık yedek (`yedek_20261214_104255`, E: + OneDrive, `210` dosya `verify`) tamamlandı. 18 Aralık'ta Tur 160 (`348` sayfa eşitlendi) ve Tur 161 (`2` HTTP 404), 11:00 gölge görevi (`46` yeni kayıt → `2.274` toplam, `43` gösterilebilir; 16 Aralık günü Tur 158 gün aşımı nedeniyle kural gereği kayıtsız) tamamlandı ve tarayıcıda 404 doğrulanan 2 Hepsiburada sayfası pasife alındı. |
| Otomatik testler | 18 Aralık'ta yerelde iki test rolüyle `_test` DB dahil `3.048` Python testi geçti, `1` test atlandı (Windows sembolik bağ kısıtı); Black, Flake8 ve belge denetimi temiz. Son CI (17 Aralık, `18684f8`) dört işte (88 Vitest testi, Python testleri, biçim/sözleşme ve yapay Docker kabulü) geçti. |
| Docker gerçek paket kabulü | 18 Aralık 09:38 paketi (`paket_20261218_093443`, 222 dosya, 61 ürün, 160 tur, 57.821 sayfa sonucu, 22.595 Cimri satırı; ilk kabul 10 Kasım 11:14). Veri, şema ve dosya parmak izleri eşleşti; salt okunur API rolü, Teslim rozeti, `showable: true` / `showable: false` ürünlerde Gölge Mod · Ön İzleme kartı ve kapalı resmî tahmin doğrulandı. |

Hepsiburada araması kısmi kalabilir. Katalog takip için doğrulanmış
sayfaları içerir. Otomatik testler, test verisi ve kontrollü yanıtlarla
çalışır. [Kaynak ve işletim sınırları](docs/teknik.md#bilinen-sınırlar)

### Model ölçümleri

| Ölçüm | Sonuç |
|---|---|
| Cimri doğrulaması | 3 Kasım deneyinde 5.267 satır, 524 olumlu. AP farkı güven aralığının alt sınırı pozitif çıkmayınca LightGBM seçim koşulu karşılanmadı. [Dondurma ön kaydı](docs/ml_teknik.md#4-kasım-2026-dondurma-ön-kaydı) |
| Cimri saklı testi | 4 Kasım'da R2 + Platt ile tek açılış. 3 Eylül–25 Ekim başlangıçlarından 2.632 satır (56 ürün, 349 olumlu). R0 AP 0,1326 ve Brier 0,1160. R2 + Platt AP 0,3931, Brier 0,1046, log loss 0,3560 ve Brier skill 0,0977. AP farkı +0,2605 ve %95 aralık +0,2377…+0,3093. Okuma koşulu `met`. Ürün bazında destek yetersizdi. [Saklı testin kapsamı ve sınırları](docs/ml_teknik.md#4-kasım-2026-saklı-test-sonucu) |
| Gölge kayıtları | 13 Aralık'ta 37 klasörde 2.094 tekil kayıt ve 2.056 olasılık. Beklenen kayıtlar tam, yarım klasör yok. Asıl sonuca 1.507 kayıt girdi, 187'si olumlu. 552 `y_sabit` etiketi belirsiz; son 14 gündeki fiyat boşlukları nedeniyle 35 etiketli kayıt asıl sonucun dışında kaldı. |
| Gölge ara raporu | 13 Aralık asıl sonucu. R0 AP 0,1241 ve Brier 0,1092. R2 + Platt AP 0,2706, Brier 0,1034, log loss 0,3549 ve Brier skill 0,0534 (ortalama fark 0,0210, kova farkı 0,0441). Üç performans koşulu, Kasım'ın tamamı ve 38 olumlu pencere kümesi sağlandı. Veri desteği 40 takvim günü ve Kasım dışında 10 etiketli günle henüz yetersiz. Kapı **Değerlendirilemedi**. [Gölge değerlendirme kuralları](docs/ml_teknik.md#gölge-değerlendirmesi-python--m-appml-shadow-evaluate) |

AP, modelin olumlu örnekleri sıralamasını ölçer. Cimri saklı testi ve
kendi verimizdeki gölge değerlendirme farklı dönem ve kaynaklara aittir.
[Sadeleştirme öncesi ayrıntılı tablo](docs/arsiv/README_2026-11-23.md#-güncel-kapsam)
· [Geliştirme ve doğrulama geçmişi](docs/gecmis.md)

## 🗺️ Yol haritası

Keşif, fiyat toplama, PostgreSQL kayıtları, API/ekran, gölge kayıt ve
Docker teslim yazılımı yerel kabul ve CI'dan geçti. İkinci fiziksel
bilgisayarda kurulum ve ağsız kullanım teslim sınırıdır.
[Teslim kabulünün kapsamı](docs/teslim.md#kabulün-kapsamı)

### Düzenli takip ve bekleyen işler

Haftalık sistem/model kontrolü ve yedek sürer. Sunum, final teslim ve
5 Ocak kesin değerlendirmesi [güncel takip tablosundadır](proje_plani.md#güncel-takip-tablosu).
Güvenilirlik grafiği teslim kapsamındadır. Ablasyon ve TL kaybı raporu
için kapsam kararı [plandadır](proje_plani.md#ml-ikincil-hedeflerinin-kapsamı).

## 📚 Belgeler

| Belge | İçerik |
|---|---|
| [Proje planı](proje_plani.md) | Kararlar, ilerleme ve sıradaki iş |
| [Mimari özet](docs/mimari.md) ve [mimari karar kayıtları](docs/adr/) | Veri akışı, kaynak ve teslim kopyası, yedi temel kararın gerekçesi |
| [Teknik ekip için sunum ve demo rehberi](docs/sunum_demo_rehberi.md) | Beş dakikalık hazırlık, 15 dakikalık Docker demosu ve jüri soruları |
| [Teslim rehberi](docs/teslim.md) | İlk hazırlık, açılış, veri yenileme ve geri dönüş |
| [Teknik rehber](docs/teknik.md) | Kurulum, komutlar, kurallar ve sınırlar |
| [ML teknik rehberi](docs/ml_teknik.md) | ML hazırlığı, dondurma, gölge tahmin ve gösterim onayı |
| [Docker teknik rehberi](docs/docker_teknik.md) | Docker imaj, paket aktarımı, kabul ve gösterim bakımı |
| [Geliştirme geçmişi](docs/gecmis.md) | Adımlar, commit ve CI sonuçları |
| [Çalışma kuralları](AGENTS.md) | Projede uygulanan ortak kurallar |
| [Arşiv](docs/arsiv/) | Önceki belge sürümleri ve tarihli incelemeler |

### Sunumdan iki örnek

**Tahmin kartı.** Test ekranından alınan bu görüntü, gösterim kapalıyken kullanıcının hangi açıklamayı gördüğünü gösterir.

![Test ekranında indirim olasılığı kartı ve 5 Ocak değerlendirmesini bekleme gerekçesi](docs/gorseller/tahmin-karti-kapali.png)

**Güvenilirlik grafiği.** Bu örnekteki noktalar yapay test verisidir. Her nokta, benzer olasılık verilen bir grupta ortalama tahmini gerçekleşen düşüş oranıyla karşılaştırır.

![Yapay örnekte tahmin ve gerçekleşen oranlar, düşük destekli gruplar ve her grubun örnek sayısı](docs/gorseller/guvenilirlik-yapay.svg)
