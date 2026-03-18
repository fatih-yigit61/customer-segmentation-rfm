-- ============================================================
-- Dosya  : data_cleaning_queries.sql
-- Amac   : OLTP veritabanindaki veri kalitesi sorunlarinin
--          tespiti ve temizlenmesi icin SQL sorgulari
-- Hedef  : ecommerce_oltp.db
-- Bagimlilik: create_schema_oltp.sql + veri yuklendi olmali
-- ============================================================

PRAGMA foreign_keys = ON;

-- ============================================================
-- BOLUM 1: DATA QUALITY PROFILING
-- ============================================================

-- 1a. Toplam satir sayilari
SELECT 'Countries'    AS tablo, COUNT(*) AS satir FROM Countries    UNION ALL
SELECT 'Customers'    AS tablo, COUNT(*) AS satir FROM Customers     UNION ALL
SELECT 'Products'     AS tablo, COUNT(*) AS satir FROM Products      UNION ALL
SELECT 'Invoices'     AS tablo, COUNT(*) AS satir FROM Invoices      UNION ALL
SELECT 'InvoiceItems' AS tablo, COUNT(*) AS satir FROM InvoiceItems;

-- 1b. Iptal fatura sayisi ve orani
SELECT
    COUNT(*)                                          AS toplam_fatura,
    SUM(is_cancelled)                                 AS iptal_fatura,
    ROUND(SUM(is_cancelled) * 100.0 / COUNT(*), 2)   AS iptal_pct
FROM Invoices;

-- 1c. Negatif miktar tespiti
SELECT COUNT(*) AS negatif_miktar_sayisi
FROM InvoiceItems
WHERE quantity < 0;

-- 1d. Sifir veya negatif fiyat tespiti
SELECT COUNT(*) AS gecersiz_fiyat_sayisi
FROM InvoiceItems
WHERE unit_price <= 0;

-- 1e. Anormal yuksek miktar (potansiyel toptan satis / veri hatasi)
SELECT
    invoice_no, stock_code, quantity, unit_price, total_price
FROM InvoiceItems
WHERE quantity > 10000
ORDER BY quantity DESC
LIMIT 20;

-- 1f. Anormal yuksek birim fiyat
SELECT
    stock_code, description, unit_price
FROM Products
WHERE unit_price > 5000
ORDER BY unit_price DESC;

-- 1g. Duplike InvoiceItem kontrolu
SELECT
    invoice_no, stock_code, quantity, unit_price,
    COUNT(*) AS tekrar
FROM InvoiceItems
GROUP BY invoice_no, stock_code, quantity, unit_price
HAVING COUNT(*) > 1
ORDER BY tekrar DESC
LIMIT 10;

-- 1h. Musterisiz fatura sayisi (NULL customer_id)
-- NOT: Yukleme sirasinda NULL CustomerID atlandiginden bu 0 olmali
SELECT COUNT(*) AS musterisiz_fatura
FROM Invoices
WHERE customer_id IS NULL;

-- ============================================================
-- BOLUM 2: TEMIZLEME SORGULARI
-- ============================================================

-- 2a. Temiz veri goruntumu: iptal + negatif miktar harici
-- (Fiziksel silme yerine VIEW kullaniyoruz -- orijinal veri korunur)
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
    i.is_cancelled = 0          -- Iptal faturalari disla
    AND ii.quantity    > 0      -- Negatif/sifir miktar yok
    AND ii.unit_price  > 0      -- Sifir/negatif fiyat yok
    AND i.customer_id IS NOT NULL;  -- Musteri bilgisi olmayan yok

-- 2b. Temiz satir sayisini kontrol et
SELECT
    (SELECT COUNT(*) FROM InvoiceItems) AS ham_satir,
    (SELECT COUNT(*) FROM clean_invoice_items) AS temiz_satir,
    (SELECT COUNT(*) FROM InvoiceItems) -
    (SELECT COUNT(*) FROM clean_invoice_items) AS cikarilan_satir;

-- ============================================================
-- BOLUM 3: ANOMALI ANALIZI
-- ============================================================

-- 3a. IQR ile outlier sinirlarini hesapla (Monetary icin)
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

-- 3b. Outlier musteri sayisi (IQR yontemine gore)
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
-- BOLUM 4: TEMIZLEME SONRASI DOGRULAMA
-- ============================================================

-- 4a. Temiz verideki ozet istatistikler
SELECT
    COUNT(DISTINCT customer_id)  AS musteri_sayisi,
    COUNT(DISTINCT invoice_no)   AS fatura_sayisi,
    COUNT(*)                     AS kalem_sayisi,
    ROUND(SUM(total_price), 2)   AS toplam_gelir,
    ROUND(AVG(total_price), 2)   AS ort_kalem_gelir,
    MIN(invoice_date)            AS ilk_tarih,
    MAX(invoice_date)            AS son_tarih
FROM clean_invoice_items;

-- 4b. Geri kalan anormal deger var mi?
SELECT
    SUM(CASE WHEN quantity   <= 0 THEN 1 ELSE 0 END) AS negatif_miktar,
    SUM(CASE WHEN unit_price <= 0 THEN 1 ELSE 0 END) AS gecersiz_fiyat,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS null_musteri,
    SUM(CASE WHEN is_cancelled = 1 THEN 1 ELSE 0 END) AS iptal_fatura
FROM clean_invoice_items;
