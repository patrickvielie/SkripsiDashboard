import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from config import DB_DEFAULT
from inventory_calculations import split_item

REQUIRED_STOCK = {"date", "category", "item_name", "stock_type", "quantity", "stock after"}
SIZE_ORDER = ["XS", "S", "M", "L", "XL", "XXL", "One Size"]
ACTIVE_DAYS = 180  # produk dianggap aktif jika ada transaksi dalam 180 hari terakhir data

SCHEMA_PATH = Path(__file__).resolve().parent / "sql" / "star_schema.sql"


def normalize_stock_type(v):
    s = str(v).strip().lower()
    if s in ("in", "stock in", "stockin", "masuk") or "masuk" in s:
        return "IN"
    if s in ("out", "stock out", "stockout", "keluar") or "keluar" in s:
        return "OUT"
    return None


def _read_csv(source, prefer_sep=None):
    """Baca CSV. Jika prefer_sep diberikan dan menghasilkan >1 kolom, pakai itu; jika tidak, deteksi otomatis."""
    if prefer_sep:
        df = pd.read_csv(source, sep=prefer_sep)
        if df.shape[1] > 1:
            return df
        if hasattr(source, "seek"):
            source.seek(0)
    return pd.read_csv(source, sep=None, engine="python")


def parse_dates(series):
    """Tanggal ISO (yyyy-mm-dd) dibaca sebagai ISO; selain itu dibaca dd/mm/yyyy (dayfirst)."""
    s = series.astype(str).str.strip()
    iso = s.str.match(r"^\d{4}-\d{1,2}-\d{1,2}")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    if iso.any():
        out[iso] = pd.to_datetime(s[iso], errors="coerce", format="ISO8601")
    if (~iso).any():
        rest = s[~iso]
        try:
            out[~iso] = pd.to_datetime(rest, errors="coerce", dayfirst=True, format="mixed")
        except (ValueError, TypeError):
            out[~iso] = pd.to_datetime(rest, errors="coerce", dayfirst=True)
    return out


def _split_item(df):
    """Pisahkan ukuran dari nama item: '<produk> - <ukuran>'."""
    df["product_name"], df["size_name"] = split_item(df["item_name"])
    return df


def _check_quality(raw, required):
    """Pemeriksaan kualitas data mentah sebelum dibersihkan.

    - missing   : jumlah sel kosong per kolom wajib (hanya kolom yang punya sel kosong)
    - duplicates: jumlah baris yang identik di semua kolom dengan baris sebelumnya.
      Baris ini DIBUANG. Pada file stok, dua transaksi asli tidak mungkin identik sampai ke
      kolom 'stock after' (saldo pasti berubah setelah transaksi pertama). Pada file penjualan,
      data sudah teragregasi satu baris per tanggal per SKU. Jadi baris identik pasti salah input.
    """
    blank = raw[sorted(required)].isna() | raw[sorted(required)].astype(str).apply(lambda c: c.str.strip().eq(""))
    missing = {col: int(n) for col, n in blank.sum().items() if n > 0}
    duplicates = raw.duplicated(keep="first")
    return missing, duplicates


def _blank_to_na(series):
    """Teks kosong / spasi / 'nan' -> NaN, selain itu di-strip. Aman di pandas 2 & 3."""
    s = series.astype("object").where(series.notna(), None)
    s = s.map(lambda v: None if v is None or str(v).strip() == "" or str(v).strip().lower() == "nan" else str(v).strip())
    return s


def _drop_invalid(df, rules):
    """Buang baris yang gagal aturan secara berurutan; satu baris dihitung pada alasan pertama saja."""
    reasons = {}
    for reason, bad_mask_fn in rules:
        bad = bad_mask_fn(df)
        if bad.any():
            reasons[reason] = int(bad.sum())
            df = df[~bad]
    return df.copy(), reasons


