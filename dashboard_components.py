"""Helper tampilan Streamlit/Plotly yang dipakai lintas tab."""

import numpy as np
import streamlit as st


def format_number(x, decimals=2):
    """Format angka gaya Indonesia: 1.234,56. Nilai kosong/tak hingga menjadi '—'."""
    if x is None or not np.isfinite(x):
        return "—"
    return f"{x:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_integer(x):
    """Bulatkan lalu format dengan pemisah ribuan titik: 1.234."""
    if x is None or not np.isfinite(x):
        return "—"
    return f"{int(round(x)):,}".replace(",", ".")


def kpi_card(label, value, note="", vs=26):
    """Kartu KPI: label, nilai (ukuran font `vs` px), dan catatan kecil."""
    st.markdown(
        f'<div class="kpi"><div class="klabel">{label}</div>'
        f'<div class="kvalue" style="font-size:{vs}px">{value}</div>'
        f'<div class="knote">{note}</div></div>',
        unsafe_allow_html=True,
    )


def style_fig(fig, **kw):
    fig.update_layout(
        plot_bgcolor="white", paper_bgcolor="white", font_color="black", **kw
    )
    fig.update_xaxes(color="black", gridcolor="#F1E3D0")
    fig.update_yaxes(color="black", gridcolor="#F1E3D0")
    return fig
