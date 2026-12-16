# Proje çalışma talimatları (Claude Code ve Codex için ortak)

Bu dosya projede çalışan her yapay zekâ aracının ortak talimatıdır. Codex bu
dosyayı doğrudan okur; Claude Code yerel `CLAUDE.md` üzerinden içe aktarır.
Çalışma kuralları yalnız burada değiştirilir. Araçların kendi hafızasına
güvenilmez; diğer araç onu göremez. Kalıcı kararlar ve kurallar Git'teki
proje belgelerinde, geçici oturum devri yerel `DEVAM.md` dosyasında durur.

## Oturum başında

1. `proje_plani.md`: kararlar, aşama durumu, açık kararlar ve sıradaki iş.
2. `DEVAM.md` (varsa): yerel devir notu, Git dışında. Son oturumdan kalan yarım
   işi, bekleyen kararları ve sıradaki adımı içerir.
3. `git status` ve `git log --oneline -5`: commit edilmemiş değişiklikler.
4. Gerekirse `docs/teknik.md` (çalıştırma, işleyiş, kurallar, hata kodları) ve
   `README.md` (tanıtım, güncel kapsam).

## Oturum sonunda ve araç değiştirmeden önce

`DEVAM.md` yeniden yazılır. Kullanıcı "devir notunu güncelle" dediğinde ya da
oturum biterken bunu yap. İki araç aynı anda çalıştırılmaz. Kullanıcının geçiş
adımları ve kopyala-yapıştır mesajları yerel `ARAC_GECISI.md` dosyasındadır
(Git dışında).

`DEVAM.md` başlıkları:

- Tarih, saat ve notu yazan araç
- Aşama ve adım (`proje_plani.md`)
- Yapıldı, commit edilmedi: dosyalar ve ne değiştiği
- Bekleyen kararlar: kullanıcıya sorulacaklar ve verilmiş cevaplar
- Sıradaki iş
- Kullanıcının çalıştırması gereken komutlar ve çıktıda neye bakılacağı
- Riskler ve açık sorular

## Belgeler: hangi bilgi nereye yazılır

Belgeleri bu araçlar okur ve günceller; kullanıcının ayrıca hatırlatması
beklenmez. Güncellenen belgeyi mesajda bir cümleyle söyle.

| Ne olduğunda | Hangi belge |
|---|---|
| Kullanıcı bir karar verdi; plan veya sıra değişti | `proje_plani.md`: kararlar tablosuna tarih + tek satır gerekçe, ya da açık kararlar / sıradaki işler |
| Kodun davranışı, komutu, çıkış kodu veya kuralı değişti | `docs/teknik.md` ilgili bölüm; teslim kullanıcısının adımları değiştiyse `docs/teslim.md` |
| Canlıda yeni bir sınır veya hata görüldü | `docs/teknik.md` "Bilinen sınırlar"; karar gerekiyorsa plandaki açık kararlar |
| Bir plan adımı bitti, commit/push yapıldı ve CI sonucu görüldü | `docs/gecmis.md`'ye tek satır; plandaki durum satırı |
| Kapsam sayıları değişti (katalog, test, Cimri) | `README.md` "Güncel kapsam" tablosu (tarihli) |
| Kullanıcı kalıcı bir çalışma kuralı söyledi ("bundan sonra hep…") | Bu dosya (`AGENTS.md`) |
| Oturum bitiyor veya araç değişecek | `DEVAM.md` |

Belge kuralları (20 Ekim kullanıcı kararı):

- Oturum günlüğü yazılmaz. Süren işin ayrıntısı yalnız `DEVAM.md`'de, biten
  adım `docs/gecmis.md`'de tek satırda, kalıcı karar planda tek satır
  gerekçeyle durur.
- `docs/arastirma/` içindeki raporlar karar öncesi kaynaklardır; önerileri
  uygulanmış özellik veya onaylı iş sayılmaz. Güncel karar için plan,
  bugünkü davranış için teknik/teslim rehberi kullanılır.
