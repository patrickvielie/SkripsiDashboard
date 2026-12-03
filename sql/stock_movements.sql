-- Pergerakan stok (Stock In / Stock Out) dari Fact_Inventory beserta dimensinya.
-- Dipakai oleh data_access.read_stock().
-- Kolom: mid (id transaksi, untuk urutan), date, category, item_name ('<produk> - <ukuran>'),
--        stock_type, quantity, stock_after (saldo setelah transaksi).

SELECT f.movement_id AS mid,
       d.date              AS date,
       p.category          AS category,
       p.product_name || ' - ' || s.size_name AS item_name,
       t.transaction_type_name AS stock_type,
       f.quantity          AS quantity,
       f.stock_balance     AS stock_after
FROM Fact_Inventory f
JOIN Dim_Date d            ON f.date_id = d.date_id
JOIN Dim_Product p         ON f.product_id = p.product_id
JOIN Dim_Size s            ON f.size_id = s.size_id
JOIN Dim_TransactionType t ON f.transaction_type_id = t.transactiontype_id
WHERE t.transaction_type_name IN ('Stock In', 'Stock Out');
