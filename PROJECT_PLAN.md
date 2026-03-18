# E-Ticaret Musteri Segmentasyonu: DMP Odakli Uygulama Plani

Bu plan, **Data Management and Processing** dersinin syllabus'undaki tum ana konulari (Storage/Indexing, Query Optimization, Data Warehousing, Data Privacy) proje icinde gosterecek sekilde tasarlanmistir.

---

## Ders Konulari ile Proje Eslestirmesi

Asagida dersin syllabus'undaki her konu ve projede nerede karsiligi oldugu:

- **Storage Management & Indexing** --> Notebook 03: INDEX olusturma, EXPLAIN QUERY PLAN, performans oncesi/sonrasi
- **Query Processing & Optimization** --> Notebook 03: Farkli SQL yazim sekilleriyle sorgu plani karsilastirmasi
- **Data Warehouse Management** --> Notebook 04: Star Schema (Fact + Dimension tablolari), OLAP tarz analiz
- **Data Privacy & Security** --> Notebook 07: Hashing, masking, k-anonymity, erisim kontrolu
- **Transaction Management** --> Notebook 01: BEGIN/COMMIT ile veri yukleme (implicit)
- **Concurrency & Recovery** --> Notebook 01: SQLite WAL modu bilgilendirmesi (opsiyonel)

---

## Veri Akis Mimarisi (Pipeline)

```mermaid
flowchart TD
    A["Raw CSV\n541K satir\nfatura verisi"] -->|Extract| B["Python\npandas read"]
    B -->|Transform| C["Data Cleaning\niptal/null/anomali"]
    C -->|Load| D["SQLite DB\nOLTP: Normalize\n5 tablo"]
    D -->|Index + Optimize| E["Indexing\nEXPLAIN\nQuery Opt."]
    D -->|ETL| F["Star Schema\nFact + Dimension\nOLAP"]
    D -->|SQL VIEW| G["RFM\nFeature Eng."]
    G -->|pandas| H["Scale\nStandardScaler"]
    H -->|Cluster| I["K-Means\nHierarchical"]
    I -->|Label| J["Segment\nVisualization\nInsights"]
    D -->|Privacy| K["Anonymize\nHash/Mask\nk-Anonymity"]
```

---

## Veritabani Tasarimi: 2 Katmanli Mimari

### Katman 1: OLTP -- Normalize Tablolar (Islemsel Veritabani)

Ham veri tek duz tablo. Bunu iliskisel veritabani mantigiyla **5 normalize tabloya** ayiriyoruz (DE onerisiyle Countries tablosu eklendi):

```mermaid
erDiagram
    Countries {
        INTEGER country_id PK
        TEXT country_name
    }
    Customers {
        INTEGER customer_id PK
        INTEGER country_id FK
    }
    Products {
        TEXT stock_code PK
        TEXT description
        REAL unit_price
    }
    Invoices {
        TEXT invoice_no PK
        INTEGER customer_id FK
        DATETIME invoice_date
        BOOLEAN is_cancelled
    }
    InvoiceItems {
        INTEGER id PK
        TEXT invoice_no FK
        TEXT stock_code FK
        INTEGER quantity
        REAL unit_price
        REAL total_price
    }
    Countries ||--o{ Customers : located_in
    Customers ||--o{ Invoices : places
    Invoices ||--|{ InvoiceItems : contains
    Products ||--o{ InvoiceItems : listed_in
```

Normalizasyon seviyeleri:

- **1NF**: Her hucrede atomik deger, tekrarlayan grup yok
- **2NF**: Kismi bagimliliklar giderildi (urun bilgisi ayri tabloda)
- **3NF**: Gecisken bagimliliklar giderildi (ulke bilgisi Countries tablosuna cikarildi)

### Katman 2: OLAP -- Star Schema (Analitik Veritabani)

Normalize tablolarin ustune, analiz odakli bir star schema insa ediyoruz. Bu, dersin "Data Warehouse" konusunu dogrudan karsilar:

```mermaid
erDiagram
    FactSales {
        INTEGER fact_id PK
        INTEGER customer_key FK
        INTEGER product_key FK
        INTEGER date_key FK
        INTEGER quantity
        REAL unit_price
        REAL total_amount
        TEXT invoice_no
    }
    DimCustomer {
        INTEGER customer_key PK
        INTEGER customer_id
        TEXT country
        TEXT region
    }
    DimProduct {
        INTEGER product_key PK
        TEXT stock_code
        TEXT description
        TEXT category
    }
    DimDate {
        INTEGER date_key PK
        DATE full_date
        INTEGER day_of_week
        INTEGER month
        INTEGER quarter
        INTEGER year
        TEXT month_name
        BOOLEAN is_weekend
    }
    DimCustomer ||--o{ FactSales : has
    DimProduct ||--o{ FactSales : has
    DimDate ||--o{ FactSales : has
```