- Aynı bilgi birden fazla belgeye kopyalanmaz; diğer belge bağlantı verir.
  Commit SHA'sı ve CI kimliği `docs/gecmis.md`'ye yazılır (planın aşama
  tablosu yalnız aşamayı kapatan commit'i anar). Güncel kapsam sayıları
  (katalog, test, Cimri) yalnız README "Güncel kapsam" tablosunda tarihle durur.
- Belgeler gerektiğinde yeniden düzenlenebilir. Eski ve yeni bilgi çelişirse
  eskisi düzeltilir veya kaldırılır; eski hâli Git geçmişinde kalır.
- `docs/arsiv/` dondurulmuştur; içindeki dosyalar değiştirilmez.
- Kanıt dosyaları (`data/`, `artifacts/`) Git dışındadır; belgede yalnız
  gerektiğinde yol olarak anılır.

## Kullanıcıyla çalışma

- Kullanıcı projeyi öğrenerek geliştiren bir stajyer. Bütün mesajlar Türkçe
  yazılır, kısa durum satırları dahil.
- Çalışma ve durum mesajlarında hangi ana adım ve alt adımda olunduğunu
  açıkça belirt (ör. “Adım 3.2 — Erişim ve ağ kontrolü”). Tamamlanan,
  sürdürülen ve bekleyen işleri ayır.
- Her adıma başlamadan önce sorunu, çözüm yaklaşımını, ilgili dosyaları ve
  nasıl doğrulanacağını basit Türkçeyle açıkla; kullanıcı mühendislik
  kararının nedenini uygulamadan önce görebilsin.
- Adım adım ilerle ve her adımdan sonra dur. Her değişiklikte amacı, akışa
  bağlantısını, doğrulamayı ve açık sınırları anlat; terimleri açıkla. Hızlı ve
  toplu değişiklik kullanıcıyı kaybettirir.
- Kararlar netleşmeden kod yazma: önce plan, sonra kullanıcının onayı. Plan veya
  açıklama istendiğinde kod üretme.
- Önerilerini her zaman açıkça söyle. Adım sırasında bulunan eksik, tutarsızlık
  veya eskimiş belge sonraki bir adıma sessizce bırakılmaz: kullanıcıya bildirilir
  ve adımla ilgiliyse aynı adımda tamamlanması önerilir (4 Aralık kullanıcı
  kuralı). Kapsamı büyüten iş yine kullanıcının onayıyla yapılır.
- Yeni mimari seçimleri kullanıcıyla netleştir. Kullanıcının güncel kararı eski
  bir belgeyle çelişirse çelişkiyi söyle ve belgeyi karara uydur.
- Planlanan, uygulanmış ve karar bekleyen işleri birbirine karıştırma.
- Numaralı işlerin anlamı ve açık işler için plandaki
  [Güncel takip tablosunu](proje_plani.md#güncel-takip-tablosu) kullan.
  Bir adımın kodu/yerel testi/CI'ı ile fiziksel kabulünü
  ayrı izle; bekleyen koşulu erişim olmadığı için tamamlandı sayma.
- ML değişiklikleri plandaki dondurma ve gösterim kapısı kararlarına tabidir;
  araştırma önerisi veya bir ara rapor yeni eğitim/erken gösterim onayı değildir.
- Dosyaları sorumluluğa göre ayır; gereksiz iskelet ve dosya çoğaltma.
- Yeni keşif bağlantılarını kullanıcıya tek tek tarayıcıda doğrulatmak rutin iş
  değildir: haftalık keşif yeterli kimlik kanıtlı adayları otomatik kabul eder,
  eksik/çelişkili olanları dışarıda bırakır. Elle kaynak incelemesi yalnız yeni
  bir kaynak/kod sorununun hedefli araştırması içindir.
- Bir bağlantı katalogdan kalıcı kaldırılırken `config/discovery.json`
  `retired_listing_bindings` kaydı da güncellenir.
- **Uzak PR aracıyla (Claude Duet) çalışma (14 Aralık kullanıcı kuralı):**
  Canlı veritabanı veya yerel `data/` gerektirmeyen kod ve test geliştirme
  işleri varsayılan olarak Claude Duet'e ayrı GitHub PR'ı olarak yaptırılır;
  kullanıcı aksini söylemedikçe yerel araç bu işleri doğrudan kodlamaz.
  Yerel araç önce kararları kullanıcıyla netleştirir, Duet'e kopyalanacak
  kapsam/yasaklar (`app/ml/`, `config/`, `migrations/`, `docs/gecmis.md`
  yasağı; `Co-Authored-By` ve yapay zekâ imzası yasağı) ve doğrulama
  listesini içeren hazır Türkçe promptu yazar; PR açılınca çalışma klasörünü
  bozmadan `git fetch origin` sonrası kod farkını inceler ve merge/eşitleme
  adımlarında yön verir. Canlı veri, veritabanı, katalog bakımı, haftalık
  kontrol, yedek, salt okunur canlı veri ölçümü ve belge/devir kapanışları
  yerelde yapılır.

## Canlı işler ve veri

- Siteye giden komutları kullanıcı kendi terminalinden çalıştırır: toplama turu
  (`python -m app.collection`), keşif (`python -m app.discovery`), Cimri alımı
  ve `tools/*` araçları. Sen komutu ve çıktıda neye bakılacağını ver; arka planda
  canlı iş yürütme.
- Zamanlanmış tur her gün 10:00 ve 22:00'de başlar ve yaklaşık 31 dakika sürer
  (`\FiyatTakip\FiyatToplamaTuru`, loglar `data/logs/`). O sırada canlı komut
  çalıştırma. Tur kodu başlarken içe aktarır; o saatlerde `app/` altındaki
  dosyaları yarım bırakma.
- Zamanlanmış keşif her Pazar 14:00'te başlar ve yaklaşık 35 dakika sürer
  (`\FiyatTakip\HaftalikKesif`, otomatik kabul modunda; loglar
  `data/logs/kesif_*.log`, raporlar `data/discovery/`). O sırada canlı komut
  çalıştırma; `app/discovery/` ve ortak dosyaları yarım bırakma.
- Günlük gölge görevi 11:00'de çalışır (`\FiyatTakip\GolgeTahmin`, loglar
  `data/logs/golge_*.log`). Görev sürerken ML ve ortak doğrulama kodunu yarım
  bırakma; elle ikinci bir günlük çalışma başlatma. Bekleme/telafi ve kilit
  sözleşmesi teknik rehberdeki günlük gölge çalışması bölümündedir.
- Gerçek kaynakta bulunmayan fiyat, stok, kimlik veya kapsam bilgisini uydurma.
- Gerçek veritabanına (`fiyat_takip`) yalnız okuma sorgusuyla bak. Testler
  yalnız adı `_test` ile biten veritabanını kullanır. Canlı ve yerel test
  veritabanlarının şifreleri yalnız `%APPDATA%\postgresql\pgpass.conf`
  dosyasındadır; repoya, belgeye veya mesaja yazılmaz.
- Docker teslim ortamı için 9 Kasım kullanıcı istisnası: yalnız bu ayrı
  kopyaya ait yönetici ve API parolaları ilk hazırlıkta ayrı üretilir; Git ve
  imaj dışında yerel gizli dosyalarda tutulup yalnız ilgili servise Compose
  secrets ile verilir. Canlı `pgpass.conf` Docker'a veya veri paketine
  taşınmaz. API, konteyner içinde `0600` izinli geçici `PGPASSFILE` kullanır.
  Parolalar komut çıktısına, bağlantı adresine, belgeye veya paket manifestine
  yazılmaz. Geri yükleme yalnız ayrı Docker kopyasına yapılır; canlı
  `fiyat_takip` veritabanına yazma yasağı sürer. Docker CI denemeleri de yalnız
  yapay veri ve `_test` veritabanı kullanır. Onaylı kapsam
  [planın 9.2 bölümünde](proje_plani.md#docker-ve-teslim-hedefi-92), ayrıntılı
  teslim sözleşmesi [Docker teknik rehberindedir](docs/docker_teknik.md#docker-imaj-ve-compose-temeli).
- Uygulanmış bir migration dosyası (ör. `001_initial.sql`) tek bir bayt bile
  değiştirilmez; şema değişikliği yeni numaralı dosyayla yapılır.

## Kod ve kontrol

- Sözleşmeleri koru:
  - Scraper'ın sözleşmesi `fetch(listing) -> PriceObservation`'dır.
  - Pazaryeri HTTP'si yalnız `app/scraper/http.py` ve `curl_cffi` ile yapılır.
    İki istisna vardır: `app/ui/api_client.py` (Streamlit istemcisi) ve
    `app/web_gateway.py` (web ağ geçidi, 4 Aralık kararı). İkisi de HTTPX ile
    yalnız sabit `http://127.0.0.1:8000` FastAPI adresine erişir; yönlendirme
    izlemez, ortam proxy'lerini kullanmaz ve zaman aşımı uygular. Diğer `app/`
    modülleri HTTPX veya başka HTTP kütüphanesi kullanamaz. Arayüz ve ağ
    geçidi doğrudan veritabanına bağlanmaz. Bunu `tests/test_http.py`
    denetler; sabit hedef, yönlendirme, zaman aşımı ve cevap/yol sınırları
    `tests/test_api_client.py` ile `tests/test_web_gateway.py` içinde ayrıca
    sınanır.
  - Yeni telefon veriyle, `config/discovery.json` üzerinden eklenir.
- Scraper ve keşfin kimlik kuralları yalnız canlıda görülen gerçek bir örnekle
  değiştirilir ve her değişikliğe regresyon testi eklenir.
- Kod tanımlayıcıları İngilizce, yorumlar ve kullanıcıya dönük mesajlar
  Türkçedir. Yorum yalnız "neden böyle?" sorusunu yanıtlar; tarih veya oturum
  anlatmaz.
- Kod değiştiğinde bütün testleri ve biçim denetimlerini çalıştır (Windows):
  `.venv\Scripts\python.exe -m pytest -q`,
  `.venv\Scripts\python.exe -m black --check app tests tools` ve
  `.venv\Scripts\python.exe -m flake8 app tests tools`.
  Veritabanı testleri `TEST_DATABASE_URL`, API okuma rolü testleri ayrıca
  `TEST_API_DATABASE_URL` ister; değişken tanımlı değilse yerelde atlanır.
  Her ikisi de yalnız `_test` veritabanına bağlanır. Testlere gerçek
  `DATABASE_URL` ve `API_DATABASE_URL` aktarılmaz. Çıktıda `skipped` sayısı
  0 değilse "bütün testler geçti" denmez.
- Tam `pytest` (veritabanı testleri dahil) yerel `localhost:5432` PostgreSQL
  erişimiyle (sandbox dışı, `BypassSandbox: true`) koşulur. Veritabanı
  erişimi olmayan ortamda yalnız DB dışı testler koşulacaksa aynı komut içinde
  `TEST_DATABASE_URL` ve `TEST_API_DATABASE_URL` geçici temizlenir (ör.
  `$env:TEST_DATABASE_URL=''; $env:TEST_API_DATABASE_URL=''; .venv\Scripts\python.exe -m pytest -q`)
  veya ilgili test dosyaları seçilir. Bağlanamayan test adresi aynı oturumda
  tekrar denenmeden hata verir (`tests/conftest.py`).
- `web/` değiştiğinde `web` klasöründe ayrıca `npm run api:types:check`,
  `npm run typecheck`, `npm run lint`, `npm run format:check`, `npm test` ve
  `npm run build` çalıştırılır (PowerShell 5.1'de `npm.cmd`).
- Test sonucunu canlı sonuçla karıştırma. Testler kuralları sınar; "testler
  geçti", "siteler bugün doğru okunuyor" ya da "pazaryerinin tamamı tarandı"
  anlamına gelmez.
- Yerel taslakları (`_eski_taslaklar/`) veya kurulu bağımlılıkları tamamlanmış
  özellik sayma.

## Git

- `git add .` kullanılmaz; dosyalar tek tek seçilir ve kullanıcının
  değişiklikleri korunur. `data/`, `artifacts/`, `_eski_taslaklar/`,
  `DEVAM.md`, `ARAC_GECISI.md` ve `CLAUDE.md` gönderilmez.
- Her plan adımı bitince tek commit atılır:
  1. Testler ve biçim denetimleri geçer.
  2. Dosya listesi, Türkçe commit mesajı ve doğrulama sonucu kullanıcıya gösterilir.
  3. Kullanıcı **bu gönderimi** açıkça onaylarsa commit ve push yapılır.
  4. Push sonrası aynı SHA'nın CI'ı (GitHub Actions) yeşil olmalıdır; pytest,
     Black ve Flake8 yanında ayrı web arayüzü (`frontend`) işi ve yapay Docker
     kabul/rapor işi de doğrulanır.
- Her commit/push için ayrı açık onay gerekir. Planın onaylanması veya adımın
  tamamlanması gönderim yetkisi sayılmaz; uygulama planı ve katalog kabulü de
  ayrıca onaylanır.
- Push/CI sonrası geçmiş ve durum belgelerine eklenen kapanış notları
  sonraki onaylı gönderime kalır; bunlar için ikinci otomatik commit/push yapılmaz.
- Commit'lerde ve PR'larda yazar yalnız kullanıcıdır (Emir-Ars).
  `Co-Authored-By` satırı veya herhangi bir yapay zekâ imzası (Claude, Codex…)
  eklenmez.
- `gh` kurulu değil. CI sonucu herkese açık API'den okunur:
  `https://api.github.com/repos/Emir-Ars/Urun-indirim-takip/actions/runs`.

## Windows notları

- Python: `.venv\Scripts\python.exe`. Kabuk: Windows PowerShell 5.1.
- Türkçe commit mesajını UTF-8 bir dosyaya yaz ve `git commit -F <dosya>` kullan;
  here-string ile boru hattı mesajı bozar.
- PowerShell'den `psql -c` sorgusunda Türkçe harf kullanma (kod sayfası
  857/1254); veritabanı okuması için küçük bir Python betiği daha güvenlidir.
- `.ps1` dosyaları UTF-8 **BOM'lu** kaydedilir; PowerShell 5.1 BOM'suz
  dosyadaki Türkçe karakterleri bozar.
- Terminalde Türkçe çıktı için `[Console]::OutputEncoding = [Text.Encoding]::UTF8`.
