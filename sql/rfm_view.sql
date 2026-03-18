-- ============================================================
-- Dosya  : rfm_view.sql
-- Amac   : Musteri bazli RFM metrikleri hesaplayan SQL VIEW
-- Hedef  : ecommerce_oltp.db
-- NOT    : Referans tarihi Python tarafindan dinamik gonderilir
--          Bu nedenle bu dosya VIEW yerine sorgu sablonu olarak kullanilir
-- ============================================================

-- ─────────────────────────────────────────────────────────────
-- RFM VIEW (Sabit referans tarihi ile)
-- Notebook'ta bu VIEW dinamik parametreyle kullanilir
-- ─────────────────────────────────────────────────────────────
DROP VIEW IF EXISTS rfm_raw;

CREATE VIEW rfm_raw AS
SELECT
    i.customer_id,

    -- Recency: Son alinverisin uzerinden gecen gun sayisi
    -- Referans tarih olarak 2011-12-10 kullanilir
    CAST(
        julianday('2011-12-10') - julianday(MAX(i.invoice_date))
    AS INTEGER) AS recency,

    -- Frequency: Benzersiz fatura sayisi
    COUNT(DISTINCT i.invoice_no) AS frequency,

    -- Monetary: Toplam harcama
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
-- Kontrol sorgusu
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
