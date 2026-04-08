-- ============================================================
-- create_schema_star.sql
-- OLAP Star Schema (Data Warehouse layer)
-- Tables: DimCustomer, DimProduct, DimDate, FactSales
-- Target: ecommerce_olap.db
-- Dependencies: ecommerce_oltp.db loaded and cleaned
-- ============================================================

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------
-- Drop existing tables (idempotent)
-- Fact first, then dimensions (FK order)
-- ------------------------------------------------------------
DROP TABLE IF EXISTS FactSales;
DROP TABLE IF EXISTS DimCustomer;
DROP TABLE IF EXISTS DimProduct;
DROP TABLE IF EXISTS DimDate;

-- ------------------------------------------------------------
-- Dimension 1: DimDate
-- Foundation for time-series analysis; populated via Python
-- ------------------------------------------------------------
CREATE TABLE DimDate (
    date_key    INTEGER PRIMARY KEY,   -- YYYYMMDD format (e.g. 20091201)
    full_date   TEXT    NOT NULL UNIQUE,
    day         INTEGER NOT NULL,
    month       INTEGER NOT NULL,
    year        INTEGER NOT NULL,
    quarter     INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,      -- 0=Monday, 6=Sunday
    day_name    TEXT    NOT NULL,
    month_name  TEXT    NOT NULL,
    is_weekend  INTEGER NOT NULL DEFAULT 0
);

-- ------------------------------------------------------------
-- Dimension 2: DimCustomer
-- ------------------------------------------------------------
CREATE TABLE DimCustomer (
    customer_key INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id  INTEGER NOT NULL UNIQUE,
    country_name TEXT    NOT NULL,
    region       TEXT
);

-- ------------------------------------------------------------
-- Dimension 3: DimProduct
-- ------------------------------------------------------------
CREATE TABLE DimProduct (
    product_key  INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_code   TEXT    NOT NULL UNIQUE,
    description  TEXT,
    unit_price   REAL
);

-- ------------------------------------------------------------
-- Fact Table: FactSales
-- One row per line item; FK references to dimension tables
-- ------------------------------------------------------------
CREATE TABLE FactSales (
    fact_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no   TEXT    NOT NULL,
    customer_key INTEGER NOT NULL,
    product_key  INTEGER NOT NULL,
    date_key     INTEGER NOT NULL,
    quantity     INTEGER NOT NULL,
    unit_price   REAL    NOT NULL,
    total_amount REAL    NOT NULL,
    FOREIGN KEY (customer_key) REFERENCES DimCustomer(customer_key),
    FOREIGN KEY (product_key)  REFERENCES DimProduct(product_key),
    FOREIGN KEY (date_key)     REFERENCES DimDate(date_key)
);

-- ------------------------------------------------------------
-- Star schema indexes (OLAP query performance)
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_fact_customer ON FactSales(customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_product  ON FactSales(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_date     ON FactSales(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_invoice  ON FactSales(invoice_no);
CREATE INDEX IF NOT EXISTS idx_dimdate_year  ON DimDate(year, month);
CREATE INDEX IF NOT EXISTS idx_dimcust_id    ON DimCustomer(customer_id);