def _clean_stock(source):
    raw = _read_csv(source)
    raw.columns = [str(c).strip().lower() for c in raw.columns]
    if len(raw.columns) == 1:
        raise ValueError("File stok hanya terbaca 1 kolom. Periksa pemisah kolom dan pastikan ini file stok.")
    missing = REQUIRED_STOCK - set(raw.columns)
    if missing:
        raise ValueError(f"Kolom file stok kurang: {sorted(missing)}. Kolom terdeteksi: {raw.columns.tolist()}. "
                         "Kemungkinan file penjualan dan file stok tertukar.")
    n_raw = len(raw)
    missing, dup_mask = _check_quality(raw, REQUIRED_STOCK)
    df = raw.copy()
    df["stock_movement_id"] = np.arange(1, n_raw + 1)  # urutan asli, penting untuk 'saldo terakhir'
    df = df[~dup_mask.values].copy()                   # 1) buang duplikat
    df["date"] = parse_dates(df["date"].fillna(""))
    df["item_name"] = _blank_to_na(df["item_name"])
    df["category"] = _blank_to_na(df["category"])     # kosong -> dipulihkan di build_database
    df["type_norm"] = df["stock_type"].map(normalize_stock_type)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").abs()
    df["stock_balance"] = pd.to_numeric(df["stock after"], errors="coerce")
    df, dropped = _drop_invalid(df, [                  # 2) buang baris yang tidak bisa dipulihkan
        ("tanggal kosong/tidak valid", lambda d: d["date"].isna()),
        ("jenis transaksi tidak dikenal", lambda d: d["type_norm"].isna()),
        ("nama item kosong", lambda d: d["item_name"].isna()),
        ("quantity kosong/tidak valid", lambda d: d["quantity"].isna()),
    ])
    if df.empty:
        raise ValueError("Tidak ada baris valid pada file stok (cek format tanggal dan kolom stock_type).")
    quality = {"missing": missing, "duplicates": int(dup_mask.sum()), "dropped": dropped}
    return _split_item(df), n_raw, quality


def _derive_sales(stock):
    """Bentuk data penjualan dari transaksi Stock Out yang sudah bersih:
    quantity dijumlahkan per tanggal, kategori, item, dan ukuran (satu baris per tanggal per SKU).
    Data ini dipakai sebagai proksi penjualan dan menjadi masukan forecasting."""
    keys = ["date", "category", "item_name", "product_name", "size_name"]
    out = stock[stock["type_norm"] == "OUT"]
    sales = out.groupby(keys, as_index=False)["quantity"].sum().sort_values(["date", "item_name"])
    sales = sales.reset_index(drop=True)
    sales["sales_id"] = np.arange(1, len(sales) + 1)
    return sales


def _fill_category(frames):
    """Pulihkan kategori kosong dari baris lain dengan item yang sama (setiap item hanya punya satu kategori,
    lihat SCD Type 1). Baris yang kategorinya tetap tidak diketahui dibuang. Mengembalikan (frames, recovered, dropped)."""
    known = pd.concat([f[["item_name", "category"]] for f in frames if len(f)], ignore_index=True).dropna()
    cat_map = known.groupby("item_name")["category"].agg(lambda x: x.mode().iloc[0])
    out, recovered, dropped = [], [], []
    for f in frames:
        if not len(f):
            out.append(f); recovered.append(0); dropped.append(0); continue
        na = f["category"].isna()
        f = f.copy()
        f.loc[na, "category"] = f.loc[na, "item_name"].map(cat_map)
        still = f["category"].isna()
        recovered.append(int(na.sum() - still.sum()))
        dropped.append(int(still.sum()))
        out.append(f[~still].copy())
    return out, recovered, dropped


