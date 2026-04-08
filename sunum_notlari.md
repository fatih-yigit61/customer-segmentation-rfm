# Sunum Notları — Adım Adım Tartışmalar ve Q&A

Bu dosya her adımın açıklamasını, tartışılan soruları ve cevaplarını içerir.
Sunum metni ve slayt hazırlığında kullanılacaktır.

---

## ADIM 1: Veri Yükleme ve OLTP Veritabanı Tasarımı (NB01)

### Ne Yapıldı
- Ham Excel dosyası (8 sütun, ~1M satır) → 5 ilişkisel tablo (3NF)
- SQLite OLTP veritabanı oluşturuldu (90 MB)
- batch_insert() ile 5000'lik gruplar halinde veri yüklendi

### Tablo Yapısı
- Countries (country_id PK, country_name)
- Customers (customer_id PK, country_id FK)
- Products (stock_code PK, description, unit_price)
- Invoices (invoice_no PK, customer_id FK, invoice_date, is_cancelled)
- InvoiceItems (item_id PK, invoice_no FK, stock_code FK, quantity, unit_price, total_price)

### Tartışılan Sorular ve Cevapları

**S: Ham veri seti hangi yapıdaydı?**
C: Düz bir Excel tablosu — 8 sütun (Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country). Her satır bir fatura kalemi. Aynı müşteri, aynı fatura numarası, aynı ülke adı binlerce kez tekrarlanıyor. Bu denormalize (düz) yapı redundancy yaratıyor.

**S: 8 sütunluk bir tablodan nasıl 5 tablo elde ettik?**
C: Normalizasyon kurallarını (1NF → 2NF → 3NF) uygulayarak:
- 1NF: Her hücrede tek değer → Ham veri zaten sağlıyor
- 2NF: Kısmi bağımlılıkları kaldır → Description sadece StockCode'a bağlı, fatura ile ilgisi yok → Products tablosu ayrıldı
- 3NF: Geçişli bağımlılıkları kaldır → Country sadece Customer ID'ye bağlı → Countries ve Customers ayrıldı

**S: Neden özellikle bu 5 tablo? Kararı nasıl verdik?**
C: Fonksiyonel bağımlılık analizi ile:
- Country → country_name (ülke kendi başına bir varlık) → Countries
- Customer ID → Country (müşteri-ülke ilişkisi) → Customers
- StockCode → Description, unit_price (ürün kendi başına bir varlık) → Products
- Invoice → Customer ID, InvoiceDate, is_cancelled (fatura başlık bilgileri) → Invoices
- (Invoice, StockCode) → Quantity, Price (fatura kalemi, çoklu bağımlılık) → InvoiceItems

**S: Invoices tablosuna ürün FK'sı koymak mantıklı olmaz mı?**
C: Hayır, çünkü bir faturada BİRDEN ÇOK ürün var. Eğer Invoices'a stock_code koysak, her ürün için fatura satırını tekrarlamamız gerekirdi → bu 2NF'yi ihlal eder. Çözüm: Fatura başlığı (Invoices) ve fatura kalemleri (InvoiceItems) ayrı tutulur. InvoiceItems hem invoice_no FK hem stock_code FK taşır — bu "köprü tablo" mantığıdır.

**S: Neden SQLite tercih ettik?**
C: 
- Taşınabilirlik: Tek .db dosyası, GitHub'a atılabilir, kurulum gerektirmez
- Python ile entegre: import sqlite3 yeterli, ek kurulum yok
- Veri ölçeğine uygun: ~1M satır için SQL Server overkill
- SQL bilgisi transferable: JOIN, INDEX, VIEW her DBMS'de aynı
