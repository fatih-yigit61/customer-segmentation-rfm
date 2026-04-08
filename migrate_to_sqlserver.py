"""
SQLite -> SQL Server Veri Aktarma Scripti
==========================================
SQLite veritabanindaki verileri SQL Server'a aktarir.
SSMS'de ER diagram ve tablo goruntuleme icin kullanilir.

Gereksinim:
    pip install pyodbc

Kullanim:
    1. SSMS'de sql/sqlserver_oltp_schema.sql calistir (tablolari olusturur)
    2. SSMS'de sql/sqlserver_star_schema.sql calistir (star schema olusturur)
    3. Bu scripti calistir:
       python migrate_to_sqlserver.py

    Varsayilan olarak localhost\SQLEXPRESS kullanir.
    Farkli sunucu icin: python migrate_to_sqlserver.py --server "SUNUCU_ADI"
"""

import argparse
import sqlite3
import sys
import time

try:
    import pyodbc
except ImportError:
    print("HATA: pyodbc kurulu degil. Kurmak icin:")
    print("  pip install pyodbc")
    sys.exit(1)

from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
OLTP_DB = PROJECT_ROOT / "data" / "database" / "ecommerce_oltp.db"
OLAP_DB = PROJECT_ROOT / "data" / "database" / "ecommerce_olap.db"

BATCH_SIZE = 1000


def get_sqlserver_conn(server, database, trusted=True):
    """SQL Server baglantisi olusturur (Windows Authentication)."""
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};"
        f"DATABASE={database};"
    )
    if trusted:
        conn_str += "Trusted_Connection=yes;"
    return pyodbc.connect(conn_str, autocommit=False)


def transfer_table(sqlite_conn, sqlserver_conn, table_name, insert_sql, select_sql=None):
    """Bir tabloyu SQLite'tan SQL Server'a aktarir."""
    if select_sql is None:
        select_sql = f"SELECT * FROM {table_name}"

    rows = sqlite_conn.execute(select_sql).fetchall()
    total = len(rows)

    if total == 0:
        print(f"  {table_name:20}: 0 satir (bos)")
        return 0

    cursor = sqlserver_conn.cursor()

    # IDENTITY_INSERT ac (gerekirse)
    needs_identity = table_name in ('Countries', 'DimCustomer', 'DimProduct', 'FactSales')
    if needs_identity:
        try:
            cursor.execute(f"SET IDENTITY_INSERT dbo.{table_name} ON")
        except:
            pass

    transferred = 0
    for i in range(0, total, BATCH_SIZE):
        batch = rows[i:i + BATCH_SIZE]
        try:
            cursor.executemany(insert_sql, batch)
            transferred += len(batch)
        except Exception as e:
            print(f"  HATA ({table_name}, batch {i}): {e}")
            sqlserver_conn.rollback()
            return transferred

    if needs_identity:
        try:
            cursor.execute(f"SET IDENTITY_INSERT dbo.{table_name} OFF")
        except:
            pass

    sqlserver_conn.commit()
    print(f"  {table_name:20}: {transferred:>8,} satir aktarildi")
    return transferred