Star Schema avantajlari:

- **DimDate** ile zaman bazli analiz (aylik/ceyreklik/yillik) cok kolay
- **DimCustomer** ile bolge bazli raporlama
- **FactSales** uzerinden toplam satis, ortalama sepet gibi KPI'lar tek sorguyla

---

## Proje Dosya Yapisi

```
project/
  data/
    raw/                              # Ham CSV/Excel
    processed/                        # Temizlenmis CSV + RFM tablosu
    database/
      ecommerce_oltp.db               # OLTP: Normalize tablolar
      ecommerce_olap.db               # OLAP: Star Schema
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
    create_schema_oltp.sql            # OLTP DDL
    create_schema_star.sql            # Star Schema DDL
    data_cleaning_queries.sql
    create_indexes.sql                # Index tanimlamalari
    rfm_view.sql
    olap_queries.sql                  # Star Schema analiz sorgulari
  src/
    __init__.py                       # Python paket tanimlama
    config.py                         # Merkezi yol ve sabit yonetimi
    db_utils.py                       # Context manager + PRAGMA + batch insert
    data_cleaning.py
    data_validation.py                # Assertion-bazli veri dogrulama
    rfm_analysis.py
    clustering.py
    privacy.py                        # Anonimizasyon fonksiyonlari
    visualization.py
  requirements.txt
  README.md
  CURRENT_STATUS.md                   # Proje ilerleme takibi
  PROJECT_PLAN.md                     # Bu dosya
  pipeline.log                        # ETL loglama ciktisi (otomatik olusur)
```

---

## Adim Adim Uygulama Detaylari

### Notebook 01: Veri Yukleme ve Veritabani Olusturma

**Amac**: Ham CSV'yi okuyup SQLite'da normalize tablolara yuklemek.

Yapilacaklar:

- `pandas.read_excel()` ile ham veriyi oku
- SQLite baglantisi olustur (`sqlite3` + `PRAGMA foreign_keys = ON`)
- `CREATE TABLE` DDL'leri ile 5 tablo olustur (Countries, Customers, Products, Invoices, InvoiceItems)
- Ham veriyi parse ederek normalize tablolara `INSERT` et
- `BEGIN/COMMIT` ile transaction icerisinde toplu yukleme (batch insert)
- Yukleme sonrasi `SELECT COUNT(*)` ile dogrulama

Ornek SQL:

```sql
CREATE TABLE IF NOT EXISTS Countries (
    country_id INTEGER PRIMARY KEY AUTOINCREMENT,
    country_name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS Customers (
    customer_id INTEGER PRIMARY KEY,
    country_id INTEGER,
    FOREIGN KEY (country_id) REFERENCES Countries(country_id)
);
CREATE TABLE IF NOT EXISTS Products (
    stock_code TEXT PRIMARY KEY,
    description TEXT,
    unit_price REAL
);
CREATE TABLE IF NOT EXISTS Invoices (
    invoice_no TEXT PRIMARY KEY,
    customer_id INTEGER,
    invoice_date DATETIME,
    is_cancelled BOOLEAN DEFAULT 0,
    FOREIGN KEY (customer_id) REFERENCES Customers(customer_id)
);
CREATE TABLE IF NOT EXISTS InvoiceItems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no TEXT,
    stock_code TEXT,
    quantity INTEGER,
    unit_price REAL,
    total_price REAL,
    FOREIGN KEY (invoice_no) REFERENCES Invoices(invoice_no),
    FOREIGN KEY (stock_code) REFERENCES Products(stock_code)
);
```

### Notebook 02: SQL ile Veri Temizleme + Data Quality Raporu

**Amac**: Sistematik veri kalitesi profili cikarip SQL ile temizlemek. (DM onerisi: oncesi/sonrasi metrikler + assertion dogrulama)

Yapilacaklar:

