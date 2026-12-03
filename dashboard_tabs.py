"""Isi tiap tab dashboard. Semua nilai dihitung di dashboard.py dan diterima sebagai argumen."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import CHART_COLORS, IN_COLOR, LINE_ACTUAL, LINE_FIT, OUT_COLOR
from dashboard_components import format_integer, format_number, kpi_card, style_fig


def render_kpi(*, start_date, end_date, selected_item, user_stock, avg_stock_selected,
               stock_in_sel, stock_out_sel, sisa_item, selected_product, n_size_item,
               sisa_kategori, selected_category, k_period, deadstock_df, deadstock_days,
               top_cat_in, top_cat, top_prod_in, top_prod, s_period, flow_cat):
    st.subheader("Ringkasan KPI persediaan")
    st.caption(f"Periode analisis: {start_date:%d %b %Y} – {end_date:%d %b %Y}. "
               f"Baris pertama mengikuti SKU terpilih; baris kedua mengikuti item dan kategori dari SKU terpilih; "
               f"baris ketiga mengikuti kategori yang dipilih di sidebar.")
    a, b, c, d = st.columns(4)
    with a: kpi_card("Sisa stok SKU", format_number(user_stock, 2), f"{selected_item} • per {end_date:%d %b %Y}")
    with b: kpi_card("Rata-rata stok", format_number(avg_stock_selected, 1), "Rata-rata saldo stok SKU terpilih")
    with c: kpi_card("Stock in", format_integer(stock_in_sel), "Unit masuk SKU terpilih")
    with d: kpi_card("Stock out", format_integer(stock_out_sel), "Unit keluar SKU terpilih")
    e, f, g, h = st.columns(4)
    with e: kpi_card("Sisa stok item", format_integer(sisa_item), f"{selected_product} • {n_size_item} ukuran dijumlahkan")
    with f: kpi_card("Sisa stok kategori", format_integer(sisa_kategori), f"Kategori {selected_category} • semua SKU dijumlahkan")
    with g: kpi_card("Jumlah item + ukuran", format_integer(k_period.item_name.nunique()), "SKU pada kategori terpilih")
    with h: kpi_card("Indikator risiko deadstock", format_integer(len(deadstock_df)), f"Stok positif tanpa penjualan {deadstock_days} hari")
    i, j, k, l = st.columns(4)
    with i: kpi_card("Kategori stock in tertinggi", top_cat_in, "Berdasarkan total unit masuk", vs=18)
    with j: kpi_card("Kategori stock out tertinggi", top_cat, "Berdasarkan total unit keluar", vs=18)
    with k: kpi_card("Item stock in tertinggi", top_prod_in, "Semua ukuran dijumlahkan", vs=14)
    with l: kpi_card("Item stock out tertinggi", top_prod, "Semua ukuran dijumlahkan", vs=14)
    st.caption("Sisa stok item dan kategori dihitung dari saldo terakhir (Stock Balance After) setiap SKU pada data, "
               "bukan dari stok yang diinput pengguna.")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Penjualan per kategori")
        cat_sales = s_period.groupby("category", as_index=False).quantity.sum().sort_values("quantity", ascending=False)
        fig = px.bar(cat_sales, x="category", y="quantity", color="category", color_discrete_sequence=CHART_COLORS,
                     labels={"category": "Kategori", "quantity": "Unit terjual"})
        style_fig(fig, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown("#### Item dengan penjualan tertinggi")
        top_sales = s_period.groupby("item_name").quantity.sum().nlargest(10).sort_values()
        fig = px.bar(x=top_sales.values, y=top_sales.index, orientation="h", color=top_sales.values,
                     color_continuous_scale=["#FED7AA", "#EA580C"], labels={"x": "Unit terjual", "y": "Item"})
        style_fig(fig, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
    left, right = st.columns(2)
    with left:
        st.markdown("#### Pergerakan stok per kategori")
        fig = px.bar(flow_cat, x="category", y="quantity", color="stock_type_norm", barmode="group",
                     color_discrete_map={"IN": IN_COLOR, "OUT": OUT_COLOR},
                     labels={"category": "Kategori", "quantity": "Unit", "stock_type_norm": "Jenis"})
        style_fig(fig)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown("#### Indikator awal risiko deadstock")
        if deadstock_df.empty:
            st.success("Tidak ada item yang memenuhi indikator pada periode ini.")
        else:
            st.dataframe(deadstock_df.sort_values("Sisa stok terakhir", ascending=False),
                         use_container_width=True, hide_index=True)
            st.caption("Indikator awal: stok positif dan tidak ada penjualan selama periode yang dipilih.")


def render_forecast(*, selected_item, start_date, end_date, avg_daily, mae, rmse, mase,
                    all_days, H, y_vals, fitted, future):
    st.subheader("Forecasting regresi linear dari data penjualan harian")
    st.markdown(f"**SKU:** {selected_item}  \n**Periode historis:** {start_date:%d %b %Y} – {end_date:%d %b %Y}")
    m1, m2, m3, m4 = st.columns(4)
    with m1: st.metric("Rata-rata demand harian", f"{format_number(avg_daily, 3)}")
    with m2: st.metric("MAE", format_number(mae, 5))
    with m3: st.metric("RMSE", format_number(rmse, 5))
    with m4: st.metric("MASE", format_number(mase, 5))
    if pd.isna(mae):
        st.caption("Metrik akurasi tidak tersedia: data historis lebih pendek dari horizon forecast.")
    else:
        st.caption(f"MAE, RMSE, MASE dihitung dengan backtest pada {H} hari terakhir "
                   f"(model dilatih pada data sebelumnya).")

    future_dates = pd.date_range(all_days[-1] + pd.Timedelta(days=1), periods=H, freq="D")
    fig = go.Figure()
    fig.add_scatter(x=all_days, y=y_vals, name="Penjualan aktual", mode="lines",
                    line=dict(color=LINE_ACTUAL, width=1), opacity=0.3)
    fig.add_scatter(x=all_days, y=pd.Series(y_vals).rolling(7, min_periods=1).mean(),
                    name="Rata-rata bergerak 7 hari", mode="lines", line=dict(color=LINE_ACTUAL, width=2))
    fig.add_scatter(x=all_days, y=fitted, name="Fitted regresi linear", line=dict(color=LINE_FIT))
    fig.add_scatter(x=future_dates, y=future, name="Prediksi", line=dict(color=LINE_FIT, dash="dash"))
    fig.update_layout(xaxis_title="Tanggal", yaxis_title="Unit per hari", hovermode="x unified")
    style_fig(fig)
    st.plotly_chart(fig, use_container_width=True)

    forecast_table = pd.DataFrame({"Tanggal": future_dates.strftime("%Y-%m-%d"), "Prediksi penjualan (unit)": future})
    st.dataframe(forecast_table, use_container_width=True, hide_index=True)
    if H > 365:
        monthly = (forecast_table.assign(Bulan=forecast_table["Tanggal"].dt.to_period("M").astype(str))
                   .groupby("Bulan", as_index=False)["Prediksi penjualan (unit)"].sum())
        st.markdown("#### Ringkasan prediksi per bulan")
        st.dataframe(monthly, use_container_width=True, hide_index=True)


def render_eoq(*, selected_item, ss, z, service_level, rop, lead_time, eoq, user_stock, status,
               current_stock_selected, daily_sales, avg_daily, sd_daily, H, annual_demand,
               order_cost, holding_cost, n_order, t_order, oc, hc, tc):
    st.subheader("Perhitungan persediaan untuk SKU terpilih")
    st.write(f"**SKU:** {selected_item}")
    a, b, c, d = st.columns(4)
    with a: kpi_card("Safety Stock", f"{format_number(ss, 2)} unit", f"z={z}; tingkat layanan {service_level:.1%}")
    with b: kpi_card("Reorder Point", f"{format_number(rop, 2)} unit", f"Lead time {lead_time} hari")
    with c: kpi_card("EOQ", f"{format_number(eoq, 2)} unit" if np.isfinite(eoq) else "Belum dihitung", "Butuh biaya S dan H")
    with d: kpi_card("Stok saat ini", format_number(user_stock, 2), status)

    if user_stock <= 0:
        st.error("Stok saat ini nol. Periksa catatan stok dan kebutuhan pengadaan.")
    elif user_stock <= rop:
        st.warning(f"Stok ({format_number(user_stock, 2)}) berada pada/di bawah ROP ({format_number(rop, 2)}). Produk perlu dipesan ulang.")
    else:
        st.success(f"Stok ({format_number(user_stock, 2)}) masih di atas ROP ({format_number(rop, 2)}). Produk masih aman.")
    if np.isfinite(current_stock_selected) and abs(user_stock - current_stock_selected) > 1e-9:
        st.info(f"Stok yang Anda input ({format_number(user_stock, 0)}) berbeda dari saldo terakhir pada data ({format_number(current_stock_selected, 0)}).")

    detail = pd.DataFrame({
        "Parameter": ["Total penjualan historis SKU", "Jumlah hari pengamatan", "Rata-rata demand harian (d)",
                      "Standar deviasi sampel demand harian (s)", "Lead time (hari)", "Tingkat layanan", "Z-score",
                      "Safety Stock", "ROP", "Horizon forecast (hari)", "Permintaan tahunan estimasi (D)",
                      "Biaya pemesanan per order (S)", "Biaya simpan per unit/tahun (H)", "EOQ",
                      "Frekuensi pemesanan per tahun (N)", "Jarak antar pemesanan (hari, T)",
                      "Biaya pemesanan tahunan (OC)", "Biaya penyimpanan tahunan (HC)", "Total biaya persediaan (TC)"],
        "Nilai": [float(daily_sales.sum()), float(len(daily_sales)), avg_daily, sd_daily, float(lead_time),
                  float(service_level), z, ss, rop, float(H), annual_demand, order_cost, holding_cost, eoq,
                  n_order, t_order, oc, hc, tc]})
    st.dataframe(detail, use_container_width=True, hide_index=True)
