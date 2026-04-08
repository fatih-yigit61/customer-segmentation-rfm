-- ============================================================
-- Dosya  : sqlserver_oltp_schema.sql
-- Amac   : SSMS icin OLTP sema (SQL Server uyumlu)
-- Hedef  : ECommerceOLTP veritabani
-- Not    : SSMS'de Database Diagram ile ER sema goruntulenebilir
-- ============================================================

-- Veritabani olustur
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'ECommerceOLTP')
    CREATE DATABASE ECommerceOLTP;
GO

USE ECommerceOLTP;
GO

-- Mevcut tablolari temizle (FK bagimliligi nedeniyle ters sirada)
IF OBJECT_ID('dbo.InvoiceItems', 'U') IS NOT NULL DROP TABLE dbo.InvoiceItems;
IF OBJECT_ID('dbo.Invoices',     'U') IS NOT NULL DROP TABLE dbo.Invoices;
IF OBJECT_ID('dbo.Customers',    'U') IS NOT NULL DROP TABLE dbo.Customers;
IF OBJECT_ID('dbo.Products',     'U') IS NOT NULL DROP TABLE dbo.Products;
IF OBJECT_ID('dbo.Countries',    'U') IS NOT NULL DROP TABLE dbo.Countries;
GO

-- ------------------------------------------------------------
-- 1. Countries
--    Ulke bilgisini Customers'tan ayirarak 3NF saglanir
-- ------------------------------------------------------------
CREATE TABLE dbo.Countries (
    country_id   INT IDENTITY(1,1) PRIMARY KEY,
    country_name NVARCHAR(100) NOT NULL UNIQUE
);

-- ------------------------------------------------------------
-- 2. Customers
--    Her benzersiz Customer ID icin bir kayit
-- ------------------------------------------------------------
CREATE TABLE dbo.Customers (
    customer_id INT PRIMARY KEY,
    country_id  INT NOT NULL,
    CONSTRAINT FK_Customers_Countries
        FOREIGN KEY (country_id) REFERENCES dbo.Countries(country_id)
);

-- ------------------------------------------------------------
-- 3. Products
--    Urun katalogu: StockCode + aciklama + fiyat
-- ------------------------------------------------------------
CREATE TABLE dbo.Products (
    stock_code  NVARCHAR(50) PRIMARY KEY,
    description NVARCHAR(500),
    unit_price  DECIMAL(10,2)
);

-- ------------------------------------------------------------
-- 4. Invoices
--    Fatura baslik bilgileri; iptal faturalar is_cancelled=1
-- ------------------------------------------------------------
CREATE TABLE dbo.Invoices (
    invoice_no   NVARCHAR(20) PRIMARY KEY,
    customer_id  INT NOT NULL,
    invoice_date DATETIME NOT NULL,
    is_cancelled BIT NOT NULL DEFAULT 0,
    CONSTRAINT FK_Invoices_Customers
        FOREIGN KEY (customer_id) REFERENCES dbo.Customers(customer_id)
);

-- ------------------------------------------------------------
-- 5. InvoiceItems
--    Her faturanin kalem detaylari
--    total_price = quantity * unit_price
-- ------------------------------------------------------------
CREATE TABLE dbo.InvoiceItems (
    item_id     INT IDENTITY(1,1) PRIMARY KEY,
    invoice_no  NVARCHAR(20) NOT NULL,
    stock_code  NVARCHAR(50) NOT NULL,
    quantity    INT NOT NULL,
    unit_price  DECIMAL(10,2) NOT NULL,
    total_price DECIMAL(12,2) NOT NULL,
    CONSTRAINT FK_Items_Invoices
        FOREIGN KEY (invoice_no) REFERENCES dbo.Invoices(invoice_no),
    CONSTRAINT FK_Items_Products
        FOREIGN KEY (stock_code) REFERENCES dbo.Products(stock_code)
);
GO

-- ------------------------------------------------------------
-- Indexler (Sorgu optimizasyonu)
-- ------------------------------------------------------------
CREATE INDEX IX_Customers_Country   ON dbo.Customers(country_id);
CREATE INDEX IX_Invoices_Customer   ON dbo.Invoices(customer_id);
CREATE INDEX IX_Invoices_Date       ON dbo.Invoices(invoice_date);
CREATE INDEX IX_Invoices_Cancelled  ON dbo.Invoices(is_cancelled);
CREATE INDEX IX_Items_Invoice       ON dbo.InvoiceItems(invoice_no);
CREATE INDEX IX_Items_StockCode     ON dbo.InvoiceItems(stock_code);
CREATE INDEX IX_Items_Invoice_Stock ON dbo.InvoiceItems(invoice_no, stock_code);
GO

PRINT 'OLTP sema basariyla olusturuldu.';
GO
