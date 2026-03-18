-- ============================================================
-- Dosya  : create_indexes.sql
-- Amac   : OLTP veritabanina performans indexleri ekle
-- Hedef  : ecommerce_oltp.db
-- NOT    : Bu dosya veri yukleme TAMAMLANDIKTAN SONRA calistirilmali
--          (Yukleme sirasinda index her INSERT'ta guncellenerek yavaslatir)
-- ============================================================

-- ─────────────────────────────────────────────────────────────
-- InvoiceItems tablosu indexleri
-- En sik JOIN ve WHERE koşullarinda kullanilan sutunlar
-- ─────────────────────────────────────────────────────────────

-- Fatura bazli arama (JOIN Invoices icin)
CREATE INDEX IF NOT EXISTS idx_items_invoice
    ON InvoiceItems(invoice_no);

-- Urun bazli arama (JOIN Products icin)
CREATE INDEX IF NOT EXISTS idx_items_stock
    ON InvoiceItems(stock_code);

-- Toplam fiyat filtreleme (gelir sorguları icin)
CREATE INDEX IF NOT EXISTS idx_items_total_price
    ON InvoiceItems(total_price);

-- Composite index: fatura + urun birlikte arandiginda
CREATE INDEX IF NOT EXISTS idx_items_invoice_stock
    ON InvoiceItems(invoice_no, stock_code);

-- ─────────────────────────────────────────────────────────────
-- Invoices tablosu indexleri
-- ─────────────────────────────────────────────────────────────

-- Musteri bazli arama (RFM ve musteri sorgulari icin kritik)
CREATE INDEX IF NOT EXISTS idx_invoices_customer
    ON Invoices(customer_id);

-- Tarih bazli arama (zaman serisi sorgulari icin)
CREATE INDEX IF NOT EXISTS idx_invoices_date
    ON Invoices(invoice_date);

-- Iptal filtresi (WHERE is_cancelled = 0 cok kullaniliyor)
CREATE INDEX IF NOT EXISTS idx_invoices_cancelled
    ON Invoices(is_cancelled);

-- Composite: musteri + tarih birlikte (RFM Recency icin)
CREATE INDEX IF NOT EXISTS idx_invoices_customer_date
    ON Invoices(customer_id, invoice_date);

-- ─────────────────────────────────────────────────────────────
-- Customers tablosu indexleri
-- ─────────────────────────────────────────────────────────────

-- Ulke bazli arama
CREATE INDEX IF NOT EXISTS idx_customers_country
    ON Customers(country_id);

-- ─────────────────────────────────────────────────────────────
-- Countries tablosu indexleri
-- ─────────────────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_countries_name
    ON Countries(country_name);
