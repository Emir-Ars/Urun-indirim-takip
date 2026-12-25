# Proje çalışma talimatları (ortak)

Ortak çalışma kuralları yalnız burada değiştirilir; hafızaya güvenilmez, kalıcı kararlar Git belgelerinde, geçici devir `DEVAM.md`'dedir.

## Oturum başında

1. `proje_plani.md`: kararlar, aşama durumu, sıradaki iş.
2. `DEVAM.md` (varsa, Git dışı): yarım iş, bekleyen kararlar.
3. `git status` ve `git log --oneline -5`.
4. Gerekirse `docs/teknik.md` ve `README.md`.

## Oturum sonunda ve araç değiştirmeden önce

Oturum biterken veya "devir notunu güncelle" denince `DEVAM.md` yeniden yazılır. İki araç aynı anda çalışmaz; geçiş adımları yerel `ARAC_GECISI.md`'dedir (Git dışı). `DEVAM.md` başlıkları:

- Tarih, saat, notu yazan araç
- Aşama ve adım (`proje_plani.md`)
- Yapıldı, commit edilmedi: dosyalar ve değişiklik
- Bekleyen kararlar ve verilen cevaplar
- Sıradaki iş
- Kullanıcının çalıştıracağı komutlar ve bakılacak çıktı
- Riskler ve açık sorular

## Belgeler: hangi bilgi nereye yazılır

Belgeleri araçlar kendiliğinden günceller; güncellenen belge mesajda bir cümleyle söylenir.

| Ne olduğunda | Belge |
|---|---|
| Karar, plan veya sıra değişti | `proje_plani.md` (tarih + tek satır gerekçe) |
| Kod davranışı, komut, çıkış kodu, kural değişti | `docs/teknik.md`; teslim adımıysa `docs/teslim.md` |
| Canlıda yeni sınır veya hata | `docs/teknik.md` "Bilinen sınırlar" |
| Adım bitti, push edildi, CI görüldü | `docs/gecmis.md` tek satır (SHA, CI) + plan durum satırı |
| Kapsam sayıları değişti | README "Güncel kapsam" (tarihli) |
| Kalıcı çalışma kuralı | `AGENTS.md` |
| Oturum bitiyor, araç değişiyor | `DEVAM.md` |

- Oturum günlüğü yazılmaz (20 Ekim).
- `docs/arastirma/` karar öncesi kaynaktır; onaylı iş sayılmaz.
- Aynı bilgi kopyalanmaz, bağlantı verilir; çelişen eski bilgi düzeltilir.
- `docs/arsiv/` dondurulmuştur.
- `data/` ve `artifacts/` Git dışındadır.

## Kullanıcıyla çalışma

