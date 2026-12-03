"""Akses data warehouse (tanpa Streamlit). Dipakai dashboard dan notebook; caching dipasang di dashboard.py.

Query SQL disimpan di folder sql/ dan dibaca dari sana.
"""

import sqlite3
from pathlib import Path

import pandas as pd

SQL_DIR = Path(__file__).resolve().parent / "sql"


def _run_query(filename, db_path):
    """Jalankan query dari sql/<filename> pada database dan kembalikan DataFrame."""
    query = (SQL_DIR / filename).read_text(encoding="utf-8")
    con = sqlite3.connect(db_path)
    try:
        return pd.read_sql(query, con)
    finally:
        con.close()


def read_sales(db_path):
    """Baca transaksi penjualan (jenis 'Sale') dari data warehouse."""
    df = _run_query("sales_transactions.sql", db_path)
    df["date"] = pd.to_datetime(df["date"])
    return df


def read_stock(db_path):
    """Baca pergerakan stok (Stock In / Stock Out) beserta saldo setelah transaksi."""
    df = _run_query("stock_movements.sql", db_path)
    df["date"] = pd.to_datetime(df["date"])
    df["stock_type_norm"] = df["stock_type"].map({"Stock In": "IN", "Stock Out": "OUT"})
    return df.sort_values(["date", "mid"], kind="stable").reset_index(drop=True)
