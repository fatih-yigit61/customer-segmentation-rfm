-- ============================================================
-- Dosya  : sqlserver_star_schema.sql
-- Amac   : SSMS icin OLAP Star Schema (SQL Server uyumlu)
-- Hedef  : ECommerceOLAP veritabani
-- Not    : SSMS'de Database Diagram ile Star Schema goruntulenebilir
-- ============================================================

IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'ECommerceOLAP')
    CREATE DATABASE ECommerceOLAP;
GO

USE ECommerceOLAP;
GO

-- Mevcut tablolari temizle (once Fact, sonra Dim)
IF OBJECT_ID('dbo.FactSales',    'U') IS NOT NULL DROP TABLE dbo.FactSales;
IF OBJECT_ID('dbo.DimCustomer',  'U') IS NOT NULL DROP TABLE dbo.DimCustomer;
IF OBJECT_ID('dbo.DimProduct',   'U') IS NOT NULL DROP TABLE dbo.DimProduct;
IF OBJECT_ID('dbo.DimDate',      'U') IS NOT NULL DROP TABLE dbo.DimDate;
GO

-- ------------------------------------------------------------
-- Dimension 1: DimDate (Tarih Boyutu)
-- ------------------------------------------------------------
CREATE TABLE dbo.DimDate (
    date_key    INT PRIMARY KEY,            -- YYYYMMDD formati
    full_date   DATE NOT NULL UNIQUE,
    [day]       INT NOT NULL,
    [month]     INT NOT NULL,
    [year]      INT NOT NULL,
    [quarter]   INT NOT NULL,
    day_of_week INT NOT NULL,               -- 0=Pazartesi, 6=Pazar
    day_name    NVARCHAR(20) NOT NULL,
    month_name  NVARCHAR(20) NOT NULL,
    is_weekend  BIT NOT NULL DEFAULT 0
);

-- ------------------------------------------------------------
-- Dimension 2: DimCustomer (Musteri Boyutu)
-- ------------------------------------------------------------
CREATE TABLE dbo.DimCustomer (
    customer_key INT IDENTITY(1,1) PRIMARY KEY,
    customer_id  INT NOT NULL UNIQUE,
    country_name NVARCHAR(100) NOT NULL,
    region       NVARCHAR(100)
);

-- ------------------------------------------------------------
-- Dimension 3: DimProduct (Urun Boyutu)
-- ------------------------------------------------------------
CREATE TABLE dbo.DimProduct (
    product_key  INT IDENTITY(1,1) PRIMARY KEY,
    stock_code   NVARCHAR(50) NOT NULL UNIQUE,
    description  NVARCHAR(500),
    unit_price   DECIMAL(10,2)
);

-- ------------------------------------------------------------
-- Fact Table: FactSales (Satis Gerceği)
-- Her satis kalemi icin bir satir; Dimension tablolara FK
-- ------------------------------------------------------------
CREATE TABLE dbo.FactSales (
    fact_id      INT IDENTITY(1,1) PRIMARY KEY,
    invoice_no   NVARCHAR(20) NOT NULL,
    customer_key INT NOT NULL,
    product_key  INT NOT NULL,
    date_key     INT NOT NULL,
    quantity     INT NOT NULL,
    unit_price   DECIMAL(10,2) NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL,
    CONSTRAINT FK_Fact_Customer
        FOREIGN KEY (customer_key) REFERENCES dbo.DimCustomer(customer_key),
    CONSTRAINT FK_Fact_Product
        FOREIGN KEY (product_key) REFERENCES dbo.DimProduct(product_key),
    CONSTRAINT FK_Fact_Date
        FOREIGN KEY (date_key) REFERENCES dbo.DimDate(date_key)
);
GO

-- ------------------------------------------------------------
-- Star Schema Indexleri
-- ------------------------------------------------------------
CREATE INDEX IX_Fact_Customer ON dbo.FactSales(customer_key);
CREATE INDEX IX_Fact_Product  ON dbo.FactSales(product_key);
CREATE INDEX IX_Fact_Date     ON dbo.FactSales(date_key);
CREATE INDEX IX_Fact_Invoice  ON dbo.FactSales(invoice_no);
CREATE INDEX IX_DimDate_Year  ON dbo.DimDate([year], [month]);
CREATE INDEX IX_DimCust_ID    ON dbo.DimCustomer(customer_id);
GO

PRINT 'OLAP Star Schema basariyla olusturuldu.';
GO