- Kullanıcı öğrenen bir stajyer; bütün mesajlar Türkçe.
- Mesajda adımı belirt (ör. "Adım 3.2"); biten, süren, bekleyen işi ayır.
- Adım adım ilerle, her adımdan sonra dur; kullanıcıdan tek mesajda tek iş iste, sonucu gelince sıradakini ver (25 Aralık); başlamadan sorunu, yaklaşımı, dosyaları ve doğrulamayı basitçe açıkla.
- Önce plan, sonra onay, sonra kod; plan veya açıklama istenince kod yazma.
- Önerini açıkça söyle. Bulunan eksik veya tutarsızlık aynı adımda bildirilir, ilgiliyse aynı adımda tamamlanması önerilir (4 Aralık); kapsamı büyüten iş onayla yapılır.
- Mimari seçimleri kullanıcıyla netleştir; çelişen belgeyi güncel karara uydur. Planlanan, uygulanmış ve bekleyen işi karıştırma.
- Açık işler için [Güncel takip tablosu](proje_plani.md#güncel-takip-tablosu); kod/CI ile fiziksel kabulü ayrı izle, erişim yokken tamamlandı sayma.
- ML, plandaki dondurma ve gösterim kapılarına tabidir; araştırma önerisi veya ara rapor eğitim/gösterim onayı değildir.
- Dosyaları sorumluluğa göre ayır; gereksiz iskelet yok.
- Rutin keşifte bağlantıları tarayıcıda tek tek doğrulatma; haftalık keşif otomatik kabul eder.
- Bağlantı katalogdan kalıcı kaldırılırken `config/discovery.json` `retired_listing_bindings` güncellenir.
- **Claude Duet PR kuralı (14 Aralık):** Canlı veritabanı veya `data/` gerektirmeyen kod/test işleri, aksi denmedikçe Claude Duet'e ayrı PR olarak yaptırılır; yerel araç bunları kodlamaz. Yerel araç kapsamı, yasakları (`app/ml/`, `config/`, `migrations/`, `docs/gecmis.md`; `Co-Authored-By` ve yapay zekâ imzası) ve doğrulamayı içeren Türkçe prompt yazar; PR'ı `git fetch origin` sonrası çalışma klasörünü bozmadan inceler, merge/eşitlemeye yön verir. Canlı veri, katalog bakımı, yedek ve kapanışlar yerelde yapılır.

## Canlı işler ve veri

- Siteye giden komutları (`app.collection`, `app.discovery`, Cimri, `tools/*`) kullanıcı çalıştırır; sen komutu ve bakılacak çıktıyı verirsin, arka planda canlı iş yürütmezsin.
- Zamanlanmış görevler (`\FiyatTakip\`, `data/logs/`): tur `10:00`/`22:00` (~31 dk), gölge `11:00`, keşif Pazar `14:00` (~35 dk). Bu sürelerde canlı komut çalıştırılmaz, ilgili kod yarım bırakılmaz, elle ikinci gölge başlatılmaz.
- Kaynakta olmayan veri uydurulmaz.
- Gerçek `fiyat_takip` salt okunur; testler yalnız `_test` veritabanını kullanır. Şifreler yalnız `%APPDATA%\postgresql\pgpass.conf` ve Compose secrets'tadır; repoya, belgeye, mesaja yazılmaz.
- Docker istisnası (9 Kasım): teslim kopyasının ayrı parolaları Compose secrets ile verilir; canlı `pgpass.conf` taşınmaz, geri yükleme yalnız Docker kopyasına, CI yalnız yapay veri ve `_test` ile. Ayrıntı: [planın 9.2 bölümü](proje_plani.md#docker-ve-teslim-hedefi-92), [Docker teknik rehberi](docs/docker_teknik.md#docker-imaj-ve-compose-temeli).
- Uygulanmış migration değişmez; şema değişikliği yeni numaralı dosyayla yapılır.

## Kod ve kontrol

- Scraper sözleşmesi `fetch(listing) -> PriceObservation`; pazaryeri HTTP'si yalnız `app/scraper/http.py` + `curl_cffi`.
- İstisna: `app/ui/api_client.py` ve `app/web_gateway.py` HTTPX ile yalnız `http://127.0.0.1:8000` adresine gider (yönlendirme/proxy yok, zaman aşımı var). Denetim: `tests/test_http.py`, `tests/test_api_client.py`, `tests/test_web_gateway.py`.
- Yeni telefon `config/discovery.json` ile eklenir; kimlik kuralı yalnız canlı örnek ve regresyon testiyle değişir.
- Tanımlayıcılar İngilizce, yorumlar Türkçe; yorum yalnız "neden?"i anlatır.
- Kod değişince: `.venv\Scripts\python.exe -m pytest -q`, `.venv\Scripts\python.exe -m black --check app tests tools`, `.venv\Scripts\python.exe -m flake8 app tests tools`.
- Veritabanı testleri `TEST_DATABASE_URL`/`TEST_API_DATABASE_URL` ile yalnız `_test` veritabanına bağlanır; gerçek `DATABASE_URL`/`API_DATABASE_URL` aktarılmaz. `skipped` 0 değilse "bütün testler geçti" denmez.
- Tam `pytest` yerel `localhost:5432` ile sandbox dışında (`BypassSandbox: true`) koşulur. Veritabanısız ortamda: `$env:TEST_DATABASE_URL=''; $env:TEST_API_DATABASE_URL=''; .venv\Scripts\python.exe -m pytest -q` (`tests/conftest.py`).
- `web/` değişince `web` içinde (`npm.cmd`): `npm run api:types:check`, `npm run typecheck`, `npm run lint`, `npm run format:check`, `npm test`, `npm run build`.
- Test sonucu canlı sonuç değildir; `_eski_taslaklar/` veya kurulu bağımlılık tamamlanmış özellik sayılmaz.

## Git

- `git add .` yasak; dosyalar tek tek seçilir. `data/`, `artifacts/`, `_eski_taslaklar/`, `DEVAM.md`, `ARAC_GECISI.md`, `CLAUDE.md` gönderilmez.
- Her plan adımı tek commit: testler geçer, dosya listesi ve Türkçe mesaj gösterilir, kullanıcı **bu gönderimi** onaylarsa commit ve push yapılır, aynı SHA'nın CI'ı (test, `frontend`, Docker) yeşil olmalıdır.
- Her commit/push için ayrı açık onay gerekir; plan onayı gönderim yetkisi değildir. Uygulama planı ve katalog kabulü ayrıca onaylanır; kapanış notları sonraki onaylı gönderime kalır.
- Yazar yalnız `Emir-Ars`; `Co-Authored-By` veya yapay zekâ imzası eklenmez.
- `gh` kurulu değil; CI sonucu: `https://api.github.com/repos/Emir-Ars/Urun-indirim-takip/actions/runs`.

## Windows notları

- Python: `.venv\Scripts\python.exe`; kabuk PowerShell 5.1.
- Türkçe commit mesajı için `git commit -F <dosya>`.
- `psql` yerine Python betiği kullan.
- `.ps1` dosyaları UTF-8 BOM'lu kaydedilir.
- Türkçe çıktı: `[Console]::OutputEncoding = [Text.Encoding]::UTF8`.
