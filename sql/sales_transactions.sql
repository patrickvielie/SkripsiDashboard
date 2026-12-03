-- Transaksi penjualan (jenis 'Sale') dari Fact_Inventory beserta dimensinya.
-- Satu baris per tanggal per SKU. Dipakai oleh data_access.read_sales().
-- Kolom: date, category, item_name ('<produk> - <ukuran>'), quantity.

SELECT d.date AS date,
       p.category AS category,
       p.product_name || ' - ' || s.size_name AS item_name,
       f.quantity AS quantity
FROM Fact_Inventory f
JOIN Dim_Date d    ON f.date_id = d.date_id
JOIN Dim_Product p ON f.product_id = p.product_id
JOIN Dim_Size s    ON f.size_id = s.size_id
JOIN Dim_TransactionType t ON f.transaction_type_id = t.transactiontype_id
WHERE t.transaction_type_name = 'Sale';
