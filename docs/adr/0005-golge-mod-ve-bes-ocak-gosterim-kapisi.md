# ADR-0005: Gölge Mod, Dondurulmuş `R2 + Platt` ve 5 Ocak 2027 Gösterim Kapısı

- **Durum:** Kabul edildi ve uygulanıyor (5 Ocak 2027 kesin değerlendirmesine kadar dondurulmuş)
- **Tarih:** 2026-10-28 (gösterim kapısı), 2026-11-03 (dondurma ve saklı test), 2026-11-04 (gölge mod kuralları)
- **İlgili Belgeler:** [Mimari Özeti](../mimari.md) · [ML Teknik Rehberi](../ml_teknik.md#model-dondurma-ve-saklı-test-python--m-appml-freeze-final-test) · [Proje Planı](../../proje_plani.md#65-kontrol-planı)

## Bağlam

İndirim tahmini dengesiz bir sınıflandırma problemidir (olumlu oran ~%10–15)
ve ardışık günlerin 7 günlük gelecek pencereleri 6 gün örtüşür. Rastgele bölme
veya tek dönemli test sonuçları yanıltıcı biçimde yüksek skor üretir. Ayrıca
sonuç görüldükten sonra model, eşik veya özellik değiştirmek değerlendirmeyi
anlamsız kılar ve kullanıcıya güvenilmez bir olasılık gösterme riski doğurur.

## Karar

1. **Basit referans önceliği ve dondurma:** Model seçiminde `R0` (sabit oran),
   `R1` (basit kural), `R2` (lojistik regresyon + Platt) ve LightGBM ileri
   yürüyen 4 katta yarıştırıldı. 3 Kasım Cimri doğrulamasında LightGBM'in AP
   farkı %95 tarih bloklu bootstrap alt sınırı pozitif çıkmadığı için ön
   kayıtlı kural gereği **`R2 + Platt`** seçilip 4 Kasım'da donduruldu.
2. **Tek açılışlı saklı test ve parmak izi:** Dondurulan model `pickle` +
   SHA-256 manifest + birebir kütüphane sürümü (`numpy==2.5.3`,
   `scikit-learn==1.9.1`, `lightgbm==4.7.0`) doğrulamasıyla korunur. Cimri
   saklı testi (3 Eylül–25 Ekim) 4 Kasım'da tek kez açıldı (`AP 0,3931`,
   `Brier skill 0,0977`); bir daha seçim veya ayar için kullanılmaz.
3. **Değişmez gölge kayıtları:** Günlük 11:00 görevi dondurulan modeli yeniden
   kalibrasyon olmadan dünün 22:00 fiyatı için çalıştırır ve sonuçları
   `data/ml/golge/` altında manifestli, değişmez dosyalara yazar; gerçek
   olasılık arayüzde **kapalı** tutulur.
4. **Ön kayıtlı 5 Ocak 2027 gösterim kapısı:** Ekranda gerçek olasılık
   gösterimi yalnız 5 Ocak 2027'de alınan tek kesin görüntüde şu koşulların
   tamamı sağlanırsa açılabilir:
   - En az 60 takvim günü (Kasım'ın tamamı + Kasım dışı ≥ 14 etiketli gün),
   - En az 30 farklı olumlu pencere kümesi,
   - `Brier skill > 0` (`R0` = Cimri eğitim oranına göre),
   - Ortalama kalibrasyon sapması `≤ 0,05` ve `≥ 20` kayıtlı her kovada `≤ 0,15`.
5. **Üç durumlu karar:** Veri desteği yetersizse `Değerlendirilemedi`, yeterli
   destekte koşul sağlanmazsa `Karşılanmadı`, hepsi sağlanırsa `Karşılandı`.
   Ara raporlar yalnız bilgi verir; modeli, eşikleri veya tarihi değiştirmez.

## Değerlendirilen Alternatifler

- **LightGBM'i doğrudan seçmek:** Ön kayıtlı doğrulama eşiği sağlanmadığı hâlde
  daha karmaşık modeli seçmek aşırı uyum riskini artırır ve bilimsel disiplinle
  çelişir; elendi.
- **Cimri saklı testi geçtiği için olasılığı hemen ekranda göstermek:** Cimri
  ile kendi toplama verimiz farklı kaynak ve ölçüm tanımına sahiptir; kendi
  verimizde kalibrasyon doğrulanmadan kullanıcıya sayı göstermek yanıltıcıdır;
  elendi.
- **Gölge modda kendi verimizle yeniden kalibrasyon yapmak:** Mevcut takvimde
  60 günlük değerlendirme penceresini kısaltırdı; 4 Kasım kararıyla kapatıldı.

## Sonuçlar ve Kanıtlar

- **Artılar:** Değerlendirme süreci veri sızıntısına ve sonradan eşik
  uydurmaya (p-hacking) karşı korunur; tahmin kartı kapalıyken bile neden
  kapalı olduğu şeffaf biçimde sunulur.
- **Bedeller:** Kullanıcı ekranda gerçek olasılığı en erken 5 Ocak 2027 kesin
  değerlendirmesinden sonra (ve yalnız kapı geçilirse) görebilir; tatil
  döneminde bilgisayarın açık kalması 60 gün desteği için kritiktir.