- **Data Quality Profiling (ONCESI)**: `data_quality_report()` fonksiyonu ile her sutun icin null orani, benzersiz deger, min/max/ortalama
- **Iptal faturalar**: `invoice_no LIKE 'C%'` --> `is_cancelled = 1` isaretle
- **NULL CustomerID**: Etki analizi + misafir kullanici gerekce ile filtreleme
- **Anomaliler**: Negatif fiyat/miktar, asiri yuksek degerler (IQR ile outlier)
- **Duplike kontrol**: Ayni fatura+urun+miktar kombinasyonlari
- **Temizleme istatistik logu**: Her adimda kac satir cikarildi, neden cikarildi (cleaning_log DataFrame)
- **Data Quality Profiling (SONRASI)**: Ayni fonksiyonu temizlenmis veri uzerinde calistir
- **Oncesi/sonrasi karsilastirma tablosu**: Gorsel olarak temizleme etkisi
- **Assertion-bazli dogrulama**: `DataValidator` sinifi ile null yok, negatif yok, tarih araligi kontrolleri

### Notebook 03: Indexing ve Query Optimization (DERS KONUSU)

**Amac**: Dersin "Storage Management, Indexing, Query Processing & Optimization" konularini proje uzerinde uygulamali gostermek.

**Bolum A -- Indexing:**

- Index olmadan karmasik sorgu calistir, `time` ile sure olc
- Stratejik index'ler olustur:

```sql
CREATE INDEX idx_invoiceitems_invoice ON InvoiceItems(invoice_no);
CREATE INDEX idx_invoiceitems_stock ON InvoiceItems(stock_code);
CREATE INDEX idx_invoices_customer ON Invoices(customer_id);
CREATE INDEX idx_invoices_date ON Invoices(invoice_date);
CREATE INDEX idx_invoices_cancelled ON Invoices(is_cancelled);
```

- Ayni sorgulari index sonrasi tekrar calistir, sure farklarini bar chart ile goster
- **Composite index** ornegi: `CREATE INDEX idx_composite ON InvoiceItems(invoice_no, stock_code)`

**Bolum B -- Query Optimization:**

- `EXPLAIN QUERY PLAN` ile sorgu planlarini analiz et
- Ayni sonucu veren farkli SQL yazimlari karsilastir:
  - Subquery vs JOIN performansi
  - EXISTS vs IN karsilastirmasi
  - Correlated vs Non-correlated subquery
- Sorgu plani ciktilarini tablo halinde karsilastir
- Heuristic optimizasyon ornegi: WHERE filtresi sirasinin etkisi

Ornek:

```sql
-- Yaklasim 1: Subquery
SELECT * FROM Customers
WHERE customer_id IN (
    SELECT customer_id FROM Invoices
    WHERE invoice_date > '2011-06-01'
);

-- Yaklasim 2: JOIN
SELECT DISTINCT c.* FROM Customers c
JOIN Invoices i ON c.customer_id = i.customer_id
WHERE i.invoice_date > '2011-06-01';

-- Her ikisi icin EXPLAIN QUERY PLAN ciktisi karsilastirmasi
```

### Notebook 04: Star Schema ve Data Warehouse (DERS KONUSU)

**Amac**: Dersin "Data Warehouse Management" konusunu proje uzerinde gostermek.

Yapilacaklar:

