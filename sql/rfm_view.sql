-- ============================================================
-- rfm_view.sql
-- SQL VIEW for customer-level RFM metrics
-- Target: ecommerce_oltp.db
-- NOTE: Reference date is injected dynamically via Python,
--       so this file serves as a query template
-- ============================================================

-- ─────────────────────────────────────────────────────────────
-- RFM VIEW (hardcoded reference date)
-- In notebooks, this is used with a dynamic parameter instead
-- ─────────────────────────────────────────────────────────────
DROP VIEW IF EXISTS rfm_raw;

CREATE VIEW rfm_raw AS
SELECT
    i.customer_id,

    -- Recency: days since last purchase (reference: 2011-12-10)
    CAST(
        julianday('2011-12-10') - julianday(MAX(i.invoice_date))
    AS INTEGER) AS recency,

    -- Frequency: distinct invoice count
    COUNT(DISTINCT i.invoice_no) AS frequency,

    -- Monetary: total spend
    ROUND(SUM(ii.total_price), 2) AS monetary

FROM Invoices i
JOIN InvoiceItems ii ON i.invoice_no = ii.invoice_no
WHERE
    i.is_cancelled  = 0
    AND ii.quantity  > 0
    AND ii.unit_price > 0
    AND i.customer_id IS NOT NULL
GROUP BY
    i.customer_id;

-- ─────────────────────────────────────────────────────────────
-- Verification query (commented out)
-- ─────────────────────────────────────────────────────────────
-- SELECT
--     COUNT(*) AS musteri_sayisi,
--     MIN(recency)   AS min_recency,
--     MAX(recency)   AS max_recency,
--     AVG(recency)   AS avg_recency,
--     MIN(frequency) AS min_freq,
--     MAX(frequency) AS max_freq,
--     MIN(monetary)  AS min_monetary,
--     MAX(monetary)  AS max_monetary,
--     AVG(monetary)  AS avg_monetary
-- FROM rfm_raw;
