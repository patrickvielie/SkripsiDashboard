"""Fungsi forecasting bersama untuk dashboard (Streamlit) dan notebook evaluasi.

Satu sumber kebenaran: dashboard dan notebook mengimpor fungsi yang sama, sehingga
angka di skripsi sama dengan angka di dashboard. Data dibaca lewat data_access.py.
"""

import numpy as np
import pandas as pd


# ---------- data ----------
def daily_series(sales, item_name, start=None, end=None):
    """Deret penjualan harian satu SKU; hari tanpa transaksi diisi 0."""
    start = pd.Timestamp(start) if start is not None else sales["date"].min()
    end = pd.Timestamp(end) if end is not None else sales["date"].max()
    days = pd.date_range(start, end, freq="D")
    s = sales[sales.item_name == item_name].groupby("date")["quantity"].sum()
    return s.reindex(days, fill_value=0).astype(float)


# ---------- model ----------
def fit_linear(y, horizon):
    """Regresi linear tren terhadap indeks waktu.

    Mengembalikan (fitted, future, intercept, slope). Nilai negatif dipotong ke 0.
    """
    y = np.asarray(y, dtype=float)
    x = np.arange(1, len(y) + 1, dtype=float)
    if len(y) == 0:
        return np.array([]), np.zeros(horizon), np.nan, np.nan
    if len(y) < 2 or np.std(y) == 0:
        a, b = float(np.mean(y)), 0.0
        fitted = np.full(len(y), a)
        future = np.full(horizon, a)
    else:
        b, a = np.polyfit(x, y, 1)
        fitted = a + b * x
        future = a + b * np.arange(len(y) + 1, len(y) + horizon + 1, dtype=float)
    return np.maximum(fitted, 0), np.maximum(future, 0), float(a), float(b)


# ---------- metrik ----------
def calc_errors(actual, fitted, scale_series=None):
    """MAE, RMSE, MASE.

    Skala MASE = rata-rata |selisih| naive satu langkah. Secara default dihitung dari
    `actual`; untuk evaluasi holdout isi `scale_series` dengan data latih agar skala
    tidak bocor dari data uji.
    """
    actual, fitted = np.asarray(actual, float), np.asarray(fitted, float)
    if len(actual) == 0:
        return np.nan, np.nan, np.nan
    e = actual - fitted
    mae = float(np.mean(np.abs(e)))
    rmse = float(np.sqrt(np.mean(e**2)))
    ref = np.asarray(actual if scale_series is None else scale_series, float)
    scale = float(np.mean(np.abs(np.diff(ref)))) if len(ref) > 1 else np.nan
    mase = mae / scale if np.isfinite(scale) and scale > 0 else np.nan
    return mae, rmse, mase


def time_split(y, horizon):
    """Pisah berdasarkan waktu: (latih, uji) dengan `horizon` hari terakhir sebagai data uji."""
    y = np.asarray(y, float)
    if horizon < 1 or horizon >= len(y):
        raise ValueError("horizon harus >= 1 dan lebih pendek dari panjang deret")
    return y[:-horizon], y[-horizon:]


def backtest_linear(y, horizon):
    """Evaluasi holdout regresi linear: latih pada data sebelum `horizon` hari terakhir,
    prediksi `horizon` hari itu, bandingkan dengan penjualan aktual.

    Mengembalikan (MAE, RMSE, MASE); NaN jika deret terlalu pendek untuk dipisah.
    """
    try:
        train, test = time_split(y, horizon)
    except ValueError:
        return np.nan, np.nan, np.nan
    return calc_errors(test, fit_linear(train, horizon)[1], scale_series=train)
