# İş 8 · Teknik ekip için Docker demosu

Bir telefonun fiyatının düştüğünü hangi kayıtlarla gösterebiliriz? Gelecekteki bir düşüşün olasılığını yayımlamak için hangi ek kanıt gerekir? Sunumu, önceden hazırlanmış Docker teslim kopyasında yapın. Örnek telefonu ve veri tarihini o gün kullanacağınız paketten seçin.

## Sunumdan önceki beş dakika

- [ ] **0–1 dk · Paketi tanıyın.** Proje klasöründe aşağıdaki `Status` komutunu çalıştırın. Seçili paketi, veri aktarım saatini (UTC) ve `db`, `api`, `ui` durumlarını kontrol edin. İlk kurulum ve paket hazırlığı provada tamamlanmış olmalı. [İlk hazırlık](teslim.md#i̇lk-kez-başka-bilgisayara-kurma)

  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\teslim.ps1 -Action Status
  ```

- [ ] **1–2 dk · Ekranı açın.** Servisler kapalıysa aşağıdaki komutu kullanın. **Uygulama hazır** mesajından sonra tarayıcıda `http://127.0.0.1:8503` açılır. Servisler zaten hazırsa doğrudan bu adrese gidin.

  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\teslim.ps1 -Action Start -Open
  ```

- [ ] **2–3 dk · Tarihi ve telefonu seçin.** Üst banttaki **Veri aktarımı** saatini İstanbul saatine göre okuyun. `Status` ile aynı anı göstermeli. Kendi fiyat geçmişi bulunan bir telefon ve karşılaştırma için ikinci bir telefon seçin. İlk telefonda Cimri geçmişi ve kısmi kapsam noktası olup olmadığına bakın.
- [ ] **3–4 dk · Kanıtları yerelde açın.** Prova sırasında hazırladığınız model kartını (`report.md` ve yanındaki `coefficients.svg`), tarihli güvenilirlik SVG’sini ve sunacağınız commit’in CI çalışmasından indirdiğiniz **docker-kabul-raporu** içindeki `report.json` dosyasını hazır tutun. Grafik başlığındaki kaynağı ve dönemi okuyun. [Model kartını hazırlama](teknik.md#haftalık-sağlık-raporlarını-okuma) · [Güvenilirlik grafiğini hazırlama](ml_teknik.md#güvenilirlik-grafiği-python--m-appml-reliability-chart)
- [ ] **4–5 dk · Çevrimdışı B planını deneyin.** İnternet yoksa hazırlanmış kopyayı aynı yerel adresten açın. Docker veya 8503 erişimi de çalışmazsa, provada aynı paketten kaydettiğiniz aktarım bandı, ürün grafikleri ve Sistem Durumu görüntülerine geçin. Kayıt tarihini söyleyip model kartı, SVG ve CI raporunu yerelden gösterin. [İlk kurulum ve çevrimdışı kabul sınırı](teslim.md#kabulün-kapsamı)

## Canlı demo · 15 dakika, altı sahne

| Süre | Ekranda yapılacak işlem | Teknik ekibe anlatılacak nokta |
|---|---|---|
| **00:00–02:00** | **1. Teslim kopyası.** Tarayıcıdaki aktarım tarihini okuyun. Mimari şemada bir teklifin katalogdan PostgreSQL’e, oradan paketle Docker’a ve ekrana gelişini izleyin. | “Bu paket şu tarihteki kayıtları gösteriyor.” Windows görevleri veri toplar. Teslim ekranı ayrı veritabanını salt okunur API üzerinden okur. **Yenile** kayıtları tekrar okur. [Mimari şema](mimari.md#2-uçtan-uca-veri-akışı) |
| **02:00–05:00** | **2. Genel Bakış & Fırsatlar → Karşılaştırma.** **En çok düşenler** bölümünden bir telefonu işaret edin. Liste boşsa katalog tarayıcıdan seçin. **Karşılaştırma** görünümünde iki telefonu önce **TL Fiyat**, sonra **Normalize (Baz = 100)** ile gösterin. | TL görünümü fiyat düzeyini gösterir. Baz 100 görünümü her telefonu seçilen aralıktaki kendi ilk fiyatından başlatır. Böylece farklı fiyat düzeylerindeki iki telefonun değişimi okunabilir. [Karşılaştırma grafiği](../app/ui/presentation.py) |
| **05:00–08:00** | **3. Telefon Detayı.** İlk telefonu seçin. **Güncel sonuç** altında kontrol saatini ve cevap veren sayfa sayısını okuyun. **Kendi fiyat geçmişimiz** üzerinde bir noktaya gelin. Varsa elması gösterin, ardından **Cimri geçmişi · ayrı kaynak** grafiğine inin. | Elmas, turun planlanan sayfalarının bir kısmından fiyat veya stok cevabı alındığını ve bir fiyat bulunduğunu gösterir. Çizgi o noktada kesilir. Elmas yoksa mevcut noktanın kapsamını okuyun. Cimri, ayrı kaynaktan bir defa alınan günlük seridir. Seçili telefonda yoksa ekrandaki eksik geçmiş mesajını gösterin. [Grafik işaretleri ve boşluklar](teknik.md#grafikler-ve-yenileme) |
| **08:00–10:00** | **4. İndirim olasılığı.** Aynı telefonun tahmin kartına dönün. 5 Ocak 2027 öncesinde kapalı kartın gerekçesini okuyun. Daha sonraki sunumda önce kesin raporun sonucunu ve bu paketin gösterim onayını kontrol edin. | Model başlangıç akşamında izlenen sayfalarda, sonraki yedi günde en az %5 düşüşü hedefler. Yüzde ancak kesin değerlendirme koşulları karşılanmış, paket ayrıca onaylanmış ve o telefonun uygun kaydı varsa görünür. Açık örnekte başlangıç fiyatını ve tarih aralığını birlikte okuyun. Diğer durumlarda kartın verdiği gerekçeyi aktarın. [Gösterim kararı](adr/0005-golge-mod-ve-bes-ocak-gosterim-kapisi.md) |
| **10:00–13:00** | **5. Model kartı ve güvenilirlik.** Yerel model kartında `missing_ratio_30d` satırını, ardından tarihli SVG’de bir dolu noktayı ve altındaki çubuğu gösterin. | Katsayı, diğer girdiler sabitken eksik fiyatlı günlerin payı arttığında modelin skorunun hangi yöne değiştiğini anlatır. Grafikte yatay eksen grubun ortalama tahmini, dikey eksen gerçekleşen düşüş oranıdır. Nokta köşegenin üstündeyse model o grupta düşüşü az tahmin etmiştir. Çubuk örnek sayısını, boş halka düşük desteği gösterir. [Grafiği okuma](ml_teknik.md#güvenilirlik-grafiği-python--m-appml-reliability-chart) |
| **13:00–15:00** | **6. Sistem Durumu ve teslim kanıtı.** **Yerel API** durumunu, son turların hata sayısını, paket kimliğini ve aktarım tarihini gösterin. Yerel CI raporunda `status: passed`, `synthetic: true` ve `checks` içindeki ikinci pakete geçiş ve geri alma kaydını bulun. | API sağlığı o anki servis durumudur. Tur tablosu pakete alınan geçmişi gösterir. İlk paketten ikinciye başarıyla geçildikten sonra **Rollback** önceki hazırlanmış paketi seçer. Bunu CI’daki iki yapay paket üzerinden anlatın. İkinci fiziksel bilgisayarda ilk kurulum ve ağsız açılış henüz denenmedi. [Paket geçişi](teslim.md#yeni-veriyi-aktarma) · [CI raporunu üreten kabul](../tools/docker_check.py) |

## Teknik jüri için kısa cevap kartları

| Soru | Kısa cevap ve kanıt |
|---|---|
| Yeni ve ucuz bir sayfa kataloğa eklenirse indirim görünür mü? | İki turdaki **cevap veren sayfa kümeleri** eşleştiğinde fiyat farkı hesaplanır. Yeni sayfa bu kümeyi değiştirirse o geçişte fark gösterilmez. [Karşılaştırılabilirlik kuralı](teknik.md#karşılaştırılabilirlik-product_run_prices) |
| En ucuz fiyat hangi teklifleri kapsıyor? | Doğrulanmış model ve kapasiteye bağlı, izlenen sayfalarda o turda okunan uygun teklifleri kapsar. Keşif bazı arama sonuçlarında kısmi kalabilir. [Katalog kabul kararı](adr/0003-katalog-kimlik-ve-otomatik-guvenli-kabul.md) |
| Cimri geçmişi varken neden kendi ölçümünüzü de tutuyorsunuz? | Cimri geçmişi daha uzun bir eğitim ve saklı test serisi sağlar. Kendi turlarımızda hangi sayfanın cevap verdiğini biliyoruz. Başlangıçtaki sayfa kümesini sabitleyerek kendi verimizdeki düşüşü ölçebiliyoruz. [Hedef ve kaynak seçimi](adr/0004-ml-y-sabit-kapsam-ve-cimri-ayrimi.md) |
| Model saklı testte ölçüldüyse kart neden kapalı? | Saklı test Cimri verisinde yapıldı. Kendi verimizde yeterli gün ve farklı düşüş dönemleri birikince, kaydedilen olasılıkları hem sabit oranlı tahminle hem gerçekleşen düşüşlerle karşılaştırıyoruz. Ara raporu tarihiyle sunun. Kesin karar, 5 Ocak 2027 görüntüsüyle verilir. [Tarihli sonuçlar](../README.md#model-ölçümleri) · [Kabul koşulları](../proje_plani.md#65-kontrol-planı) |
| İzleyici ekrandan kaynak veriyi değiştirebilir mi? | Tarayıcıya yalnız yerel arayüz portu açılır. UI, API üzerinden okur. API rolünün yazma yetkisi yoktur ve Docker kendi veritabanını kullanır. [API okuma rolü](adr/0002-ham-sql-ve-salt-okunur-api-rolu.md) · [Docker yalıtımı](adr/0006-docker-teslim-ag-yalitimi-ve-secrets.md) |
| Yeni paket çalışmazsa neye dayanarak geri dönersiniz? | Hazırlık, paket bütünlüğünü denetler. Çalışan kopyadan geçişte yeni açılış başarısızsa sistem önceki kopyayı yeniden açmayı dener. Başarılı geçişten sonra isteğe bağlı geri dönüş için önceki paket, imaj ve kalıcı alanlar korunur. [Teslim adımları ve kabul kapsamı](teslim.md) |