def build_database(stock_source, db_path=DB_DEFAULT):
    """Baca CSV stok, bersihkan, bentuk data penjualan dari Stock Out, lalu muat ke SQLite.
    Mengembalikan dict laporan."""
    # ---- Extract + Transform: pembersihan ----
    stock, n_stock_raw, stock_q = _clean_stock(stock_source)
    (stock,), cat_rec, cat_drop = _fill_category([stock])
    if cat_drop[0]:
        stock_q["dropped"]["kategori tidak dapat dipulihkan"] = cat_drop[0]

    # ---- Transform: data penjualan = agregasi Stock Out per tanggal & SKU ----
    sales = _derive_sales(stock)

    keys = ["date", "product_name", "category", "size_name"]
    both = pd.concat([stock[keys], sales[keys]], ignore_index=True)
    both["date"] = pd.to_datetime(both["date"])

    # ---- dimensi (gabungan stok + penjualan) ----
    dates = np.sort(both["date"].dt.normalize().unique())
    dim_date = pd.DataFrame({"date": pd.to_datetime(dates)})
    dim_date["date_id"] = dim_date["date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["month"] = dim_date["date"].dt.month
    dim_date["year"] = dim_date["date"].dt.year
    dim_date["date"] = dim_date["date"].dt.strftime("%Y-%m-%d")
    dim_date = dim_date[["date_id", "date", "month", "year"]]

    last_day = both["date"].max()
    last_seen = both.groupby(["product_name", "category"])["date"].max().reset_index()
    last_seen["is_active"] = ((last_day - last_seen["date"]).dt.days <= ACTIVE_DAYS).astype(int)
    dim_product = last_seen.drop(columns="date").sort_values(["category", "product_name"]).reset_index(drop=True)
    dim_product.insert(0, "product_id", np.arange(1, len(dim_product) + 1))

    sizes = sorted(both["size_name"].unique(), key=lambda s: (SIZE_ORDER.index(s) if s in SIZE_ORDER else 99, s))
    dim_size = pd.DataFrame({"size_id": np.arange(1, len(sizes) + 1), "size_name": sizes})
    dim_type = pd.DataFrame({"transactiontype_id": [1, 2, 3], "transaction_type_name": ["Stock In", "Stock Out", "Sale"]})

    def attach_keys(df):
        out = df.copy()
        out["date_id"] = out["date"].dt.strftime("%Y%m%d").astype(int)
        out = out.merge(dim_product[["product_id", "product_name", "category"]], on=["product_name", "category"], how="left")
        out = out.merge(dim_size, on="size_name", how="left")
        return out

    # ---- satu fact table: stok masuk/keluar + penjualan ----
    cols = ["movement_id", "date_id", "product_id", "size_id", "transaction_type_id",
            "quantity", "stock_balance", "is_stockout_flag"]
    fs = attach_keys(stock)
    fs["movement_id"] = fs["stock_movement_id"]
    fs["transaction_type_id"] = fs["type_norm"].map({"IN": 1, "OUT": 2})
    fs["is_stockout_flag"] = (fs["stock_balance"] == 0).astype(int)
    fact_stock = fs[cols]
    if len(sales):
        fsa = attach_keys(sales)
        fsa["movement_id"] = fsa["sales_id"] + n_stock_raw   # id unik, setelah id baris stok
        fsa["transaction_type_id"] = 3                        # Sale
        fsa["stock_balance"] = np.nan
        fsa["is_stockout_flag"] = 0
        fact_sales = fsa[cols]
    else:
        fact_sales = pd.DataFrame(columns=cols)
    fact_all = pd.concat([fact_stock, fact_sales], ignore_index=True).sort_values("movement_id")

    con = sqlite3.connect(db_path)
    try:
        con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        dim_date.to_sql("Dim_Date", con, if_exists="append", index=False)
        dim_product.to_sql("Dim_Product", con, if_exists="append", index=False)
        dim_size.to_sql("Dim_Size", con, if_exists="append", index=False)
        dim_type.to_sql("Dim_TransactionType", con, if_exists="append", index=False)
        fact_all.to_sql("Fact_Inventory", con, if_exists="append", index=False)
        con.commit()
    finally:
        con.close()

    stock_items = set(stock["item_name"])
    return {
        "rows_raw": n_stock_raw,
        "rows_loaded": len(fact_stock),
        "missing_values": stock_q["missing"] or "tidak ada",
        "duplicate_rows_removed": stock_q["duplicates"],
        "category_recovered": cat_rec[0],
        "rows_dropped": stock_q["dropped"] or "tidak ada",
        "products": len(dim_product),
        "skus": len(stock_items),
        "date_min": str(stock["date"].min().date()),
        "date_max": str(stock["date"].max().date()),
        "sales_rows": len(fact_sales),
        "sales_units": int(sales["quantity"].sum()),
        "sales_date_min": str(sales["date"].min().date()) if len(sales) else "-",
        "sales_date_max": str(sales["date"].max().date()) if len(sales) else "-",
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Pemakaian: python extract_transform_load.py StockData.csv [dw_persediaan.db]")
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) > 2 else DB_DEFAULT
    rep = build_database(sys.argv[1], out)
    print(f"Database dibuat: {out}")
    for k, v in rep.items():
        print(f"  {k}: {v}")
