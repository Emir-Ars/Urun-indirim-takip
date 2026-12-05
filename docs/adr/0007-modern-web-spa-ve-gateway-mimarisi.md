# ADR-0007: React Web Arayüzü ve Tek Kaynaklı Web Ağ Geçidi

- **Durum:** Kabul edildi ve uygulanıyor
- **Tarih:** 2026-12-02 (web planı, ETag ve CORS'suz geliştirme), 2026-12-03 (Node.js 26 ve araç sürümleri), 2026-12-04 (ağ geçidi ve Docker teslimine geçiş)
- **İlgili Belgeler:** [Mimari Özeti](../mimari.md) · [Web ağ geçidi](../teknik.md#web-ağ-geçidi) · [Docker Teknik Rehberi](../docker_teknik.md#docker-servis-bağlantısı-ve-gösterim-bakımı) · [Web planı](../modern_web_gelistirme_plani.md) · [Proje Planı kararları](../../proje_plani.md#5-kararlar)

## Bağlam

İlk ekran, yerel FastAPI'yi `app/ui/api_client.py` ile okuyan bir Streamlit
uygulamasıydı. Teknik ekip sunumunda arayüz ile API arasındaki sözleşmenin,
önbellek davranışının ve tarayıcı güvenliğinin açıkça gösterilebilmesi
istendi. Teslim bilgisayarında Node.js bulunmayacak; tarayıcı yalnız
`127.0.0.1` üzerindeki tek bir porta erişebilmeli; API'ye ek erişim yüzeyi
(CORS, yazma yöntemi) açılmamalı.

## Karar

1. **Ayrı web uygulaması (`web/`):** React 19 + TypeScript (strict) + Vite +
   Tailwind CSS + TanStack Query + Apache ECharts. Paketler tam sürümle
   `package-lock.json`'da sabittir; Node.js 26 zorunludur.
2. **Tip güvenli sözleşme:** API şeması `tools/export_openapi.py` ile
   `web/openapi.json`'a yazılır; TypeScript tipleri bu dosyadan üretilir.
   CI hem şemanın API'yle hem tiplerin şemayla aynı olduğunu denetler.
3. **Tek kaynaklı ağ geçidi (`app/web_gateway.py`):** Tarayıcı yalnız ağ
   geçidiyle konuşur. Ağ geçidi izinli API yollarını yalnız `GET` ile, HTTPX
   üzerinden sabit `http://127.0.0.1:8000`'e iletir (yönlendirme ve ortam
   proxy'si yok, zaman aşımı ve 8 MB sınırı var); geri kalan yollarda
   derlenmiş `web/dist` dosyalarını klasör dışına çıkma korumasıyla, sabit
   içerik türüyle ve CSP ile sunar. API'ye CORS eklenmez; geliştirmede aynı
   işi Vite `server.proxy` yapar.
4. **Önbellek:** Başarılı `/api/v1` cevapları zayıf ETag ve
   `Cache-Control: no-cache` alır; tarayıcı her seferinde tazeliği sorar,
   değişmeyen veri `304` ile gelir. Hata cevapları `no-store` kalır.
5. **Docker teslimi:** `ui` servisi ağ geçididir (konteyner içi 8501,
   bilgisayara yalnız `127.0.0.1:8503`). Web, imaj derlenirken ayrı Node
   aşamasında derlenir; son imajda yalnız `dist/` bulunur ve web kaynakları
   kod parmak izine girer. Streamlit kodu imajda kalır ama Docker'da
   çalışmaz; bu bilgisayarda yedek ekran olarak açılabilir.

## Değerlendirilen Alternatifler

- **Streamlit'te kalmak:** Ekran çalışıyordu, ancak API sözleşmesini tiplerle
  bağlamak, HTTP önbelleğini ve CSP'yi denetlemek mümkün değildi; sunumun
  teknik odağı zayıf kalırdı.
- **API'ye CORS ekleyip arayüzü ayrı porttan sunmak:** API'ye yeni bir ayar
  ve saldırı yüzeyi eklerdi; tarayıcı iki farklı kaynakla konuşurdu.
- **Docker'da Node tabanlı sunucu:** Teslim imajına Node.js ve
  `node_modules` taşırdı; derlenmiş statik dosyalar için gereksizdir.
- **Ayrı bir ters vekil sunucu (ör. nginx) imajı:** Yeni imaj, sürüm
  sabitleme ve yapılandırma dosyası gerektirirdi; izinli yol ve başlık
  kuralları Python testleriyle sınanamazdı.
- **Standart kütüphaneyle iletim:** Eşzamansız çalışmayı ve sahte taşıyıcıyla
  testi zorlaştırırdı; HTTPX istisnası aynı kısıtlarla ağ geçidine genişletildi.

## Sonuçlar ve Kanıtlar

- **Artılar:** Tarayıcı tek kaynakla konuşur; API değişikliği tiplerde ve CI'da
  görünür; `tests/test_web_gateway.py` hedef, yol, başlık ve sınırları,
  yapay Docker kabulü ağ geçidini gerçek konteynerde (CSP, `/assets`, uygulama
  içi yollar, API iletimi, ETag/304, kesintide 502/503) sınar; CI'daki
  `frontend` işi web testlerini, tip uyumunu ve derlemeyi her gönderimde çalıştırır.
- **Bedeller:** Sunum sonrasına kadar iki ekran (web ve yedek Streamlit)
  korunur. FastAPI'nin `/docs` sayfası CDN kullandığı için internetsiz ortamda
  boş görünür. Tarayıcıdaki çizim Docker kabulünde değil, web birim testleri
  ve elle tarayıcı denemesiyle doğrulanır.
