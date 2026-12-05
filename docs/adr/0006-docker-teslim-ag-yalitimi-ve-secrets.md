# ADR-0006: Docker Tesliminde Ağ Paylaşımı (`service:api`), Compose Secrets ve Kopya Yalıtımı

- **Durum:** Kabul edildi ve uygulanıyor
- **Tarih:** 2026-11-09 (sertleştirme ve upgrade/rollback CI kabulü: 2026-12-01)
- **Güncelleme (2026-12-04):** `ui` servisi artık Streamlit değil web ağ
  geçididir; aynı ağ paylaşımı ve sabit `http://127.0.0.1:8000` hedefi
  korunur ([ADR-0007](0007-modern-web-spa-ve-gateway-mimarisi.md)).
- **İlgili Belgeler:** [Mimari Özeti](../mimari.md) · [Docker Teknik Rehberi](../docker_teknik.md) · [Teslim Rehberi](../teslim.md) · [Proje Planı](../../proje_plani.md#docker-ve-teslim-hedefi-92)

## Bağlam

Projenin canlı toplama, zamanlanmış görevler ve canlı PostgreSQL veritabanı
(`fiyat_takip`) kaynak Windows bilgisayarında çalışır. Teknik ekip sunumu ve
teslim için uygulamanın **canlı veritabanına, canlı parolalara (`pgpass.conf`)
ve dış internete dokunmadan**, tekrarlanabilir bir Docker yığını içinde açılması
gerekir. Aynı zamanda `app/ui/api_client.py` güvenlik sözleşmesi gereği yalnız
sabit `http://127.0.0.1:8000` adresine istek atar.

## Karar

1. **Ayrı paket ve kopya yalıtımı:** Canlı veritabanından `Export` ile alınan
   veri, dondurulmuş model ve gölge kayıtları SHA-256 manifestiyle paketlenir.
   `Prepare`, bu paketi ayrı bir Docker PostgreSQL hacmine yükler; canlı
   veritabanına yazma yasağı ve canlı `pgpass.conf` taşıma yasağı değişmez.
2. **Ağ paylaşımı (`network_mode: service:api`):** `ui` konteyneri `api`
   konteynerinin ağ alanını paylaşır. Böylece UI kodu hiç değiştirilmeden sabit
   `http://127.0.0.1:8000` sözleşmesini korur; dışarıya yalnız
   `127.0.0.1:8503 → 8501` portu açılır (`db` ve `api` dış porta kapalıdır).
3. **Kopyaya özel Compose `secrets` ve `0600` `PGPASSFILE`:** Teslim kopyasının
   yönetici ve API parolaları ilk hazırlıkta rastgele üretilip Git ve imaj
   dışında yerel gizli dosyalarda tutulur, yalnız ilgili servise Compose
   `secrets` ile bağlanır. API başlangıçta `0600` izinli geçici `PGPASSFILE`
   oluşturur; parolalar ortam değişkenine, komut çıktısına, bağlantı adresine
   veya manifeste yazılmaz.
4. **Sertleştirilmiş konteyner ve geri alma (`Rollback`):** İmaj tabanları
   SHA-256 ile sabittir; servisler `10001:10001`, salt okunur kök dosya sistemi,
   `noexec,nosuid,nodev` `/tmp`, `cap_drop: [ALL]`, `no-new-privileges:true`,
   `init: true`, `mem_limit` ve `pids_limit` ile çalışır. `scripts/teslim.ps1`
   tek girişiyle `Start`, `Stop`, `Status`, `Prepare` ve önceki pakete
   `Rollback` yönetilir; bu akış her CI çalışmasında yapay veriyle
   (`tools/docker_check.py`) doğrulanır.

## Değerlendirilen Alternatifler

- **`API_BASE_URL=http://api:8000` ile servis adına bağlanmak:** `api_client.py`
  içindeki sabit `127.0.0.1:8000` SSRF koruma sözleşmesini gevşetir ve iki
  farklı çalışma modu yaratırdı; `network_mode: service:api` ile aynı sözleşme
  sıfır istisna ile korundu.
- **Parolaları `.env` veya `environment:` ile vermek:** `docker inspect` ve
  süreç ortamında düz metin parola sızması riski doğurur; Compose `secrets` +
  `PGPASSFILE` seçildi.
- **Canlı PostgreSQL veritabanını Docker API'sine doğrudan bağlamak:** Teslim
  ortamında canlı veritabanını risk altına sokar ve taşınabilirliği bozar;
  elendi.

## Sonuçlar ve Kanıtlar

- **Artılar:** Teslim kopyası tamamen salt okunur, yalıtılmış ve parmak iziyle
  doğrulanabilirdir; paket geçişi ve geri alma GitHub Actions CI'da gerçek
  konteynerlerle her gönderimde sınanır.
- **Bedeller:** `api` yeniden oluşturulduğunda ağ alanını paylaşan `ui`
  konteynerinin de birlikte yeniden başlatılması gerekir (`teslim.ps1` bunu
  yönetir). İkinci fiziksel bilgisayarda ilk kurulum ve ağsız kullanım
  doğrulanmamış teslim sınırıdır.
