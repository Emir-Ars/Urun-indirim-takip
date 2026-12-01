# ADR-0002: ORM Yerine Ham SQL, Değişmez Migration ve Salt Okunur API Rolü

- **Durum:** Kabul edildi ve uygulanıyor
- **Tarih:** 2026-09-28 (API rolü: 2026-10-09; birleşik hazırlık sorgusu: 2026-12-01)
- **İlgili Belgeler:** [Mimari Özeti](../mimari.md) · [Teknik Rehber](../teknik.md) · [Proje Planı](../../proje_plani.md#5-kararlar)

## Bağlam

Fiyat geçmişi ve tur sonuçları projenin birincil doğruluğudur: aynı ürün-tur-sayfa
üçlüsünün tekrarlanması, negatif/sıfır fiyat, yanlış durum-fiyat eşleşmesi veya
API katmanından yanlışlıkla veri yazılması sessiz veri bozulmasına yol açar.
Ayrıca zaman serisi özetleri (`GET /api/v1/products/summary`, önceki
karşılaştırılabilir tur, 30 günlük dip/zirve) pencere fonksiyonları ve kısmi
kapsam eşleştirme mantığı gerektirir.

## Karar

1. Veritabanı erişimi **ORM olmadan**, PostgreSQL 17 + `psycopg` 3 ve açık ham
   SQL ile (`app/database/`) yapılır.
2. Şema evrimi numaralı SQL dosyalarıyla (`001_initial.sql` .. `005_*.sql`)
   yönetilir; **uygulanmış bir migration dosyası tek bayt bile değiştirilmez**.
   Veri kuralları `CHECK` kısıtları ve kısmi benzersizlik indeksleriyle
   veritabanı düzeyinde zorlanır.
3. API ve ML okuma yolları yalnız `SELECT` yetkili ayrı bir PostgreSQL rolü
   (`fiyat_takip_api`, `API_DATABASE_URL`) kullanır. Arayüz veritabanına
   doğrudan bağlanmaz.
4. API her istekte `default_transaction_read_only=on` bağlantısı üzerinde
   rolün yazma/oluşturma/süper kullanıcı yetkisi olmadığını ve beklenen 8
   tablo/görünümün hazır olduğunu tek gidiş-gelişte doğrular (`validate_readiness`);
   sorgular `REPEATABLE READ READ ONLY` ve `statement_timeout = 5s` (ML okuma
   yolunda `60s`) içinde çalışır.

## Değerlendirilen Alternatifler

- **SQLAlchemy / Django ORM:** Küçük ve iyi tanımlı bir şemada fazladan
  soyutlama katmanı getirir, pencere fonksiyonlu karşılaştırma sorgularını
  gizler ve PostgreSQL'e özgü `CHECK`/kısmi indeks kurallarını ikinci bir
  model tanımına kopyalar; elendi.
- **Tek veritabanı kullanıcısı (hem yazma hem API):** API tarafındaki bir hata
  veya enjeksiyon durumunda canlı fiyat geçmişini değiştirme riski doğurur;
  elendi.
- **Uygulama açılışında tek seferlik yetki kontrolü:** Sonradan rol yetkisi
  değiştirilirse API çalışmaya devam ederdi. 22 Ekim kararıyla her istekte
  denetim korundu; Adım 2.1'de sorgu sayısı ~21'den 4'e indirilerek maliyet
  düşürüldü.

## Sonuçlar ve Kanıtlar

- **Artılar:** Şema kuralları ve salt okunur sınır veritabanı motoru tarafından
  garanti edilir; SQL sorguları doğrudan okunup test edilebilir.
  `tests/test_database.py`, `tests/test_database_read.py` ve `tests/test_api.py`
  iki ayrı `_test` rolüyle bu sınırı her CI çalışmasında sınar.
- **Bedeller:** Şema değişikliği yeni numaralı migration dosyası, `SCHEMA_SHA256`
  güncellemesi ve canlı veritabanında elle `migrate` çalıştırılmasını gerektirir.
