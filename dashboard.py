import os
from string import Template

import numpy as np
import pandas as pd
import streamlit as st

import auth
import data_access
import inventory_calculations as inventory
from config import (
    ABOUT_NAME,
    ABOUT_NIM,
    ABOUT_PDF_LABEL,
    ABOUT_PDF_PATH,
    ABOUT_PROGRAM,
    ABOUT_TEXT,
    CSS_PALETTE,
    CSS_PATH,
    DB_PATH,
    DEFAULT_SKU,
    Z_TABLE,
)
from forecasting_model import backtest_linear, fit_linear
from dashboard_tabs import render_eoq, render_forecast, render_kpi

st.set_page_config(
    page_title="Dashboard Persediaan & Forecasting", page_icon="", layout="wide"
)

with open(CSS_PATH, encoding="utf-8") as _f:
    st.markdown(
        f"<style>\n{Template(_f.read()).substitute(CSS_PALETTE)}\n</style>",
        unsafe_allow_html=True,
    )

auth.require_login()  # halaman berhenti di sini sampai pengguna berhasil login

st.title("Dashboard Persediaan & Forecasting")


@st.cache_data(show_spinner=False)
def load_stock(db_path, mtime):
    return data_access.read_stock(db_path)


@st.cache_data(show_spinner=False)
def load_sales(db_path, mtime):
    return data_access.read_sales(db_path)


# ---------- ambil database ----------
try:
    if not os.path.exists(DB_PATH):
        with st.spinner("Menyiapkan database persediaan untuk pertama kali..."):
            data_access.ensure_database(DB_PATH)
    stock = load_stock(DB_PATH, os.path.getmtime(DB_PATH))
    sales = load_sales(DB_PATH, os.path.getmtime(DB_PATH))
except Exception as e:
    st.error(
        f"Database tidak bisa disiapkan atau dibaca: {e}. "
        "Jalankan ulang ETL: `python extract_transform_load.py StockData.csv`."
    )
    st.stop()
if stock.empty:
    st.error("Database kosong. Jalankan ulang ETL dengan file yang benar.")
    st.stop()
if sales.empty:
    st.error(
        "Data penjualan (jenis transaksi Sale pada Fact_Inventory) kosong. Jalankan ulang ETL: `python extract_transform_load.py StockData.csv`."
    )
    st.stop()

# ---------- sidebar: parameter ----------
with st.sidebar:
    auth.logout_button()
    st.divider()
    st.subheader("Parameter forecasting")
    forecast_horizon = st.number_input(
        "Horizon forecast (hari)", min_value=1, max_value=365, value=30, step=1
    )
    st.subheader("Parameter ROP & Safety Stock")
    lead_time = st.number_input(
        "Lead time (hari)", min_value=1, max_value=365, value=7, step=1
    )
    service_level = st.selectbox(
        "Tingkat layanan",
        [0.90, 0.95, 0.975, 0.99],
        index=1,
        format_func=lambda v: f"{v:.1%}",
    )
    z = Z_TABLE[service_level]
    deadstock_days = st.number_input(
        "Periode tanpa penjualan untuk indikator deadstock (hari)",
        min_value=30,
        max_value=730,
        value=90,
        step=30,
    )
    st.subheader("Parameter EOQ")
    order_cost = st.number_input(
        "Biaya pemesanan per order (S)", min_value=0.0, value=200000.0, step=10000.0
    )
    holding_cost = st.number_input(
        "Biaya simpan per unit per tahun (H)", min_value=0.0, value=47455.0, step=1000.0
    )

    st.divider()
    # irisan rentang tanggal data stok dan data penjualan
    min_date = max(stock.date.min(), sales.date.min()).date()
    max_date = min(stock.date.max(), sales.date.max()).date()

start_date, end_date = min_date, max_date
start_ts, end_ts = pd.Timestamp(start_date), pd.Timestamp(end_date)

k_period = stock[(stock.date >= start_ts) & (stock.date <= end_ts)].copy()
s_range = sales[(sales.date >= start_ts) & (sales.date <= end_ts)].copy()
if k_period.empty:
    st.warning("Tidak ada transaksi dalam rentang tanggal ini.")
    st.stop()

with st.sidebar:
    categories = sorted(k_period.category.unique())
    chosen_categories = st.multiselect("Kategori", categories, default=categories)
    k_period = k_period[k_period.category.isin(chosen_categories)].copy()
    available_items = sorted(
        set(k_period.item_name)
        & set(s_range[s_range.category.isin(chosen_categories)].item_name)
    )
    if not available_items:
        available_items = sorted(k_period.item_name.unique())
    if not available_items:
        st.warning("Pilih minimal satu kategori yang memiliki transaksi.")
        st.stop()
    selected_item = st.selectbox(
        "Item + ukuran (SKU)",
        available_items,
        index=(
            available_items.index(DEFAULT_SKU) if DEFAULT_SKU in available_items else 0
        ),
    )

# demand = baris Sale (agregasi Stock Out per tanggal & SKU); baris Stock In/Out dipakai untuk KPI pergerakan stok
s_period = s_range[s_range.category.isin(chosen_categories)].copy()
if s_period.empty:
    st.warning("Tidak ada transaksi penjualan pada rentang tanggal dan kategori ini.")
    st.stop()