- **Dimension tablolari olustur**: DimCustomer, DimProduct, DimDate
- **DimDate** tablosunu Python ile generate et (tarih araligindaki her gun icin)
- **Fact tablosu olustur**: FactSales (her satis satiri icin foreign key'ler ile)
- OLTP tablolarindan Star Schema'ya **ETL sureci** kodla
- **OLAP tarz sorgular** yaz:

```sql
-- Aylik satis trendi (Star Schema uzerinden)
SELECT d.year, d.month, d.month_name,
       COUNT(DISTINCT f.invoice_no) as order_count,
       ROUND(SUM(f.total_amount), 2) as revenue
FROM FactSales f
JOIN DimDate d ON f.date_key = d.date_key
GROUP BY d.year, d.month
ORDER BY d.year, d.month;

-- Ulke ve ceyrek bazli analiz
SELECT c.country, d.quarter,
       SUM(f.total_amount) as quarterly_revenue,
       COUNT(DISTINCT c.customer_id) as active_customers
FROM FactSales f
JOIN DimCustomer c ON f.customer_key = c.customer_key
JOIN DimDate d ON f.date_key = d.date_key
GROUP BY c.country, d.quarter;

-- Hafta ici vs hafta sonu satis karsilastirmasi
SELECT d.is_weekend,
       AVG(f.total_amount) as avg_order_value,
       COUNT(*) as transaction_count
FROM FactSales f
JOIN DimDate d ON f.date_key = d.date_key
GROUP BY d.is_weekend;
```

### Notebook 05: EDA ve RFM Feature Engineering

**Amac**: Kesifci analiz + RFM metriklerini SQL VIEW ve pandas ile uretmek. (DA onerisi: KPI tablosu + Pareto; DS onerisi: ek feature'lar)

**KPI Ozet Tablosu** (notebook basinda):
- Toplam musteri, toplam siparis, toplam gelir, AOV, retention rate, cancel rate, ort. sepet buyuklugu

**EDA bolumu** (SQL + pandas karsilastirmali):
- Ulke bazli musteri/satis dagilimi
- Aylik satis trendleri
- En cok satan ilk 20 urun
- Musteri basina ortalama siparis degeri
- **Pareto analizi**: Musterilerin %X'i gelirin %Y'sini olusturur

**RFM bolumu**:

- SQL VIEW ile RFM hesaplama:

```sql
CREATE VIEW rfm_scores AS
SELECT
    i.customer_id,
    CAST(julianday('2011-12-10') - julianday(MAX(i.invoice_date)) AS INTEGER) AS recency,
    COUNT(DISTINCT i.invoice_no) AS frequency,
    ROUND(SUM(ii.total_price), 2) AS monetary
FROM Invoices i
JOIN InvoiceItems ii ON i.invoice_no = ii.invoice_no
WHERE i.is_cancelled = 0 AND i.customer_id IS NOT NULL
GROUP BY i.customer_id;
```

- pandas ile ayni hesaplama
- Iki yontemin sonuclarini cross-validate et
- **Ek feature'lar** (DS onerisi): AOV (Monetary/Frequency) ve Return Rate (iade_fatura/toplam_fatura)

### Notebook 06: Kumeleme ve Segmentasyon

**Amac**: RFM verilerini olcekleyip kumeleme ile musteri segmentleri kesfetmek. (DS onerisi: log transform, winsorization, 4lu metrik)

Yapilacaklar:

- **Dagilim analizi**: R, F, M histogram + carpiklik kontrolu
- **Outlier winsorization**: 1./99. percentile'da cap'leme (silmek yerine)
- **Log donusumu** (log1p): Carpik degiskenlere uygula, oncesi/sonrasi dagilim grafigi
- **StandardScaler** ile normalizasyon (2 asamali: log + scale)
- **4lu metrik karsilastirmasi** (2x2 subplot):
  - Elbow Method (WCSS)
  - Silhouette Score
  - Davies-Bouldin Index (dusuk = iyi)
  - Calinski-Harabasz Index (yuksek = iyi)
- **K-Means Clustering**: Optimal k ile kume atamasi
- **Kume bazli Silhouette plot**: Her kumenin ic tutarliligi
- **Hierarchical Clustering**: Ward linkage dendrogram
- **Segment isimlendirme**: Kume RFM ortalamalarina gore
- **Kumeleme profil tablosu**: Her kume icin R/F/M ortalama, medyan, musteri sayisi, gelir payi

Beklenen segmentler:

- **Champions**: Dusuk R, Yuksek F, Yuksek M
- **Loyal Customers**: Orta R, Yuksek F, Yuksek M
- **At Risk**: Yuksek R, Yuksek F, Yuksek M
- **Hibernating**: Yuksek R, Dusuk F, Dusuk M
- **Lost**: Cok yuksek R, Dusuk F, Dusuk M

### Notebook 07: Data Privacy ve Security (DERS KONUSU)

**Amac**: Dersin "Data Security and Privacy" konusunu proje uzerinde uygulamali gostermek.

**Bolum A -- Veri Anonimizasyonu:**

- **Hashing**: CustomerID'leri SHA-256 ile hashleyerek kimlik gizleme
- **Data Masking**: Ulke bilgisini kismisifreleme (orn. "United Kingdom" -> "U***d K***m")
- Orjinal vs anonimize veri karsilastirma tablosu

```python
import hashlib
def anonymize_customer(customer_id):
    return hashlib.sha256(str(customer_id).encode()).hexdigest()[:12]
```

**Bolum B -- k-Anonymity:**

- Quasi-identifier sutunlarini (ulke, satis araligi) genellestirerek k-anonymity sagla
- k=5 icin her grubun en az 5 kisi icerdigini dogrula
- Generalization hierarchy ornegi: "London" -> "England" -> "UK" -> "Europe"

**Bolum C -- Erisim Kontrolu Konseptleri:**

- SQLite ATTACH ile farkli veritabanlari arasinda erisim kontrolu gosterimi
- Analist rolu: Sadece anonimize RFM verisine erisim
- Admin rolu: Tum veritabanina erisim
- Rol bazli VIEW'lar olustur:

```sql
-- Analist gorunumu: Sadece hashli ID + RFM
CREATE VIEW analyst_view AS
SELECT
    anonymize_id(customer_id) as anon_id,
    recency, frequency, monetary, segment
FROM rfm_segmented;
```

### Notebook 08: Gorsellestirme ve Is Onerileri

**Amac**: Tum sonuclari gorsel ve yorumlanabilir hale getirmek. (DA onerisi: tutarli renk paleti, So What yorumlari, aksiyon kartlari)

**Global ayarlar** (notebook basinda):
- Tutarli SEGMENT_COLORS dict tanimla (tum grafikler ayni renk)
- matplotlib rcParams ile font/boyut standartlari

Yapilacaklar:

- **3D Scatter Plot**: R vs F vs M, renk = segment (plotly interactive)
- **Radar/Spider Chart**: Her segmentin RFM profili
- **Pareto Chart**: Musteri yuzde vs gelir yuzde (kumulatif)
- **Segment dagilim bar chart**: Musteri sayisi ve gelir payi
- **Heatmap**: Segment x RFM ortalamalari
- **Box Plot / Violin Plot**: Her segment icin R, F, M dagilimi
- **Index performans grafigi**: Oncesi/sonrasi sorgu sureleri
- **Star Schema vs OLTP sorgu karsilastirma grafigi**
- **Her grafigin altinda "So What?" yorumu**: Markdown hucresinde is anlami
- **Segment aksiyon kartlari**: Segment -> Gozlem -> Aksiyon -> Beklenen Etki -> Olcum Metrigi

---

## Kullanilacak Python Kutuphaneleri

```
pandas>=2.0
numpy>=1.24
matplotlib>=3.7
seaborn>=0.12
scikit-learn>=1.3
scipy>=1.11
plotly>=5.15
openpyxl>=3.1
hashlib (built-in)
```

---

## Projenin DMP Ders Konulari Kapsama Tablosu

- **Storage & Indexing** --> Notebook 03: CREATE INDEX, composite index, performans olcumu
- **Query Processing** --> Notebook 03: EXPLAIN QUERY PLAN, sorgu plani analizi
- **Query Optimization** --> Notebook 03: Subquery vs JOIN, EXISTS vs IN, heuristic opt.
- **Transaction Management** --> Notebook 01: BEGIN/COMMIT ile toplu yukleme
- **Data Warehouse** --> Notebook 04: Star Schema, Fact/Dimension, OLAP sorgulari
- **Data Privacy & Security** --> Notebook 07: Hashing, masking, k-anonymity, erisim kontrolu
- **Normalizasyon** --> Notebook 01: 1NF/2NF/3NF + Countries tablosu (5 tablo)
- **ETL Pipeline** --> Notebook 01 + 04: CSV -> OLTP -> Star Schema
- **Knowledge Discovery** --> Notebook 05-06: RFM + K-Means ile musteri segmentasyonu
- **Data Quality** --> Notebook 02: Oncesi/sonrasi profiling, assertion dogrulama (DM onerisi)

---

## Uzman Agenlardan Entegre Edilen Iyilestirmeler

### Data Manager'dan
- Data Quality Report (oncesi/sonrasi metrikler) -- NB02
- DataValidator sinifi (assertion bazli kontroller) -- src/data_validation.py
- Temizleme istatistik logu (cleaning_log) -- NB02
- Notebook baslik standardi (Amac/Bagimlilik/Girdi-Cikti) -- tum NB'ler

### Data Scientist'ten
- Ek feature'lar: AOV + Return Rate -- NB05
- Log donusumu + StandardScaler (2 asamali) -- NB06
- Outlier winsorization (silmek yerine cap) -- NB06
- 4lu metrik karsilastirmasi (Elbow + Silhouette + Davies-Bouldin + Calinski-Harabasz) -- NB06
- Kume bazli Silhouette plot + profil tablosu -- NB06

### Data Analyst'ten
- KPI ozet tablosu -- NB05
- Pareto analizi -- NB05 + NB08
- Tutarli renk paleti (SEGMENT_COLORS) -- NB08
- "So What?" yorumlari (her grafigin altinda) -- NB08
- Segment aksiyon kartlari (Gozlem -> Aksiyon -> Etki) -- NB08

### Data Engineer'dan
- config.py (merkezi yol/sabit yonetimi) -- src/
- Countries tablosu (5. OLTP tablo, 3NF guclendirildi) -- NB01
- Context manager + PRAGMA optimizasyonu -- src/db_utils.py
- Excel -> CSV cache mekanizmasi -- NB01
- Batch insert + indexleri yukleme sonrasi olustur -- NB01
- __init__.py (Python paket) -- src/
- OLTP-OLAP tutarlilik kontrolu -- NB04
