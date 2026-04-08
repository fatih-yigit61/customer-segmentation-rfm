-- ============================================================
-- data_cleaning_queries.sql
-- Data quality profiling and cleaning queries for the OLTP database
-- Target: ecommerce_oltp.db
-- Dependencies: create_schema_oltp.sql + data loaded
-- ============================================================

PRAGMA foreign_keys = ON;

-- ============================================================
-- SECTION 1: DATA QUALITY PROFILING
-- ============================================================

-- 1a. Row counts per table
SELECT 'Countries'    AS tablo, COUNT(*) AS satir FROM Countries    UNION ALL
SELECT 'Customers'    AS tablo, COUNT(*) AS satir FROM Customers     UNION ALL
SELECT 'Products'     AS tablo, COUNT(*) AS satir FROM Products      UNION ALL
SELECT 'Invoices'     AS tablo, COUNT(*) AS satir FROM Invoices      UNION ALL
SELECT 'InvoiceItems' AS tablo, COUNT(*) AS satir FROM InvoiceItems;

-- 1b. Cancelled invoice count and ratio
SELECT
    COUNT(*)                                          AS toplam_fatura,
    SUM(is_cancelled)                                 AS iptal_fatura,
    ROUND(SUM(is_cancelled) * 100.0 / COUNT(*), 2)   AS iptal_pct
FROM Invoices;

-- 1c. Negative quantity detection
SELECT COUNT(*) AS negatif_miktar_sayisi
FROM InvoiceItems
WHERE quantity < 0;

-- 1d. Zero or negative price detection
SELECT COUNT(*) AS gecersiz_fiyat_sayisi
FROM InvoiceItems
WHERE unit_price <= 0;

-- 1e. Abnormally high quantities (potential bulk sales or data errors)
SELECT
    invoice_no, stock_code, quantity, unit_price, total_price
FROM InvoiceItems
WHERE quantity > 10000
ORDER BY quantity DESC
LIMIT 20;

-- 1f. Abnormally high unit prices
SELECT
    stock_code, description, unit_price
FROM Products
WHERE unit_price > 5000
ORDER BY unit_price DESC;

-- 1g. Duplicate InvoiceItem check
SELECT
    invoice_no, stock_code, quantity, unit_price,
    COUNT(*) AS tekrar
FROM InvoiceItems
GROUP BY invoice_no, stock_code, quantity, unit_price
HAVING COUNT(*) > 1
ORDER BY tekrar DESC
LIMIT 10;

-- 1h. Invoices with no customer (NULL customer_id)
-- Should be 0 since NULL CustomerID rows were skipped during loading
SELECT COUNT(*) AS musterisiz_fatura
FROM Invoices
WHERE customer_id IS NULL;

-- ============================================================
-- SECTION 2: CLEANING QUERIES
-- ============================================================

-- 2a. Clean data view: excludes cancellations and invalid rows
-- Uses a VIEW instead of physical deletes to preserve raw data
DROP VIEW IF EXISTS clean_invoice_items;

CREATE VIEW clean_invoice_items AS
SELECT
    ii.item_id,
    ii.invoice_no,
    ii.stock_code,
    ii.quantity,
    ii.unit_price,
    ii.total_price,
    i.customer_id,
    i.invoice_date,
    i.is_cancelled
FROM InvoiceItems ii
JOIN Invoices i ON ii.invoice_no = i.invoice_no
WHERE
    i.is_cancelled = 0
    AND ii.quantity    > 0
    AND ii.unit_price  > 0
    AND i.customer_id IS NOT NULL;

-- 2b. Verify clean row count
SELECT
    (SELECT COUNT(*) FROM InvoiceItems) AS ham_satir,
    (SELECT COUNT(*) FROM clean_invoice_items) AS temiz_satir,
    (SELECT COUNT(*) FROM InvoiceItems) -
    (SELECT COUNT(*) FROM clean_invoice_items) AS cikarilan_satir;

-- ============================================================
-- SECTION 3: ANOMALY ANALYSIS
-- ============================================================

-- 3a. IQR-based outlier bounds for Monetary
WITH ranked AS (
    SELECT
        customer_id,
        SUM(total_price) AS monetary,
        NTILE(4) OVER (ORDER BY SUM(total_price)) AS quartile
    FROM clean_invoice_items
    GROUP BY customer_id
),
quartiles AS (
    SELECT
        MAX(CASE WHEN quartile = 1 THEN monetary END) AS Q1,
        MAX(CASE WHEN quartile = 3 THEN monetary END) AS Q3
    FROM ranked
)
SELECT
    Q1,
    Q3,
    Q3 - Q1                    AS IQR,
    Q1 - 1.5 * (Q3 - Q1)      AS alt_sinir,
    Q3 + 1.5 * (Q3 - Q1)      AS ust_sinir
FROM quartiles;

-- 3b. Outlier customer count (IQR method)
WITH ranked AS (
    SELECT
        customer_id,
        SUM(total_price) AS monetary,
        NTILE(4) OVER (ORDER BY SUM(total_price)) AS quartile
    FROM clean_invoice_items
    GROUP BY customer_id
),
quartiles AS (
    SELECT
        MAX(CASE WHEN quartile = 1 THEN monetary END) AS Q1,
        MAX(CASE WHEN quartile = 3 THEN monetary END) AS Q3
    FROM ranked
),
bounds AS (
    SELECT
        Q1 - 1.5 * (Q3 - Q1) AS alt_sinir,
        Q3 + 1.5 * (Q3 - Q1) AS ust_sinir
    FROM quartiles
)
SELECT
    COUNT(*) AS toplam_musteri,
    SUM(CASE WHEN monetary < alt_sinir OR monetary > ust_sinir THEN 1 ELSE 0 END) AS outlier_musteri,
    ROUND(
        SUM(CASE WHEN monetary < alt_sinir OR monetary > ust_sinir THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        2
    ) AS outlier_pct
FROM (
    SELECT customer_id, SUM(total_price) AS monetary
    FROM clean_invoice_items
    GROUP BY customer_id
) m, bounds;

-- ============================================================
-- SECTION 4: POST-CLEANING VALIDATION
-- ============================================================

-- 4a. Summary statistics on clean data
SELECT
    COUNT(DISTINCT customer_id)  AS musteri_sayisi,
    COUNT(DISTINCT invoice_no)   AS fatura_sayisi,
    COUNT(*)                     AS kalem_sayisi,
    ROUND(SUM(total_price), 2)   AS toplam_gelir,
    ROUND(AVG(total_price), 2)   AS ort_kalem_gelir,
    MIN(invoice_date)            AS ilk_tarih,
    MAX(invoice_date)            AS son_tarih
FROM clean_invoice_items;

-- 4b. Verify no anomalies remain in clean data
SELECT
    SUM(CASE WHEN quantity   <= 0 THEN 1 ELSE 0 END) AS negatif_miktar,
    SUM(CASE WHEN unit_price <= 0 THEN 1 ELSE 0 END) AS gecersiz_fiyat,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS null_musteri,
    SUM(CASE WHEN is_cancelled = 1 THEN 1 ELSE 0 END) AS iptal_fatura
FROM clean_invoice_items;
