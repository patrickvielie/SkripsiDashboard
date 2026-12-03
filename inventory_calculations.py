"""Perhitungan persediaan (KPI, safety stock, ROP, EOQ, deadstock). Tanpa Streamlit."""

import numpy as np
import pandas as pd


def split_item(item_names):
    """Pisahkan 'produk - ukuran' menjadi (produk, ukuran). Tanpa ' - ' ukuran = 'One Size'."""
    parts = item_names.str.rsplit(" - ", n=1, expand=True)
    product = parts[0].str.strip()
    size = (
        parts[1]
        if parts.shape[1] > 1
        else pd.Series("One Size", index=item_names.index)
    )
    return product, size.fillna("One Size").str.strip()


def product_from_item(item_names):
    """Nama produk (item tanpa ukuran) dari 'produk - ukuran'."""
    return split_item(item_names)[0]


# ---------- demand, safety stock, ROP, EOQ ----------
def demand_stats(daily_sales):
    """Rata-rata dan simpangan baku sampel demand harian."""
    avg_daily = float(daily_sales.mean()) if len(daily_sales) else 0.0
    sd_daily = float(daily_sales.std(ddof=1)) if len(daily_sales) > 1 else 0.0
    return avg_daily, sd_daily


def safety_stock(z, sd_daily, lead_time):
    return float(z * sd_daily * np.sqrt(lead_time))


def reorder_point(avg_daily, lead_time, ss):
    return float(avg_daily * lead_time + ss)


def annual_demand_estimate(avg_daily):
    """Permintaan tahunan (D): rata-rata historis x 365."""
    return avg_daily * 365


def eoq_costs(annual_demand, order_cost, holding_cost):
    """Mengembalikan (eoq, n_order, t_order, oc, hc, tc); NaN bila input belum lengkap."""
    if order_cost > 0 and holding_cost > 0 and annual_demand > 0:
        eoq = float(np.sqrt(2 * annual_demand * order_cost / holding_cost))
        n_order = annual_demand / eoq
        t_order = 365 / n_order
        oc = n_order * order_cost
        hc = eoq / 2 * holding_cost
        tc = oc + hc
        return eoq, n_order, t_order, oc, hc, tc
    return (np.nan,) * 6


def stock_status(user_stock, rop):
    if user_stock <= 0:
        return "Stok habis"
    if user_stock <= rop:
        return "Perlu dipesan ulang: stok ≤ ROP"
    return "Aman: stok di atas ROP"


# ---------- KPI ----------
def movement_summary(k_period):
    """Pergerakan stok per kategori dan item dengan stock in/out tertinggi.

    Mengembalikan (flow_cat, top_cat, top_cat_in, top_prod, top_prod_in).
    """
    flow_cat = k_period.groupby(
        ["category", "stock_type_norm"], as_index=False
    ).quantity.sum()
    out_cat = flow_cat[flow_cat.stock_type_norm == "OUT"].sort_values(
        "quantity", ascending=False
    )
    in_cat = flow_cat[flow_cat.stock_type_norm == "IN"].sort_values(
        "quantity", ascending=False
    )
    top_cat = out_cat.iloc[0]["category"] if len(out_cat) else "—"
    top_cat_in = in_cat.iloc[0]["category"] if len(in_cat) else "—"

    flow_prod = (
        k_period.assign(product=product_from_item(k_period.item_name))
        .pivot_table(
            index=["category", "product"],
            columns="stock_type_norm",
            values="quantity",
            aggfunc="sum",
            fill_value=0,
        )
        .reindex(columns=["IN", "OUT"], fill_value=0)
        .reset_index()
    )
    flow_prod["TOTAL"] = flow_prod["IN"] + flow_prod["OUT"]
    top_prod = (
        flow_prod.loc[flow_prod["OUT"].idxmax(), "product"]
        if flow_prod["OUT"].sum() > 0
        else "—"
    )
    top_prod_in = (
        flow_prod.loc[flow_prod["IN"].idxmax(), "product"]
        if flow_prod["IN"].sum() > 0
        else "—"
    )
    return flow_cat, top_cat, top_cat_in, top_prod, top_prod_in


def balance_summary(stock_upto, chosen_categories, selected_item, k_period):
    """Saldo terakhir per SKU dan sisa stok tingkat item (semua ukuran) dan kategori.

    Mengembalikan dict: last_bal, selected_product, selected_category,
    sisa_item, n_size_item, sisa_kategori.
    """
    st_cat = stock_upto[stock_upto.category.isin(chosen_categories)]
    last_rows = st_cat.groupby("item_name").tail(1)
    last_bal = last_rows.set_index("item_name")["stock_after"]

    bal_df = last_rows[["category", "item_name", "stock_after"]].assign(
        product=product_from_item(last_rows.item_name)
    )
    selected_product = product_from_item(pd.Series([selected_item])).iloc[0]
    selected_category = (
        k_period.loc[k_period.item_name == selected_item, "category"].iloc[0]
        if (k_period.item_name == selected_item).any()
        else "—"
    )
    same_item = (bal_df["product"] == selected_product) & (
        bal_df["category"] == selected_category
    )
    return {
        "last_bal": last_bal,
        "selected_product": selected_product,
        "selected_category": selected_category,
        "sisa_item": float(bal_df.loc[same_item, "stock_after"].sum()),
        "n_size_item": int(same_item.sum()),
        "sisa_kategori": float(
            bal_df.loc[bal_df["category"] == selected_category, "stock_after"].sum()
        ),
    }


def deadstock_table(sales, last_bal, end_ts, deadstock_days, chosen_categories):
    """Stok positif dan tidak ada penjualan selama N hari terakhir (sampai end_ts)."""
    recent_start = end_ts - pd.Timedelta(days=int(deadstock_days) - 1)
    sales_cat = sales[
        (sales.date >= recent_start)
        & (sales.date <= end_ts)
        & sales.category.isin(chosen_categories)
    ]
    win_out = sales_cat.groupby("item_name").quantity.sum()
    col_recent = f"Penjualan {deadstock_days} hari terakhir"
    df = pd.DataFrame(
        {
            "Item + ukuran": last_bal.index,
            "Sisa stok terakhir": last_bal.values,
            col_recent: win_out.reindex(last_bal.index).fillna(0).values,
        }
    )
    return df[(df["Sisa stok terakhir"] > 0) & (df[col_recent] == 0)]
