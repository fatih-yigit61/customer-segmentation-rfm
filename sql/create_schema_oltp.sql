-- ============================================================
-- create_schema_oltp.sql
-- Normalized OLTP schema for e-commerce database
-- Tables: Countries, Customers, Products, Invoices, InvoiceItems
-- Normalization: 1NF / 2NF / 3NF
-- Dependencies: None (run this first)
-- ============================================================

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------
-- Drop existing tables (idempotent)
-- Reverse FK order to avoid constraint violations
-- ------------------------------------------------------------
DROP TABLE IF EXISTS InvoiceItems;
DROP TABLE IF EXISTS Invoices;
DROP TABLE IF EXISTS Customers;
DROP TABLE IF EXISTS Products;
DROP TABLE IF EXISTS Countries;

-- ------------------------------------------------------------
-- 1. Countries
--    Separated from Customers to achieve 3NF
-- ------------------------------------------------------------
CREATE TABLE Countries (
    country_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    country_name TEXT    NOT NULL UNIQUE
);

-- ------------------------------------------------------------
-- 2. Customers
-- ------------------------------------------------------------
CREATE TABLE Customers (
    customer_id INTEGER PRIMARY KEY,
    country_id  INTEGER NOT NULL,
    FOREIGN KEY (country_id) REFERENCES Countries(country_id)
);

-- ------------------------------------------------------------
-- 3. Products
-- ------------------------------------------------------------
CREATE TABLE Products (
    stock_code  TEXT PRIMARY KEY,
    description TEXT,
    unit_price  REAL
);

-- ------------------------------------------------------------
-- 4. Invoices
--    Cancelled invoices flagged via is_cancelled
-- ------------------------------------------------------------
CREATE TABLE Invoices (
    invoice_no   TEXT    PRIMARY KEY,
    customer_id  INTEGER NOT NULL,
    invoice_date TEXT    NOT NULL,
    is_cancelled INTEGER NOT NULL DEFAULT 0,   -- 0: normal, 1: cancelled (C prefix)
    FOREIGN KEY (customer_id) REFERENCES Customers(customer_id)
);

-- ------------------------------------------------------------
-- 5. InvoiceItems
--    total_price = quantity * unit_price (denormalized for convenience)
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
-- Metadata table (data governance)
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
    ('Countries',    'Unique country list (extracted to achieve 3NF)',       'UCI Online Retail II'),
    ('Customers',    'Unique customer records',                              'UCI Online Retail II'),
    ('Products',     'Product catalog (StockCode + description + price)',    'UCI Online Retail II'),
    ('Invoices',     'Invoice headers; cancellations flagged via is_cancelled', 'UCI Online Retail II'),
    ('InvoiceItems', 'Invoice line items (row-level transactions)',          'UCI Online Retail II');