def migrate_oltp(server):
    """OLTP verilerini aktarir."""
    print("\n=== OLTP Veri Aktarimi (ECommerceOLTP) ===")
    sqlite_conn = sqlite3.connect(str(OLTP_DB))
    ss_conn = get_sqlserver_conn(server, "ECommerceOLTP")

    # Siralama onemli: FK bagimliliklarina gore
    tables = [
        ("Countries",
         "INSERT INTO dbo.Countries (country_id, country_name) VALUES (?, ?)",
         "SELECT country_id, country_name FROM Countries"),

        ("Customers",
         "INSERT INTO dbo.Customers (customer_id, country_id) VALUES (?, ?)",
         "SELECT customer_id, country_id FROM Customers"),

        ("Products",
         "INSERT INTO dbo.Products (stock_code, description, unit_price) VALUES (?, ?, ?)",
         "SELECT stock_code, description, unit_price FROM Products"),

        ("Invoices",
         "INSERT INTO dbo.Invoices (invoice_no, customer_id, invoice_date, is_cancelled) VALUES (?, ?, ?, ?)",
         "SELECT invoice_no, customer_id, invoice_date, is_cancelled FROM Invoices"),

        ("InvoiceItems",
         "INSERT INTO dbo.InvoiceItems (item_id, invoice_no, stock_code, quantity, unit_price, total_price) VALUES (?, ?, ?, ?, ?, ?)",
         "SELECT item_id, invoice_no, stock_code, quantity, unit_price, total_price FROM InvoiceItems"),
    ]

    total = 0
    for table_name, insert_sql, select_sql in tables:
        total += transfer_table(sqlite_conn, ss_conn, table_name, insert_sql, select_sql)

    sqlite_conn.close()
    ss_conn.close()
    print(f"\n  OLTP toplam: {total:,} satir aktarildi")


def migrate_olap(server):
    """OLAP Star Schema verilerini aktarir."""
    print("\n=== OLAP Veri Aktarimi (ECommerceOLAP) ===")
    sqlite_conn = sqlite3.connect(str(OLAP_DB))
    ss_conn = get_sqlserver_conn(server, "ECommerceOLAP")

    tables = [
        ("DimDate",
         "INSERT INTO dbo.DimDate (date_key, full_date, [day], [month], [year], [quarter], day_of_week, day_name, month_name, is_weekend) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
         "SELECT date_key, full_date, day, month, year, quarter, day_of_week, day_name, month_name, is_weekend FROM DimDate"),

        ("DimCustomer",
         "INSERT INTO dbo.DimCustomer (customer_key, customer_id, country_name, region) VALUES (?, ?, ?, ?)",
         "SELECT customer_key, customer_id, country_name, region FROM DimCustomer"),

        ("DimProduct",
         "INSERT INTO dbo.DimProduct (product_key, stock_code, description, unit_price) VALUES (?, ?, ?, ?)",
         "SELECT product_key, stock_code, description, unit_price FROM DimProduct"),

        ("FactSales",
         "INSERT INTO dbo.FactSales (fact_id, invoice_no, customer_key, product_key, date_key, quantity, unit_price, total_amount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
         "SELECT fact_id, invoice_no, customer_key, product_key, date_key, quantity, unit_price, total_amount FROM FactSales"),
    ]

    total = 0
    for table_name, insert_sql, select_sql in tables:
        total += transfer_table(sqlite_conn, ss_conn, table_name, insert_sql, select_sql)

    sqlite_conn.close()
    ss_conn.close()
    print(f"\n  OLAP toplam: {total:,} satir aktarildi")


def main():
    parser = argparse.ArgumentParser(description="SQLite -> SQL Server veri aktarimi")
    parser.add_argument("--server", default=".\\SQLEXPRESS",
                        help="SQL Server sunucu adi (varsayilan: .\\SQLEXPRESS)")
    parser.add_argument("--oltp-only", action="store_true", help="Sadece OLTP aktar")
    parser.add_argument("--olap-only", action="store_true", help="Sadece OLAP aktar")
    args = parser.parse_args()

    print("=" * 50)
    print("  SQLite -> SQL Server Veri Aktarimi")
    print("=" * 50)
    print(f"  Sunucu: {args.server}")

    start = time.perf_counter()

    if not args.olap_only:
        migrate_oltp(args.server)
    if not args.oltp_only:
        migrate_olap(args.server)

    elapsed = time.perf_counter() - start
    m, s = divmod(int(elapsed), 60)
    print(f"\n  Toplam sure: {m}dk {s}sn")
    print("  TAMAMLANDI!")
    print("\n  Simdi SSMS'de:")
    print("    1. ECommerceOLTP -> Database Diagrams -> New Diagram")
    print("    2. Tum tablolari ekle -> ER diagram otomatik olusur")
    print("    3. Ayni islemi ECommerceOLAP icin tekrarla")


if __name__ == "__main__":
    main()
