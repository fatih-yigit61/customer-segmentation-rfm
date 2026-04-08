-- ============================================================
-- create_indexes.sql
-- Performance indexes for the OLTP database
-- Target: ecommerce_oltp.db
-- NOTE: Run AFTER data loading completes
--       (indexes slow down bulk INSERTs if created beforehand)
-- ============================================================

-- ─────────────────────────────────────────────────────────────
-- InvoiceItems indexes
-- ─────────────────────────────────────────────────────────────

-- JOIN to Invoices
CREATE INDEX IF NOT EXISTS idx_items_invoice
    ON InvoiceItems(invoice_no);

-- JOIN to Products
CREATE INDEX IF NOT EXISTS idx_items_stock
    ON InvoiceItems(stock_code);

-- Revenue filtering queries
CREATE INDEX IF NOT EXISTS idx_items_total_price
    ON InvoiceItems(total_price);

-- Composite: invoice + product lookups
CREATE INDEX IF NOT EXISTS idx_items_invoice_stock
    ON InvoiceItems(invoice_no, stock_code);

-- ─────────────────────────────────────────────────────────────
-- Invoices indexes
-- ─────────────────────────────────────────────────────────────

-- Critical for RFM and customer-level queries
CREATE INDEX IF NOT EXISTS idx_invoices_customer
    ON Invoices(customer_id);

-- Time-series queries
CREATE INDEX IF NOT EXISTS idx_invoices_date
    ON Invoices(invoice_date);

-- Cancellation filter (WHERE is_cancelled = 0 is used frequently)
CREATE INDEX IF NOT EXISTS idx_invoices_cancelled
    ON Invoices(is_cancelled);

-- Composite: customer + date (RFM Recency calculation)
CREATE INDEX IF NOT EXISTS idx_invoices_customer_date
    ON Invoices(customer_id, invoice_date);

-- ─────────────────────────────────────────────────────────────
-- Customers indexes
-- ─────────────────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_customers_country
    ON Customers(country_id);

-- ─────────────────────────────────────────────────────────────
-- Countries indexes
-- ─────────────────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_countries_name
    ON Countries(country_name);