# saldo terakhir per item sampai end_date (urutan sudah date, mid)
stock_upto = stock[stock.date <= end_ts]
latest_stock = (
    stock_upto.groupby("item_name").tail(1).set_index("item_name")["stock_after"]
)
current_stock_selected = float(latest_stock.get(selected_item, np.nan))
sel_rows = stock_upto[stock_upto.item_name == selected_item]
avg_stock_selected = float(sel_rows["stock_after"].mean()) if len(sel_rows) else np.nan

with st.sidebar:
    st.subheader("Stok saat ini (input pengguna)")
    user_stock = st.number_input(
        "Jumlah stok saat ini untuk SKU terpilih",
        min_value=0.0,
        step=1.0,
        value=(
            float(current_stock_selected)
            if np.isfinite(current_stock_selected)
            else 0.0
        ),
        key=f"stok_{selected_item}",
    )
    st.caption(
        f"Nilai awal = saldo terakhir pada data per {end_date:%d %b %Y}. Ubah jika stok fisik berbeda."
    )

    # ---------- tentang penulis & unduh PDF ----------
    st.divider()
    st.subheader("Tentang")
    st.markdown(f"**{ABOUT_NAME}**  \nNIM {ABOUT_NIM}  \n{ABOUT_PROGRAM}")
    st.caption(ABOUT_TEXT)
    if os.path.isfile(ABOUT_PDF_PATH):
        with open(ABOUT_PDF_PATH, "rb") as _pdf:
            st.download_button(
                ABOUT_PDF_LABEL,
                data=_pdf.read(),
                file_name=os.path.basename(ABOUT_PDF_PATH),
                mime="application/pdf",
                width="stretch",
            )
    else:
        st.caption("Buku panduan belum tersedia.")

# ---------- deret harian, forecasting, ROP, EOQ ----------
all_days = pd.date_range(start_ts, end_ts, freq="D")
sel_sales = s_period[s_period.item_name == selected_item]
daily_sales = (
    sel_sales.groupby("date")["quantity"]
    .sum()
    .reindex(all_days, fill_value=0)
    .astype(float)
)
y_vals, H = daily_sales.values, int(forecast_horizon)

fitted, future, intercept, slope = fit_linear(y_vals, H)
mae, rmse, mase = backtest_linear(y_vals, H)  # holdout: H hari terakhir

avg_daily, sd_daily = inventory.demand_stats(daily_sales)
ss = inventory.safety_stock(z, sd_daily, lead_time)
rop = inventory.reorder_point(avg_daily, lead_time, ss)
annual_demand = inventory.annual_demand_estimate(avg_daily)
eoq, n_order, t_order, oc, hc, tc = inventory.eoq_costs(
    annual_demand, order_cost, holding_cost
)
status = inventory.stock_status(user_stock, rop)

# ---------- KPI ----------
k_sel = k_period[k_period.item_name == selected_item]
stock_in_sel = float(k_sel.loc[k_sel.stock_type_norm == "IN", "quantity"].sum())
stock_out_sel = float(k_sel.loc[k_sel.stock_type_norm == "OUT", "quantity"].sum())

# kategori & item dengan pergerakan tertinggi (stock in dan stock out ditampilkan terpisah, subbab 3.6.3 & 3.6.4)
flow_cat, top_cat, top_cat_in, top_prod, top_prod_in = inventory.movement_summary(
    k_period
)

# sisa stok pada tingkat item (semua ukuran) dan kategori (subbab 3.6.1)
bal = inventory.balance_summary(stock_upto, chosen_categories, selected_item, k_period)

# deadstock: stok positif & tidak ada penjualan selama N hari terakhir (sampai end_date)
deadstock_df = inventory.deadstock_table(
    sales, bal["last_bal"], end_ts, deadstock_days, chosen_categories
)

# ---------- tabs ----------
t1, t2, t3 = st.tabs(["Ringkasan KPI", "Forecasting", "EOQ / ROP / Safety Stock"])

with t1:
    render_kpi(
        start_date=start_date,
        end_date=end_date,
        selected_item=selected_item,
        user_stock=user_stock,
        avg_stock_selected=avg_stock_selected,
        stock_in_sel=stock_in_sel,
        stock_out_sel=stock_out_sel,
        sisa_item=bal["sisa_item"],
        selected_product=bal["selected_product"],
        n_size_item=bal["n_size_item"],
        sisa_kategori=bal["sisa_kategori"],
        selected_category=bal["selected_category"],
        k_period=k_period,
        deadstock_df=deadstock_df,
        deadstock_days=deadstock_days,
        top_cat_in=top_cat_in,
        top_cat=top_cat,
        top_prod_in=top_prod_in,
        top_prod=top_prod,
        s_period=s_period,
        flow_cat=flow_cat,
    )

with t2:
    render_forecast(
        selected_item=selected_item,
        start_date=start_date,
        end_date=end_date,
        avg_daily=avg_daily,
        mae=mae,
        rmse=rmse,
        mase=mase,
        all_days=all_days,
        H=H,
        y_vals=y_vals,
        fitted=fitted,
        future=future,
    )

with t3:
    render_eoq(
        selected_item=selected_item,
        ss=ss,
        z=z,
        service_level=service_level,
        rop=rop,
        lead_time=lead_time,
        eoq=eoq,
        user_stock=user_stock,
        status=status,
        current_stock_selected=current_stock_selected,
        daily_sales=daily_sales,
        avg_daily=avg_daily,
        sd_daily=sd_daily,
        H=H,
        annual_demand=annual_demand,
        order_cost=order_cost,
        holding_cost=holding_cost,
        n_order=n_order,
        t_order=t_order,
        oc=oc,
        hc=hc,
        tc=tc,
    )
