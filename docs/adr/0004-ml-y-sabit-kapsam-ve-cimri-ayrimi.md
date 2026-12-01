# ADR-0004: ML'de `y_sabit` Sabit Kapsam Hedefi ve Cimri / Kendi Seri Ayrımı

- **Durum:** Kabul edildi ve uygulanıyor
- **Tarih:** 2026-09-30 (Cimri ayrımı), 2026-10-28 (`y_sabit` ve ortak girdiler)
- **İlgili Belgeler:** [Mimari Özeti](../mimari.md) · [ML Teknik Rehberi](../ml_teknik.md) · [Proje Planı](../../proje_plani.md#5-kararlar)

## Bağlam

Projenin kendi fiyat toplaması 28 Eylül 2026'da başladığı için model eğitimi
için bir yıllık geçmişe sahip değildir. Buna karşılık bir defalık alınan Cimri
geçmişi (`market_history`, 9 Ekim 2025–2 Kasım 2026) 1 yıllık seri sağlar;
ancak Cimri değeri bilinmeyen bir mağaza kümesinin günlük en düşüğüdür
(`minPrice`), bizim serimiz ise Trendyol ve Hepsiburada'da 10:00/22:00
turlarında ölçülen doğrulanmış sayfa kümesidir. Ayrıca haftalık keşif kataloğa
sürekli yeni sayfalar eklediğinden, mevcut sayfalardan daha ucuz yeni bir
sayfanın keşfedilmesi gerçek bir indirim olmadığı hâlde ürün minimumunu
düşürebilir.

## Karar

1. **İki seri asla birleştirilmez:** Cimri geçmişi ayrı `market_history`
   tablosunda, kendi ölçümlerimiz `listing_checks` tablosunda tutulur. Arayüz
   de iki grafiği ayrı gösterir.
2. **Eğitim vs dış değerlendirme ayrımı:** İlk model yalnızca Cimri verisinde,
   iki kaynakta da hesaplanabilen ortak girdilerle eğitilir ve seçilir; kaynak
   kimliği girdi olmaz. Kendi verimiz yalnızca dış değerlendirme (gölge mod)
   için kullanılır.
3. **Birincil hedef `y_sabit`:** Kendi verimizde 7 günlük gelecek minimumu
   (`100 × gelecek_minimum ≤ 95 × başlangıç`) **yalnız başlangıç akşamında
   (22:00) zaten takip edilen sayfalar** üzerinden hesaplanır. Sonradan
   keşfedilen bir sayfa satırı bozmaz ve sahte indirim etiketi üretmez. Tüm
   izlenen sayfalardan hesaplanan `y_izlenen` yalnızca ikincil rapordur.
4. **Gözlem uygunluğu ve kapsam dürüstlüğü:** Başlangıç 22:00 turunda ürünün
   planlanan tüm sayfaları cevap vermiş olmalıdır; gelecek 7 günün en az 6'sında
   başlangıç sayfalarından planlananların tamamı cevap vermişse gün gözlenmiş
   sayılır, aksi hâlde etiket `NULL` olur.

## Değerlendirilen Alternatifler

- **Cimri ile kendi serimizi tek zaman serisinde birleştirmek:** Ölçüm
  tanımları ve mağaza kümeleri farklı olduğu için geçiş noktasında yapay fiyat
  sıçraması ve veri sızıntısı üretir; elendi.
- **Tüm izlenen sayfalarla (`y_izlenen`) birincil etiket üretmek:** 28 Ekim
  ölçümünde haftalık keşif 43 yeni sayfa ekleyerek 60 ürünün 21'ini etkilemişti;
  yeni eklenen ucuz sayfanın gerçek indirim gibi etiketlenmesi modeli ve
  değerlendirmeyi yanıltır; elendi.
- **Kendi verimiz 1 yıla ulaşana kadar ML'i hiç kurmamak:** Staj süresi içinde
  uçtan uca ML boru hattının, zaman bölmesinin ve gölge değerlendirmenin
  kurulmasını engellerdi; elendi.

## Sonuçlar ve Kanıtlar

- **Artılar:** Etiketler katalog genişlemesinden kaynaklanan sahte düşüşlerden
  arınır; modelin farklı ölçüm tanımına sahip kendi verimize genellenebilirliği
  dürüst biçimde ölçülür.
- **Bedeller:** İki kaynak arasında özellik dağılımı farkı (ör. kendi verimizde
  eksik gün oranı) oluşabilir; bu nedenle 4 Kasım kararıyla gölge raporunda
  açıklama amaçlı `missing_ratio_30d` kırılımı izlenir ve Cimri başarısı tek
  başına gösterim onayı sayılmaz.
