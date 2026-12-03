"""Konstanta bersama dashboard: path database, palet warna, tabel z-score."""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = "dw_persediaan.db"
DB_PATH = os.path.join(BASE_DIR, DB_DEFAULT)
CSS_PATH = os.path.join(BASE_DIR, "dashboard_style.css")

# ---------- colour palette ----------
BG_TOP, BG_MID, BG_BOT = "#FFF6EA", "#FFFFFF", "#FFF0DC"
SIDEBAR_TOP, SIDEBAR_BOT = "#FFE2BF", "#FFEFD9"
CARD_BORDER = "#F3D3A8"
CARD_SHADOW = "rgba(180,95,20,.10)"
ACCENT = "#EA580C"
INPUT_BORDER = "#E9BF8E"
CHART_COLORS = ["#EA580C", "#0D9488", "#CA8A04", "#7C3AED", "#E11D48"]
LINE_ACTUAL, LINE_FIT = "#EA580C", "#0F766E"
IN_COLOR, OUT_COLOR = "#0D9488", "#E11D48"

# nilai yang disubstitusikan ke dashboard_style.css (placeholder $NAMA)
CSS_PALETTE = {
    "BG_TOP": BG_TOP,
    "BG_MID": BG_MID,
    "BG_BOT": BG_BOT,
    "SIDEBAR_TOP": SIDEBAR_TOP,
    "SIDEBAR_BOT": SIDEBAR_BOT,
    "CARD_BORDER": CARD_BORDER,
    "CARD_SHADOW": CARD_SHADOW,
    "ACCENT": ACCENT,
    "INPUT_BORDER": INPUT_BORDER,
}

Z_TABLE = {0.90: 1.282, 0.95: 1.645, 0.975: 1.960, 0.99: 2.326}
DEFAULT_SKU = 'Unisex "Jog Crew" T-shirt in Jet Black - XXL'

# ---------- sidebar "Tentang" ----------
# PDF buku panduan diunduh dari bagian Tentang.
ABOUT_NAME = "Patrick Vielie"
ABOUT_NIM = "825230139"
ABOUT_PROGRAM = "Sistem Informasi, Fakultas Teknologi Informasi, Universitas Tarumanagara"
ABOUT_TEXT = (
    "Dashboard ini dibuat sebagai bagian dari skripsi berjudul *Sistem Prediksi "
    "Penjualan Berbasis Regresi Linear dan Rekomendasi Pemesanan untuk Mengurangi "
    "Stockout dan Deadstock pada Perusahaan Pakaian Olahraga*."
)
ABOUT_PDF_PATH = os.path.join(BASE_DIR, "docs", "BukuManual.pdf")
ABOUT_PDF_LABEL = "Unduh Buku Panduan (PDF)"
