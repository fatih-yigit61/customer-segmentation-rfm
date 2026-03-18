-- ============================================================
-- Dosya  : create_schema_oltp.sql
-- Amac   : E-ticaret OLTP veritabaninin normalize sema olusturulmasi
-- Tablolar: Countries, Customers, Products, Invoices, InvoiceItems
-- Normalizasyon: 1NF / 2NF / 3NF
-- Bagimlilik: Yok (ilk calistirilacak SQL)
-- ============================================================

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------
-- Mevcut tablolari temizle (idempotent calisma icin)
-- FK bagimliligi nedeniyle ters sirada DROP
-- ------------------------------------------------------------
DROP TABLE IF EXISTS InvoiceItems;
DROP TABLE IF EXISTS Invoices;
DROP TABLE IF EXISTS Customers;
DROP TABLE IF EXISTS Products;
DROP TABLE IF EXISTS Countries;

-- ------------------------------------------------------------
-- 1. Countries
--    Ulke bilgisini Customers'tan ayirarak 3NF saglanir
-- ------------------------------------------------------------
CREATE TABLE Countries (
    country_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    country_name TEXT    NOT NULL UNIQUE
);

-- ------------------------------------------------------------
-- 2. Customers
--    Her benzersiz Customer ID icin bir kayit
-- ------------------------------------------------------------
CREATE TABLE Customers (
    customer_id INTEGER PRIMARY KEY,
    country_id  INTEGER NOT NULL,
    FOREIGN KEY (country_id) REFERENCES Countries(country_id)
);

-- ------------------------------------------------------------
-- 3. Products
--    Urun katalogu: her StockCode icin aciklama ve fiyat
-- ------------------------------------------------------------
CREATE TABLE Products (
    stock_code  TEXT PRIMARY KEY,
    description TEXT,
    unit_price  REAL
);

-- ------------------------------------------------------------
-- 4. Invoices
--    Fatura baslik bilgileri; iptal faturalar is_cancelled=1
-- ------------------------------------------------------------
CREATE TABLE Invoices (
    invoice_no   TEXT    PRIMARY KEY,
    customer_id  INTEGER NOT NULL,
    invoice_date TEXT    NOT NULL,
    is_cancelled INTEGER NOT NULL DEFAULT 0,   -- 0: normal, 1: iptal (C prefix)
    FOREIGN KEY (customer_id) REFERENCES Customers(customer_id)
);

-- ------------------------------------------------------------
-- 5. InvoiceItems
--    Her faturanin kalem detaylari
--    total_price = quantity * unit_price (denormalize kolaylik)
-- ------------------------------------------------------------
CREATE TABLE InvoiceItems (
    item_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no  TEXT    NOT NULL,
    stock_code  TEXT    NOT NULL,
    quantity    INTEGER NOT NULL,
    unit_price  REAL    NOT NULL,
    total_price REAL    NOT NULL,
    FOREIGN KEY (invoice_no) REFERENCES Invoices(invoice_no),
    FOREIGN KEY (stock_code) REFERENCES Products(stock_code)
);

-- ------------------------------------------------------------
-- Metadata tablosu (veri yonetimi / DM onerisi)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS _metadata (
    table_name   TEXT NOT NULL,
    description  TEXT,
    source       TEXT,
    created_at   TEXT DEFAULT (datetime('now')),
    row_count    INTEGER,
    owner        TEXT DEFAULT 'project'
);

INSERT INTO _metadata (table_name, description, source) VALUES
    ('Countries',    'Benzersiz ulke listesi (3NF icin Countries tablosuna cikarildi)', 'UCI Online Retail II'),
    ('Customers',    'Benzersiz musteri kayitlari',                                      'UCI Online Retail II'),
    ('Products',     'Urun katalogu (StockCode + aciklama + fiyat)',                     'UCI Online Retail II'),
    ('Invoices',     'Fatura baslik bilgileri; is_cancelled ile iptal isaretlenir',       'UCI Online Retail II'),
    ('InvoiceItems', 'Fatura kalem detaylari (satir bazli islemler)',                    'UCI Online Retail II');
