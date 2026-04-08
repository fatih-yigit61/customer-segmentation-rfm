"""Database utility functions for SQLite connection management, schema creation, and data loading."""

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

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(PROJECT_ROOT / "pipeline.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("db_utils")


@contextmanager
def get_connection(db_path: Path, foreign_keys: bool = True):
    """Context manager for SQLite connections with automatic commit/rollback."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    if foreign_keys:
        conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
        logger.info(f"Commit successful: {db_path.name}")
    except Exception as e:
        conn.rollback()
        logger.error(f"Rollback due to error ({db_path.name}): {e}")
        raise
    finally:
        conn.close()


def optimize_for_bulk_load(conn: sqlite3.Connection):
    """Set PRAGMA options for fast bulk inserts. Call restore_defaults() after loading."""
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute(f"PRAGMA cache_size = {SQLITE_CACHE_SIZE}")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute(f"PRAGMA mmap_size = {SQLITE_MMAP_SIZE}")
    logger.info("SQLite bulk-load PRAGMA settings activated.")


def restore_defaults(conn: sqlite3.Connection):
    """Restore safe PRAGMA defaults after bulk loading."""
    conn.commit()
    conn.execute("PRAGMA synchronous = FULL")
    conn.execute("PRAGMA temp_store = DEFAULT")
    logger.info("SQLite PRAGMA defaults restored.")


def execute_sql_file(conn: sqlite3.Connection, sql_path: Path):
    """Read and execute all statements from a .sql file."""
    sql = sql_path.read_text(encoding="utf-8")
    conn.executescript(sql)
    logger.info(f"SQL file executed: {sql_path.name}")


def create_oltp_schema(db_path: Path = OLTP_DB_PATH):
    """Create the OLTP database schema from scratch."""
    logger.info("Creating OLTP schema...")
    from src.config import SQL_CREATE_OLTP
    with get_connection(db_path, foreign_keys=False) as conn:
        execute_sql_file(conn, SQL_CREATE_OLTP)
    logger.info(f"OLTP schema ready: {db_path}")


def create_olap_schema(db_path: Path = OLAP_DB_PATH, sql_file: Path = None):
    """Create the OLAP Star Schema database."""
    logger.info("Creating OLAP Star Schema...")
    if sql_file is None:
        from src.config import SQL_CREATE_STAR
        sql_file = SQL_CREATE_STAR
    with get_connection(db_path, foreign_keys=False) as conn:
        execute_sql_file(conn, sql_file)
    logger.info(f"OLAP schema ready: {db_path}")


def batch_insert(conn: sqlite3.Connection, table: str, columns: list,
                 rows: list = None, data: list = None, batch_size: int = None):
    """Insert data in batches using INSERT OR IGNORE. Accepts rows or data parameter."""
    records = rows if rows is not None else data
    if not records:
        logger.warning(f"{table}: No rows to insert.")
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
        logger.info(f"  {table}: {loaded}/{total} rows loaded.")

    conn.commit()
    logger.info(f"{table}: Loading complete. Total: {total} rows.")


def verify_table_counts(db_path: Path, expected):
    """Verify row counts for tables. Accepts dict {table: expected_count} or list of table names."""
    logger.info("Verifying table row counts...")
    all_passed = True

    if isinstance(expected, list):
        expected = {t: None for t in expected}

    with get_connection(db_path) as conn:
        for table, exp_count in expected.items():
            actual = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            if exp_count is None:
                logger.info(f"  {table}: {actual:,} rows")
            else:
                status = "PASS" if actual == exp_count else "WARN"
                logger.info(
                    f"  [{status}] {table}: expected={exp_count}, actual={actual}"
                )
                if actual != exp_count:
                    all_passed = False

    return all_passed


def get_table_info(db_path: Path):
    """Return a dict of {table_name: row_count} for all tables in the database."""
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
    """Create a timestamped backup of the database file."""
    import shutil
    from datetime import datetime

    if backup_dir is None:
        backup_dir = db_path.parent / "backups"

    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{db_path.stem}_{timestamp}.db"
    shutil.copy2(db_path, backup_path)
    logger.info(f"Backup created: {backup_path}")
    return backup_path
