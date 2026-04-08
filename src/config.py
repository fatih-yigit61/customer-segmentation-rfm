"""Central configuration module for project paths, database paths, and constants."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

# Directories
DATA_DIR        = PROJECT_ROOT / "data"
RAW_DIR         = DATA_DIR / "raw"
PROCESSED_DIR   = DATA_DIR / "processed"
DATABASE_DIR    = DATA_DIR / "database"

# Source files
EXCEL_SOURCE    = RAW_DIR / "online_retail_II.xlsx"
CSV_CACHE       = PROCESSED_DIR / "online_retail_II_cached.csv"

# Database files
OLTP_DB_PATH    = DATABASE_DIR / "ecommerce_oltp.db"
OLAP_DB_PATH    = DATABASE_DIR / "ecommerce_olap.db"

# SQL files
SQL_DIR          = PROJECT_ROOT / "sql"
SQL_OLTP         = SQL_DIR / "create_schema_oltp.sql"
SQL_STAR         = SQL_DIR / "create_schema_star.sql"
SQL_CLEANING     = SQL_DIR / "data_cleaning_queries.sql"
SQL_INDEXES      = SQL_DIR / "create_indexes.sql"
SQL_RFM_VIEW     = SQL_DIR / "rfm_view.sql"
SQL_OLAP         = SQL_DIR / "olap_queries.sql"

SQL_CREATE_OLTP  = SQL_OLTP
SQL_CREATE_STAR  = SQL_STAR
SQL_OLAP_QUERIES = SQL_OLAP

# Output files
CLEANING_LOG_PATH   = PROCESSED_DIR / "cleaning_log.csv"
RFM_OUTPUT_PATH     = PROCESSED_DIR / "rfm_table.csv"
SEGMENTS_OUTPUT_PATH = PROCESSED_DIR / "customer_segments.csv"

# RFM reference date (one day after the max date in the dataset)
RFM_REFERENCE_DATE = "2011-12-10"

# Clustering
RANDOM_SEED     = 42
K_RANGE         = range(2, 11)
OPTIMAL_K       = 5

# Outlier winsorization percentiles
LOWER_PCT = 0.01
UPPER_PCT = 0.99

# SQLite performance settings
SQLITE_CACHE_SIZE   = -64000        # 64MB
SQLITE_MMAP_SIZE    = 268435456     # 256MB
BATCH_SIZE          = 5000

# Segment color palette
SEGMENT_COLORS = {
    "Champions":         "#2ecc71",
    "Loyal Customers":   "#3498db",
    "Potential Loyalist":"#9b59b6",
    "At Risk":           "#e74c3c",
    "Hibernating":       "#f39c12",
    "Lost":              "#95a5a6",
}

FIGURE_DPI      = 150
FIGURE_FONTSIZE = 12


def ensure_dirs():
    """Create required project directories if they don't exist."""
    for d in [RAW_DIR, PROCESSED_DIR, DATABASE_DIR]:
        d.mkdir(parents=True, exist_ok=True)
