-- ============================================================
-- olap_queries.sql
-- OLAP-style analytical queries on the Star Schema
-- Target: ecommerce_olap.db
-- Dependencies: create_schema_star.sql + ETL completed
-- ============================================================

-- ─────────────────────────────────────────────────────────────
-- 1. Monthly Sales Trend
-- ─────────────────────────────────────────────────────────────
SELECT
    d.year,
    d.month,
    d.month_name,
    COUNT(DISTINCT f.invoice_no)   AS fatura_sayisi,
    COUNT(DISTINCT f.customer_key) AS aktif_musteri,
    SUM(f.quantity)                AS toplam_adet,
    ROUND(SUM(f.total_amount), 2)  AS toplam_gelir,
    ROUND(AVG(f.total_amount), 2)  AS ort_kalem_gelir
FROM FactSales f
JOIN DimDate d ON f.date_key = d.date_key
GROUP BY d.year, d.month
ORDER BY d.year, d.month;

-- ─────────────────────────────────────────────────────────────
-- 2. Revenue by Country and Quarter
-- ─────────────────────────────────────────────────────────────
SELECT
    c.country_name,
    d.year,
    d.quarter,
    COUNT(DISTINCT c.customer_id)  AS musteri_sayisi,
    COUNT(DISTINCT f.invoice_no)   AS fatura_sayisi,
    ROUND(SUM(f.total_amount), 2)  AS ceyreklik_gelir
FROM FactSales f
JOIN DimCustomer c ON f.customer_key = c.customer_key
JOIN DimDate     d ON f.date_key     = d.date_key
GROUP BY c.country_name, d.year, d.quarter
ORDER BY ceyreklik_gelir DESC;

-- ─────────────────────────────────────────────────────────────
-- 3. Weekday vs Weekend Sales
-- ─────────────────────────────────────────────────────────────
SELECT
    CASE d.is_weekend WHEN 1 THEN 'Weekend' ELSE 'Weekday' END AS gun_tipi,
    COUNT(*)                       AS toplam_kalem,
    COUNT(DISTINCT f.invoice_no)   AS fatura_sayisi,
    ROUND(SUM(f.total_amount), 2)  AS toplam_gelir,
    ROUND(AVG(f.total_amount), 2)  AS ort_kalem_gelir
FROM FactSales f
JOIN DimDate d ON f.date_key = d.date_key
GROUP BY d.is_weekend;

-- ─────────────────────────────────────────────────────────────
-- 4. Top 20 Best-Selling Products
-- ─────────────────────────────────────────────────────────────
SELECT
    p.stock_code,
    p.description,
    SUM(f.quantity)               AS toplam_adet,
    COUNT(DISTINCT f.invoice_no)  AS kac_faturada,
    ROUND(SUM(f.total_amount), 2) AS toplam_gelir
FROM FactSales f
JOIN DimProduct p ON f.product_key = p.product_key
GROUP BY p.stock_code
ORDER BY toplam_adet DESC
LIMIT 20;

-- ─────────────────────────────────────────────────────────────
-- 5. Year-over-Year Revenue by Country (OLAP Pivot)
-- ─────────────────────────────────────────────────────────────
SELECT
    c.country_name,
    SUM(CASE WHEN d.year = 2009 THEN f.total_amount ELSE 0 END) AS gelir_2009,
    SUM(CASE WHEN d.year = 2010 THEN f.total_amount ELSE 0 END) AS gelir_2010,
    SUM(CASE WHEN d.year = 2011 THEN f.total_amount ELSE 0 END) AS gelir_2011,
    ROUND(SUM(f.total_amount), 2) AS toplam_gelir
FROM FactSales f
JOIN DimCustomer c ON f.customer_key = c.customer_key
JOIN DimDate     d ON f.date_key     = d.date_key
GROUP BY c.country_name
HAVING toplam_gelir > 1000
ORDER BY toplam_gelir DESC
LIMIT 15;

-- ─────────────────────────────────────────────────────────────
-- 6. Average Order Value (AOV) -- Monthly Trend
-- ─────────────────────────────────────────────────────────────
SELECT
    d.year,
    d.month,
    d.month_name,
    ROUND(SUM(f.total_amount) / COUNT(DISTINCT f.invoice_no), 2) AS aov
FROM FactSales f
JOIN DimDate d ON f.date_key = d.date_key
GROUP BY d.year, d.month
ORDER BY d.year, d.month;
