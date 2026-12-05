# Docker teslim teknik rehberi

Bu belge [ana teknik rehberin](teknik.md) Docker teslim alt rehberidir:
imaj, Compose, gizli parola dosyaları, paket dışa aktarma, ayrı kopya
hazırlama, tek komutla kullanım, kabul senaryoları ve gösterim bakımı
sözleşmelerini tutar.

- Teslim kullanıcısı rehberi: [teslim.md](teslim.md)
- Ana teknik rehber (keşif, fiyat okuma, DB, API, ekran, haftalık yedek, bilinen sınırlar): [teknik.md](teknik.md)
- ML teknik rehberi: [ml_teknik.md](ml_teknik.md)
- Docker teslim hedefi ve kararlar: [proje_plani.md](../proje_plani.md#docker-ve-teslim-hedefi-92)
- Uygulama geçmişi (tarih, commit, CI): [gecmis.md](gecmis.md#aşama-9-docker-teslim-yazılımı-ve-yerel-kabul)

## İçindekiler

- [Docker: imaj ve Compose temeli](#docker-imaj-ve-compose-temeli)
  - [İmaj ve servis tanımları](#i̇maj-ve-servis-tanımları)
  - [Web arayüzü derlemesi](#web-arayüzü-derlemesi)
  - [Gizli dosyalar](#gizli-dosyalar)
  - [Temel doğrulama ve kilit yenileme](#temel-doğrulama-ve-kilit-yenileme)
- [Docker: paket ve veritabanı aktarımı](#docker-paket-ve-veritabanı-aktarımı)
  - [Dışa aktarma ve paket sözleşmesi](#dışa-aktarma-ve-paket-sözleşmesi)
  - [Docker kopyasını hazırlama](#docker-kopyasını-hazırlama)
  - [Docker: tek komutla kullanım](#docker-tek-komutla-kullanım)
  - [Docker kabul senaryoları](#docker-kabul-senaryoları)
  - [Docker servis bağlantısı ve gösterim bakımı](#docker-servis-bağlantısı-ve-gösterim-bakımı)

## Docker: imaj ve Compose temeli

Teslim ortamı ayrı Docker kopyasını kurar. İmaj, paket aktarımı,
API/ekran bağlantısı ve ortak PowerShell girişi
[Docker adımlarında](../proje_plani.md#docker-yazılımı-ve-yerel-kabul-9297)
kayıtlıdır. Windows görevleri ve canlı veritabanı kaynak sistemde kalır.

### İmaj ve servis tanımları

- Python `3.13.15-slim-bookworm` ve PostgreSQL `17.11-bookworm` imajları
  SHA-256 ile sabittir. LightGBM için `libgomp1` sürümü de sabittir.
  Bağımlılıklar kilitli wheel hash'leriyle kurulur ve `pip check` çalışır.
- Uygulama `/app/app` içindedir ve `/app` göreli ML yollarının köküdür.
  İmajda yalnız gerekli kaynak, `.streamlit/config.toml` teması, bağımlılık
  kilidi, SQL okuma rolü betiği ve `/opt/delivery/shadow.json` ön kayıt
  referansı bulunur. Referans
  model kimliği ile yolları doğrular. Gerçek veri, model, rapor, parola
  ve çalışma ayarı Prepare ile sağlanır. `.dockerignore` izin listesiyle,
  Dockerfile açık `COPY` yollarıyla sınırlandırılır.
- API ve UI `10001:10001` ile, salt okunur dosya sistemi, yazılabilir
  `/tmp` (`size=64m,noexec,nosuid,nodev`), `cap_drop: [ALL]`,
  `no-new-privileges:true`, `init: true` ve `mem_limit`/`pids_limit`
  sınırlarını kullanır (`db` servisi de `init: true`,
  `no-new-privileges:true`, `mem_limit: 512m`, `pids_limit: 256` taşır).
  `Dockerfile` standart OCI `LABEL` etiketlerini içerir. Giriş komutu
  süreci devreder. Varsayılan imaj komutu Python sürümünü yazar.
- `db`, `api` ve `ui` için `restart: "no"` geçerlidir. `ui` servisi
  [web ağ geçididir](teknik.md#web-ağ-geçidi) (`uvicorn
  app.web_gateway:create_gateway --factory`, konteyner içi 8501,
  `WEB_DIST_DIR=/app/web_dist`). Streamlit kodu ve paketi imajda kalır
  ama Docker'da çalıştırılmaz; yedek Streamlit ekranı yalnız kaynak
  bilgisayarda açılır. UI `network_mode: service:api` ile API ağını
  paylaşır. Yalnız `127.0.0.1:8503 → 8501` yayımlanır. Ağ geçidinin API
  hedefi `127.0.0.1:8000` olarak kalır.
- Sağlık sırası DB → API `/health` (hafif standart kütüphane `http.client`
  ile `200` ve `{"ready": true}`) → UI `/_web/health` (`index.html`
  varsa `200 ok`). Gerekli yeniden oluşturma
  API ve UI için birlikte yapılır. `depends_on.restart: true`
  Compose işlemine bağlıdır. Yapay kabul (`tools/docker_check.py`) ikinci
  bir yapay paketle geçiş (upgrade) ve önceki pakete geri alma (`Rollback`)
  senaryosunu da doğrular.
- `database`, `configuration` ve `shadow` alanları Compose proje adına
  (`-p`) göre ayrılır. PostgreSQL verisi `/var/lib/postgresql/data`
  altındadır. API, `/app/config` ve `/app/data/ml/golge` alanlarını salt
  okunur bağlar.

### Web arayüzü derlemesi

- `Dockerfile` üç aşamalıdır. `web-builder` (`node:26.14.0-bookworm-slim`,
  SHA-256 ile sabit) `package-lock.json`'dan `npm ci --ignore-scripts`
  ile kurar ve `npm run build` ile derler. `web-fingerprint` aynı Python
  taban imajında `app/delivery/web_source.py` betiğini çalıştırır. Son
  aşama yalnız derlenmiş `dist/`'i `/app/web_dist` (sahip `10001`) ve
  parmak izini `/opt/delivery/web_source.sha256` olarak alır. Son imajda
  Node.js, npm, `node_modules` ve web kaynağı yoktur.
- `.dockerignore` web klasöründen yalnız derleme girdilerine izin verir;
  liste `web_source.py`'deki `BUILD_FILES`/`BUILD_DIRS` ile aynıdır ve
  `tests/test_docker_check.py` bunu denetler. Yereldeki `node_modules/` ve
  `dist/` bağlama girmez.
- Kod parmak izi (`code_sha256`) web derleme girdilerini de kapsar.
  Kaynak bilgisayarda `web/` dosyalarından, imajda kayıtlı değerden okunur;
  satır sonu ve BOM farkı sonucu değiştirmez. Yalnız web değişse de
  Prepare imajı yeniden derler. Yapay kabul, imajdaki değerin kaynakla
  aynı olduğunu, `index.html` ve JS dosyalarının varlığını ve Node'un
  bulunmadığını ayrıca denetler.
- Web derlemesi ilk hazırlıkta npm paketlerini internetten indirir;
  sonraki açılışlar imajı yeniden derlemez.

### Gizli dosyalar

`DELIVERY_STATE_DIR` varsayılan `data/teslim` konumunu değiştirir.
İlk Prepare, paket kimliğine bağlı ayrı parolaları üretir.

- `secrets/admin_password` DB ve bakım profili `transfer` içindir.
  DB dosyayı `POSTGRES_PASSWORD_FILE` ile okur.
- `secrets/api_password` API ve `transfer` içindir. `--api` giriş
  seçeneği `/tmp/api-pgpass-*` dosyasını `0600` izinle oluşturur ve
  `PGPASSFILE` yolunu yalnız başlattığı sürece verir. Parola URL'ye
  veya çıktıya yazılmaz. UI bu hazırlığı kullanmaz.

Giriş yardımcısı sabit `db:5432` üzerinde `fiyat_takip` ve
`fiyat_takip_api` çiftini kabul eder. Testte `_test` DB ve
`fiyat_takip_api_test` kullanılır. Parolalı/parametreli URI ve diğer
hedefler reddedilir. Hazırlık hatası güvenli mesajla 1, komut yokluğu
2 döner.

### Temel doğrulama ve kilit yenileme

Proje kökünde, Docker Desktop Linux motoru açıkken:

```powershell
docker compose config --quiet
docker build --platform linux/amd64 -t fiyat-takip-teslim:local .
docker run --rm --network none --read-only --tmpfs /tmp:mode=1777 fiyat-takip-teslim:local python --version
```

Bu kontroller imajı doğrular. Hazır kopyanın normal açılışı
[Start ile yapılır](#docker-tek-komutla-kullanım).

Bağımlılık kilidi için paket çözümlemesini Linux'ta yeniden çalıştır.
Windows `pip freeze` kilit girdisi olarak kullanılmaz.

```powershell
New-Item -ItemType Directory -Force artifacts/docker93 | Out-Null
.venv\Scripts\python.exe -m tools.docker_lock input --output artifacts/docker93/requirements.in
$dockerPythonImage = ((Select-String -Path Dockerfile -Pattern '^FROM python:' | Select-Object -Last 1).Line -split ' ')[1]
$dockerResolveMount = "type=bind,source=$((Resolve-Path artifacts/docker93).Path),target=/work"
docker run --rm --platform linux/amd64 --mount $dockerResolveMount --workdir /work $dockerPythonImage python -m pip install --dry-run --ignore-installed --only-binary=:all: --disable-pip-version-check --report report.json -r requirements.in
.venv\Scripts\python.exe -m tools.docker_lock lock --report artifacts/docker93/report.json --output requirements-linux.lock
```

`lock`, pip raporu sürüm 1 ve Python 3.13.15 / CPython / Linux
x86_64 bekler. Wheel'ler tekil, hash'li ve yayında olmalıdır. Doğrudan
URL reddedilir. Gereksinim ve ek özellikler `pyproject.toml` ile
eşleşmelidir. Kilit, bağımlılık girdi SHA'sını da taşır. Sürüm seçimini
incele ve kilit değişince imajı, testleri ve biçimi doğrula.


## Docker: paket ve veritabanı aktarımı

### Dışa aktarma ve paket sözleşmesi

Kaynak Windows sisteminde kullanıcı proje kökünden, toplama/keşif/gölge
yazımı bittikten sonra çalıştırır. `DATABASE_URL` şifresizdir. Parola
Windows `pgpass.conf` dosyasından okunur.

```powershell
$teslimPaket = "data\teslim\paketler\paket_$(Get-Date -Format yyyyMMdd_HHmmss)"
.venv\Scripts\python.exe -m app.delivery export --output $teslimPaket
.venv\Scripts\python.exe -m app.delivery verify --bundle $teslimPaket
```

PostgreSQL 17 aracı gerekir. Varsayılan yol
`C:\Program Files\PostgreSQL\17\bin\pg_dump.exe`, seçenek
`--pg-dump <DOSYA>`dır. Çıktı klasörü yeni ve resmî gölge kökünün
dışında olmalıdır. Kaynak URI'de parola, `passfile`, `service` ve
ortamda `PGPASSWORD`, `PGPASSFILE`, `PGSERVICE` reddedilir.

- Toplama/keşif kilidi ve `tahmin.lock` beklemeden alınır. `running`
  tur işlemi durdurur. Kapanmış `interrupted` turlar pakete girer.
- `REPEATABLE READ READ ONLY` işleminde tablo/görünüm sayısı, sıralı
  satır SHA'ları ve kimlik dizisi okunur. `pg_export_snapshot()`
  aynı görüntüyü `pg_dump --format=custom --snapshot=…` sürecine
  verir. Döküm `default_transaction_read_only=on` ile çalışır.
  Parola argümana eklenmez.
- Katalog/DB, migration checksum'ları ve PostgreSQL 17 yapısı
  doğrulanır. Tablo, sütun, indeks, kısıt, görünüm, fonksiyon,
  tetikleyici ve dizi tanımları kapsamdadır. Yapı parmak izi 001–005'e
  aittir. Yeni migration bu sözleşmenin test DB'de doğrulanmasını ve
  güncellenmesini gerektirir.
- Katalog, keşif, runtime, Cimri eşleştirmesi ve gölge ön kaydı;
  modelin etiket/girdi/bölme/model kanıtı; tamamlanmış resmî
  tahmin/değerlendirme ve zorunlu kaynak görüntüleri kopyalanır.
  Görüntüler içerik SHA'sına göre taşınır. Raporlardaki eski Windows
  yolları korunur. Yarım klasör, kilitler, sırlar, devir dosyaları ve
  Windows gösterim onayı paket dışındadır. Model kanıtı eğitim, yeni
  tahmin veya pickle yüklemesi olmadan doğrulanır.

En son yazılan `manifest.json` biçim, UTC hazırlama anı, Git commit'i,
çalışma ağacı durumu, kod/bağımlılık SHA'sı, DB/migration/yapı kanıtı,
model SHA'sı ve dosya SHA'larını taşır. Paket kimliği ham manifest
SHA'sıdır. Uyumluluk kod içeriğine dayanır. Kodda CRLF/LF normalize
edilir. Kanıt dosyalarının baytları korunur.

`verify` eksik/fazla dosyayı, güvensiz yolu, sembolik bağlantıyı veya
Windows yeniden yönlendirmesini reddeder. Hash, model, tekil ürün/gün,
kayıtların kaynak görüntüleri, kod, migration ve şema uyuşmalıdır.
Tek JSON satırı parola veya olasılık içermez. Başarıda `0`,
doğrulama/bağlantı/araç hatasında `1`, argüman hatasında `2`, meşgul
ortak kilitte `3` döner. Yarım
dışa aktarma korunur. Yeni klasörle tekrar denenir.


### Docker kopyasını hazırlama

Paket desteklenen Windows teslim bilgisayarında şu girişle hazırlanır:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\teslim.ps1 -Action Prepare -Bundle <PAKET_KLASORU>
```

`Bypass` yalnız çağrılan PowerShell süreci içindir. Prepare, Start ve
Rollback gerekirse Docker Desktop'ı gizli açmayı dener ve Linux
motorunu en çok iki dakika bekler. Docker/WSL2 ilk kurulumu kullanıcıya
aittir. Teslimde yerel Python/PostgreSQL gerekmez. İlk Prepare
uyumlu varsayılan imaj yoksa imajı oluşturur ve gerekirse sabit PostgreSQL
imajını indirir. Bu adım internet isteyebilir. Uyumsuz özel imaj veya
paket reddedilir.

1. Sabit `desktop-linux` motorunda paket, ağsız ve salt okunur
   doğrulanır. PostgreSQL 17.11 imajı hedef DB'yi oluşturmadan arşiv
   listesini okur.
2. Paket SHA'sının ilk 24 karakteri Compose proje adını belirler.
   Hazırlık `data/teslim/<TAM_SHA>/` altında tutulur. Ayrı rastgele
   parolaların Windows ACL'si mevcut kullanıcıya ve SYSTEM'e açıktır.
3. Yalnız `db` açılır. Yeni hedefte NOLOGIN `fiyat_takip_owner`
   oluşturulur. Arşiv konteynerin yerel soketinden tek işlemde yüklenir.
   DB adı korunur. Kaynak adresi hedefe verilmez.
4. Satır, şema ve dizi kanıtları eşleşir. DB, şema ve nesne sahibi
   NOLOGIN rolüdür. `api_okuma_rolu.sql` kullanılır.
   `validate_readiness` API'nin SELECT yetkisini ve yazma yetkisinin
   bulunmadığını doğrular.
5. Ayar ve ML dosyaları kopyalanır. Kalıcı alanda
   `.delivery_ready.json`, bilgisayarda `prepared.json` en son
   yazılır. Yeni kopyada gösterim kapalıdır.

`bootstrap`, `finalize` ve `check` bakım komutlarıdır. Linux Docker
dışında veya `db:5432` dışında yazan bağlantı açılmaz. CLI ayrıntılı
hatayı gizler. `transfer` ayar ve gölge alanlarını yazabilir. API
salt okunur bağlanır. UI DB sırrı almaz.

Aynı pakette Prepare, hazır veri, dosyalar, sahiplik ve okuma rolünü
yeniden doğrular. Geri yükleme tekrarlanmaz. Yarım veya başka pakete
ait alan korunur. Gerçek kopyada izinler salt okunur SQL ile incelenir.
Yazmanın reddi yapay `_test` kopyasında sınanır.
[İlk aktarım kabulü](arsiv/teknik_2026-11-23.md#docker-kopyasını-hazırlama)


### Docker: tek komutla kullanım

Ortak giriş `scripts/teslim.ps1` dosyasıdır. Kullanıcı adımları
[teslim rehberindedir](teslim.md).

**Export.** Kaynak Windows'ta `.venv`, PostgreSQL 17 araçları ve
şifresiz `DATABASE_URL` kullanır. Tarama ve gölge kilitlerini korur.
Zaman damgalı yeni klasör `-Output <YENI_KLASOR>` ile seçilebilir.
Teslim kopyasındaki diğer işlemler yerel Python/PostgreSQL istemez.

**Prepare ve Rollback.** Prepare, ekran kapalıysa paketi hazırlar ve
seçer. Ekranı Start açar. Ekran açıksa önce eski API/UI durur, aday
API/UI birlikte açılır. Sağlık doğrulanınca seçim değişir ve eski DB
kapanır. Aday açılamazsa aday durur, önceki ekran yeniden açılır ve
seçim korunur. Kurtarma hatası ayrıca bildirilir, veri korunur.
Rollback aynı geçişi kullanarak seçili ve önceki paketi değiştirir.
Aynı pakette Prepare seçim geçmişini ve DB'yi korur.

Windows ön kontrolü, paket girişlerinin tam yollarını ve proje altında
oluşturulacak `prepared.json.<GUID>.tmp.bak` yolunu ölçer. 259 karakter
kabul edilir. Daha uzun bir yolda Prepare çıkış 1 verir. Paket içindeki
bağlantılar üzerinden başka klasörlere geçilmez. Yolda geçersiz karakter
(ör. değiştirilmemiş `<PAKET_KLASORU>` yer tutucusu) varsa ya da klasör
yoksa Prepare Docker'a geçmeden "Paket klasörü bulunamadı" mesajıyla çıkış
1 verir; yol mesajda tekrarlanmaz.

Seçim `data/teslim/selection.json` içindedir. Paketin `prepared.json`
dosyası imajın tam SHA kimliğini ve o paketin `compose.yaml` SHA'sını
tutar. Eski kayıt aynı paketin başarılı Prepare doğrulamasıyla,
DB yüklemeden bir kez güncellenir. Start ve Rollback kayıtlı imaj
kimliğini kullanır. Geri dönüş için eski imaj, paket ve alanlar gerekir.

**Start.** Paket, model, kod, hazır DB, rol ve dosya uyumu denetlenir.
DB → API → UI sağlıklıysa hazır mesajı verilir. Sağlıklı servisler
korunur. Yenileme gerekirse API/UI birlikte oluşturulur. Start, Stop ve
Rollback yerel imaj ve paketleri kullanır. Ekran yalnız
`http://127.0.0.1:8503` üzerindedir. Port başka uygulamadaysa işlem
durur. API/DB portları yayımlanmaz.

`Start -Open` sağlık kontrolü geçince sabit ekran adresini varsayılan
tarayıcıda açar. Tarayıcı başlatılamazsa sağlıklı servisler çalışır ve
adres elle açılmak üzere gösterilir. Status, seçili hazırlık kaydındaki
`database` ve `captured_at` değerlerini gösterir. Tarih UTC'dir. Eski
kayıtta alan eksikse doğrulanmış paket manifestindeki `created_at` kullanılır.

Ortak `.prepare.lock` meşgulse çağrı beklemeden hata verir. Geçici Compose
ortamı çağrı sonunda geri alınır. Status, Logs ve Stop kapalı motoru
açmaz. Logs sınırlı satır gösterir, parola ve parolalı DSN'yi maskeler.
Stop yalnız seçili servisleri kapatır. Kalıcı alanlar korunur.

PowerShell başarıda `0`, işlem/doğrulama hatasında `1`, parametre
bağlama hatasında PowerShell kodunu verir. Export Python CLI'ın
`0/1/2/3` kodunu korur. `teslim_hazirla.ps1` aynı Prepare yolunu çağırır.

`tools/docker_check.py` yeni bir `artifacts/` çıktı klasörü ve yerel
Docker motoru ister. Yalnız yapay `teslim_kabul_test` kaynağından
PostgreSQL 17 arşivi üretip ayrı hedefe yükler. Şema/veri/rol/dosya,
ağ geçidi HTTP'si, hata/kesinti, kalıcılık, Linux kapısı ve güncellik
denetlenir.
Canlı bağlantı ortamı aktarılmaz. Test parolaları kayıtta maskelenir.

Ayrı CI işi imajı kurar, aynı aracı çalıştırır ve yapay raporu yükler.
Yalıtılmış senaryoda hedef ağ `internal: true`, normal Start
`--pull never` kullanır. Ağ ayarı konteynerle sınırlıdır. Konteyner
içi ağ geçidi HTTP'si ve dış TCP'nin başarısızlığı birlikte sınanır.
Host tarayıcı portu (`/_web/health`) normal ağda ayrıca denetlenir.

Ağ geçidi kabulü `ui` konteynerinde tarayıcının yolunu izler: ana sayfa
HTML türü, `no-cache` ve satır içi tema betiğinin özetini taşıyan CSP ile;
`/assets` dosyaları `immutable` önbellekle ve doğru JS türüyle; uygulama
içi `/telefon/...` yolu aynı sayfayla gelir, eksik dosya 404'tür. Ürün
fiyatı/geçmişi, ürün özeti, genel bakış ve `/api/v1/delivery` ağ geçidinden
okunur; ürün cevabının ETag'iyle koşullu istek 304 alır. Yapay paket tek
ürünlü olduğundan karşılaştırma ucu tek anahtarla 422, bilinmeyen ikinci
anahtarla 404 ve `no-store` döndürmelidir; bu, virgüllü sorgunun bozulmadan
iletildiğini sınar. API veya DB
kesintisinde sayfa sağlığı sürer, API isteği `no-store` 502/503 alır.
Tarayıcıda çizim (React, grafikler, "Test verisi" rozeti) bu kabulün
kapsamı dışındadır; web birim testleri ve tarayıcı denemesiyle sınanır.

```powershell
.venv\Scripts\python.exe tools/docker_check.py --context desktop-linux --output artifacts/docker-kabul-yeni
```

Yerel kabul 8503 portunu kullanır. Teslim ekranını önce Stop ile
kapat, sonra Start ile yeniden aç. Araç sonunda kendi projelerini
`compose down` ile kaldırır: konteyner ve ağlar silinir, veri birimleri
korunur (`stop` ağları bırakıyor ve Docker'ın adres havuzunu
dolduruyordu). Her çalıştırmada yeni çıktı klasörü seç. Başarıda
`report.json`, hatada son başarılı adımlar, maskelenmiş `failure.log` ve
kaldırılmadan önce alınan maskelenmiş `compose_logs.txt` korunur. Python yalnız geliştirici kabulü için gerekir.
[Yerel kabul ayrıntıları](arsiv/teknik_2026-11-23.md#docker-tek-komutla-kullanım)


### Docker kabul senaryoları

Bu senaryolar kaynak bilgisayarda ve CI'da uygulandı. İkinci fiziksel
Windows bilgisayarındaki ilk kurulum, [teslim sınırı](../proje_plani.md#6-bilinen-sınırlar-özet)
olarak kayıtlıdır. [Kullanıcı kontrolleri](teslim.md#kabulün-kapsamı)

- Boş Docker ortamına kurulum ve aynı paketi tekrar hazırlama.
- Eksik/bozuk dosya, yanlış model veya uyumsuz şemada aktarımın reddi.
- Kaynak/kopya veri karşılaştırması; migration ve resmi dosya hash eşleşmesi.
- API hesabıyla yazmanın reddi; ekranın DB bağlantısı/parolası almaması.
- Yalnız `127.0.0.1:8503` ekran erişimi ve mevcut yerel uygulamayla birlikte
  çalışma; API/DB kesintisi, yeniden başlatma ve API–ekranın birlikte
  yeniden oluşturulması.
- Durdur/aç ve konteyner yenilemesinde verinin korunması; yeni paket
  geçişinin başarısızlığında önceki pakete dönüş.
- Kapalı gösterimde olasılık çıkmaması, gün değişince eski tahminin
  gösterilmemesi; açma/kapatma koşullarının yapay testlerle Linux'ta doğrulanması.
- Hazırlanmış sistemin internet kapalıyken açılması.

### Docker servis bağlantısı ve gösterim bakımı

API Docker DB'sini SELECT hesabıyla, ayar ve gölge alanlarını salt
okunur açar. UI (web ağ geçidi) API ağını paylaşır ve tarayıcının
izinli API isteklerini `http://127.0.0.1:8000`'e iletir. Ekran
`http://127.0.0.1:8503` üzerindedir. UI ayar veya gölge alanı, DB
adresi ya da parolası almaz; teslim bilgisini API'den okur.

`DELIVERY_MANIFEST_PATH=/app/config/.delivery_ready.json` yalnız API
servisine verilir; API `DeliveryState` kaydını `load_configured_state`
ile okur ve veritabanına gitmeden `GET /api/v1/delivery` ile sunar. Yapay
Docker kabulü bu ucun hem API'de hem ağ geçidinden `mode=delivery`,
`verified=true` ve `_test` veritabanı döndürdüğünü denetler.

Web ekranının üst çubuğundaki **Teslim** rozeti aktarım zamanını
İstanbul saatiyle gösterir; ayrıntısında commit ve paket özeti vardır.
Saat paketin UTC hazırlama zamanından gelir. Veritabanı adı `_test` ile
biten doğrulanmış kopyada ayrıca **Test verisi** uyarısı çıkar. Kayıt
eksik veya geçersizse rozet "Teslim (Doğrulanamadı)" olur ve fiyat/grafik
çalışır. Bu ayarı almayan normal Windows API'si "Yerel Kurulum" bildirir.
`prepared.json` bilgisayardaki hazırlık/seçim işlemlerine aittir.

FastAPI'nin `/docs` sayfası 8503 üzerinden de açılır, ancak internetsiz
ortamda [boş görünür](teknik.md#arayüz-dosyaları).

Kod değişince yeni imaj ve aynı kodla yeni Export/Prepare gerekir.
Eski paketin kod SHA'sı korunur. Günlük açılış Start ile, gösterim
bakımı seçili kopyanın sabit Compose ve imajıyla yapılır.

```powershell
. .\scripts\teslim_ortak.ps1
$script:DeliveryRoot = (Get-Location).Path
$teslimSecim = Get-DeliverySelection
$teslimHazir = Read-DeliveryRecord $teslimSecim.current
```

Gösterim bakımı yalnız hazır Docker kopyasında çalışır. Native
Windows onayı aktarılmaz. `--evaluation` paketteki
`degerlendirme_…` klasörünün **adını** alır. Dış veya Windows
yolu reddedilir.

```powershell
Invoke-DeliveryCompose $teslimHazir @('run', '--rm', '--no-deps', '--pull', 'never', '-T', 'transfer', 'python', '-m', 'app.delivery', 'shadow-display', '--bundle', '/bundle', '--evaluation', '<DEGERLENDIRME_KLASOR_ADI>')
Invoke-DeliveryCompose $teslimHazir @('run', '--rm', '--no-deps', '--pull', 'never', '-T', 'transfer', 'python', '-m', 'app.delivery', 'shadow-display', '--bundle', '/bundle', '--disable')
```

Açılış; paket ve hazır kopya, veri/şema/rol/dosya uyumu, ön kayıtlı
model, 5 Ocak 2027 kesin görüntüsü, `met` sonucu ve bugünkü tarihi
doğrular. Erken açma veya tarih parametresi yoktur. Başarı JSON'u
`enabled` ve paket SHA'sını verir. Çıkış kodları teslim CLI'ıyla
aynıdır. Eğitim, yeni tahmin ve pickle yüklemesi yapılmaz. Rapor, model
ve resmî kayıtlar korunur.

Hazırlık kaydındaki `display_enabled: false` ilk durumu bildirir.
Güncel onay Linux kopyasında mutlak rapor yoluna bağlanan
`gosterim_onayi.json` dosyasıdır. `check` yalnız bu dosya ile
`gosterim_onayi.lock` dosyasını ayrı kontrol dosyası sayar. Kapalı
veya açık onayın model, aile, tarih ve paket raporu bağı doğrulanır.
Fazladan dosya, bozuk/yabancı onay ve sembolik bağlantı reddedilir.

API onayı istek sırasında okur. Değişiklik servis başlatmayı veya model
yüklemeyi gerektirmez. Gerçek olasılık yalnız İstanbul takviminde
dünün uygun kaydından gelir. Tahmin hatasında fiyat/grafik sürer. Yeni
teslim kopyası kapalı başlar.
[Servis ve gösterim kabulü](arsiv/teknik_2026-11-23.md#docker-servis-bağlantısı-ve-gösterim-bakımı)
· [Docker geliştirme geçmişi](gecmis.md#aşama-9-docker-teslim-yazılımı-ve-yerel-kabul)
