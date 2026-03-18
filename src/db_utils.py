"""
Veritabani yardimci fonksiyonlari modulu.
SQLite baglanti yonetimi, performans optimizasyonu,
schema olusturma ve veri yukleme islemlerini icerir.
"""

import sqlite3
import logging
import os
from contextlib import contextmanager
from pathlib import Path

from src.config import (
    OLTP_DB_PATH, OLAP_DB_PATH,
    SQLITE_CACHE_SIZE, SQLITE_MMAP_SIZE,
    BATCH_SIZE, PROJECT_ROOT
)

# --- Loglama Yapılandırmasi ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(PROJECT_ROOT / "pipeline.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("db_utils")


# ─────────────────────────────────────────────
# Baglanti Yönetimi
# ─────────────────────────────────────────────

@contextmanager
def get_connection(db_path: Path, foreign_keys: bool = True):
    """
    SQLite baglantisi icin context manager.
    - Hata olursa otomatik rollback yapar.
    - Foreign key zorunluluğunu opsiyonel olarak aktive eder.
    - Baglanti kapandiginda commit ya da rollback gerceklesir.
    """
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    if foreign_keys:
        conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
        logger.info(f"Commit basarili: {db_path.name}")
    except Exception as e:
        conn.rollback()
        logger.error(f"Hata nedeniyle rollback yapildi ({db_path.name}): {e}")
        raise
    finally:
        conn.close()


def optimize_for_bulk_load(conn: sqlite3.Connection):
    """
    Toplu veri yuklemesi oncesi SQLite'i hizlandirmak icin PRAGMA ayarlari.
    Yukleme sonrasinda normal moda donmek icin restore_defaults() cagrilmali.
    """
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute(f"PRAGMA cache_size = {SQLITE_CACHE_SIZE}")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute(f"PRAGMA mmap_size = {SQLITE_MMAP_SIZE}")
    logger.info("SQLite bulk-load PRAGMA ayarlari aktif.")


def restore_defaults(conn: sqlite3.Connection):
    """Yukleme sonrasi SQLite'i varsayilan guveli moda dondurur."""
    conn.commit()  # Aktif transaction'i kapat (PRAGMA synchronous transaction icinde degistirilemez)
    conn.execute("PRAGMA synchronous = FULL")
    conn.execute("PRAGMA temp_store = DEFAULT")
    logger.info("SQLite varsayilan PRAGMA ayarlarina donuldu.")


# ─────────────────────────────────────────────
# Schema Yönetimi
# ─────────────────────────────────────────────

def execute_sql_file(conn: sqlite3.Connection, sql_path: Path):
    """Bir .sql dosyasini okur ve tum ifadeleri calistirir."""
    sql = sql_path.read_text(encoding="utf-8")
    conn.executescript(sql)
    logger.info(f"SQL dosyasi calistirildi: {sql_path.name}")


def create_oltp_schema(db_path: Path = OLTP_DB_PATH):
    """OLTP veritabanini sifirdan olusturur (varsa siler)."""
    logger.info("OLTP schema olusturuluyor...")
    from src.config import SQL_CREATE_OLTP
    with get_connection(db_path, foreign_keys=False) as conn:
        execute_sql_file(conn, SQL_CREATE_OLTP)
    logger.info(f"OLTP schema hazir: {db_path}")


def create_olap_schema(db_path: Path = OLAP_DB_PATH, sql_file: Path = None):
    """OLAP (Star Schema) veritabanini olusturur."""
    logger.info("OLAP Star Schema olusturuluyor...")
    if sql_file is None:
        from src.config import SQL_CREATE_STAR
        sql_file = SQL_CREATE_STAR
    with get_connection(db_path, foreign_keys=False) as conn:
        execute_sql_file(conn, sql_file)
    logger.info(f"OLAP schema hazir: {db_path}")


# ─────────────────────────────────────────────
# Veri Yukleme
# ─────────────────────────────────────────────

def batch_insert(conn: sqlite3.Connection, table: str, columns: list,
                 rows: list = None, data: list = None, batch_size: int = None):
    """
    Verileri batch halinde INSERT eder.
    Buyuk veri setlerinde tek tek INSERT'tan cok daha hizlidir.
    rows veya data parametrelerinden biri kullanilabilir (ikisi de ayni anlama gelir).
    """
    records = rows if rows is not None else data
    if not records:
        logger.warning(f"{table}: Yuklenecek satir yok.")
        return

    chunk = batch_size if batch_size is not None else BATCH_SIZE
    placeholders = ", ".join(["?"] * len(columns))
    col_str = ", ".join(columns)
    sql = f"INSERT OR IGNORE INTO {table} ({col_str}) VALUES ({placeholders})"

    total = len(records)
    loaded = 0

    for i in range(0, total, chunk):
        batch = records[i: i + chunk]
        conn.executemany(sql, batch)
        loaded += len(batch)
        logger.info(f"  {table}: {loaded}/{total} satir yuklendi.")

    conn.commit()
    logger.info(f"{table}: Yukleme tamamlandi. Toplam: {total} satir.")


# ─────────────────────────────────────────────
# Dogrulama
# ─────────────────────────────────────────────

def verify_table_counts(db_path: Path, expected):
    """
    Tablolardaki satir sayisini gosterir veya beklenen degerlerle karsilastirir.
    expected: dict {'table_name': beklenen_sayi} veya list ['table_name', ...]
    """
    logger.info("Tablo satir sayisi dogrulamasi basladi...")
    all_passed = True

    # Liste gecilirse sadece sayim yap, karsilastirma yapma
    if isinstance(expected, list):
        expected = {t: None for t in expected}

    with get_connection(db_path) as conn:
        for table, exp_count in expected.items():
            actual = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            if exp_count is None:
                logger.info(f"  {table}: {actual:,} satir")
            else:
                status = "PASS" if actual == exp_count else "WARN"
                logger.info(
                    f"  [{status}] {table}: beklenen={exp_count}, gercek={actual}"
                )
                if actual != exp_count:
                    all_passed = False

    return all_passed


def get_table_info(db_path: Path):
    """
    Veritabanindaki tum tablolarin adini ve satir sayisini dondurur.
    Yukleme sonrasi ozet gormek icin kullanilir.
    """
    with get_connection(db_path) as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()

        results = {}
        for row in tables:
            tname = row["name"]
            count = conn.execute(
                f"SELECT COUNT(*) FROM {tname}"
            ).fetchone()[0]
            results[tname] = count

    return results


def backup_database(db_path: Path, backup_dir: Path = None):
    """
    Veritabaninin tarihli yedegini alir.
    Onemli adimlar (temizleme, ETL) oncesinde cagrilmasi onerilir.
    """
    import shutil
    from datetime import datetime

    if backup_dir is None:
        backup_dir = db_path.parent / "backups"

    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{db_path.stem}_{timestamp}.db"
    shutil.copy2(db_path, backup_path)
    logger.info(f"Yedek olusturuldu: {backup_path}")
    return backup_path
