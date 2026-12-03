-- Skema star data warehouse persediaan (dw_persediaan.db, SQLite).
-- Dijalankan oleh extract_transform_load.py setiap kali database dibangun ulang: semua tabel dihapus lalu dibuat lagi.
--
-- Fact_Inventory menyimpan semua pergerakan stok (Stock In, Stock Out) dan penjualan (Sale)
-- pada grain satu baris per transaksi; dimensi: tanggal, produk, ukuran, jenis transaksi.

PRAGMA foreign_keys = OFF;

-- Fact_Sales dan Fact_StockMovement berasal dari versi skema lama; ikut dihapus bila masih ada.
DROP TABLE IF EXISTS Fact_Inventory;
DROP TABLE IF EXISTS Fact_Sales;
DROP TABLE IF EXISTS Fact_StockMovement;
DROP TABLE IF EXISTS Dim_Date;
DROP TABLE IF EXISTS Dim_Product;
DROP TABLE IF EXISTS Dim_Size;
DROP TABLE IF EXISTS Dim_TransactionType;

CREATE TABLE Dim_Date (
    date_id INTEGER PRIMARY KEY,      -- yyyymmdd
    date    TEXT NOT NULL,            -- yyyy-mm-dd
    month   INTEGER NOT NULL,
    year    INTEGER NOT NULL
);

CREATE TABLE Dim_Product (
    product_id   INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    is_active    INTEGER NOT NULL
);

CREATE TABLE Dim_Size (
    size_id   INTEGER PRIMARY KEY,
    size_name TEXT NOT NULL
);

CREATE TABLE Dim_TransactionType (
    transactiontype_id    INTEGER PRIMARY KEY,
    transaction_type_name TEXT NOT NULL
);

CREATE TABLE Fact_Inventory (
    movement_id         INTEGER PRIMARY KEY,
    date_id             INTEGER NOT NULL REFERENCES Dim_Date(date_id),
    product_id          INTEGER NOT NULL REFERENCES Dim_Product(product_id),
    size_id             INTEGER NOT NULL REFERENCES Dim_Size(size_id),
    transaction_type_id INTEGER NOT NULL REFERENCES Dim_TransactionType(transactiontype_id),
    quantity            REAL NOT NULL,
    stock_balance       REAL,              -- kosong untuk baris Sale
    is_stockout_flag    INTEGER NOT NULL
);

CREATE INDEX idx_inv_date    ON Fact_Inventory(date_id);
CREATE INDEX idx_inv_product ON Fact_Inventory(product_id, size_id);
CREATE INDEX idx_inv_type    ON Fact_Inventory(transaction_type_id);
