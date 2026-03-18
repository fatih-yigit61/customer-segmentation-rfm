# Customer Segmentation from E-Commerce Transaction Data Using RFM Analysis and Clustering

**Course:** Data Management and Processing — Istanbul Medipol University
**Instructor:** Prof. Reda Alhajj
**Dataset:** UCI Online Retail II (online_retail_II.xlsx, ~1M rows, 2009-2011)

---

## Project Overview

This project applies a full data management pipeline to a real-world e-commerce dataset. Starting from raw transactional data, it demonstrates database normalization, indexing, query optimization, data warehousing, and machine learning-based customer segmentation using RFM (Recency, Frequency, Monetary) analysis and K-Means clustering.

---

## Pipeline

```
Raw Excel → CSV Cache → SQLite OLTP (5 tables, 3NF)
         → Data Cleaning → SQL VIEWs
         → Indexing & Query Optimization
         → Star Schema OLAP (ETL)
         → EDA + RFM Feature Engineering
         → K-Means + Hierarchical Clustering → 5 Segments
         → Data Privacy (SHA-256, k-Anonymity, Role-based VIEWs)
         → Visualization & Business Insights
```

---

## Project Structure

```
data/
  raw/                        # Ham Excel dosyasi
  processed/                  # CSV cache, RFM tablosu, segment ciktilari
  database/
    ecommerce_oltp.db         # OLTP: 5 normalize tablo (90 MB)
    ecommerce_olap.db         # OLAP: Star Schema (80 MB)
notebooks/
  01_data_ingestion_and_database.ipynb
  02_data_cleaning_and_quality.ipynb
  03_indexing_and_query_optimization.ipynb
  04_star_schema_warehouse.ipynb
  05_eda_and_rfm.ipynb
  06_clustering_and_segmentation.ipynb
  07_data_privacy_and_security.ipynb
  08_visualization_and_insights.ipynb
sql/
  create_schema_oltp.sql      # OLTP DDL (Countries, Customers, Products, Invoices, InvoiceItems)
  create_schema_star.sql      # Star Schema DDL (FactSales + 3 Dimension tables)
  data_cleaning_queries.sql   # Cleaning VIEWs
  create_indexes.sql          # 10 strategic indexes
  rfm_view.sql                # RFM calculation VIEW
  olap_queries.sql            # OLAP analytical queries
src/
  config.py                   # Centralized paths and constants
  db_utils.py                 # Connection manager, batch insert, PRAGMA optimization
  data_validation.py          # DataValidator class + data_quality_profile()
  clustering.py               # K-Means + Hierarchical clustering utilities
  privacy.py                  # SHA-256 hashing, masking, k-anonymity
```

---

## Key Results

| Metric | Value |
|--------|-------|
| Raw rows | 1,067,371 |
| After cleaning | 805,549 |
| Unique customers (RFM) | 5,878 |
| Customer segments | 5 |

### Customer Segments (K-Means, k=5)

| Segment | Customers | Share |
|---------|-----------|-------|
| Champions | 629 | 11% |
| Loyal Customers | 1,172 | 20% |
| Potential Loyalist | 1,131 | 19% |
| At Risk | 1,333 | 23% |
| Hibernating | 1,613 | 27% |

---

## DMP Course Coverage

| Topic | Notebook |
|-------|----------|
| Storage & Indexing | NB03 — 10 indexes, EXPLAIN QUERY PLAN |
| Query Optimization | NB03 — Subquery vs JOIN, EXISTS vs IN |
| Transaction Management | NB01 — BEGIN/COMMIT batch loading |
| Data Warehouse | NB04 — Star Schema, ETL, OLAP queries |
| Data Privacy & Security | NB07 — Hashing, masking, k-anonymity, role-based VIEWs |
| Normalization | NB01 — 1NF/2NF/3NF, 5-table OLTP design |
| Data Quality | NB02 — Before/after profiling, DataValidator |
| Knowledge Discovery | NB05-06 — RFM + K-Means segmentation |

---

## Setup

```bash
pip install -r requirements.txt
```

Run notebooks in order (01 to 08) from the `notebooks/` directory.

---

## Requirements

- Python 3.11+
- pandas, numpy, matplotlib, seaborn, scikit-learn, scipy, plotly, openpyxl
