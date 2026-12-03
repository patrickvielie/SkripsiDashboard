"""Halaman login sederhana untuk dashboard (satu akun).

Username dan password dibaca dari .streamlit/secrets.toml (bagian [login]),
sehingga tidak ditulis di dalam kode program. Berkas tersebut tidak ikut
masuk ke git (lihat .gitignore).
"""
import hmac

import streamlit as st


def _credentials():
    """Ambil (username, password) dari secrets.toml; None bila belum diatur."""
    try:
        login = st.secrets["login"]
        return str(login["username"]), str(login["password"])
    except Exception:
        return None


def require_login():
    """Tampilkan form login dan hentikan halaman sampai pengguna berhasil masuk."""
    if st.session_state.get("logged_in"):
        return

    creds = _credentials()
    _, center, _ = st.columns([1, 1.2, 1])
    with center:
        st.title("Masuk")
        st.caption("Dashboard Persediaan & Forecasting")
        if creds is None:
            st.error(
                "Akun belum diatur. Buat berkas `.streamlit/secrets.toml` berisi bagian "
                "`[login]` dengan `username` dan `password`, lalu muat ulang halaman."
            )
            st.stop()

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Masuk", width="stretch")

        if submitted:
            valid_user, valid_pass = creds
            # compare_digest: perbandingan yang tidak membocorkan informasi lewat waktu proses
            # dibandingkan sebagai bytes agar huruf non-ASCII tidak menimbulkan error
            ok_user = hmac.compare_digest(username.strip().encode(), valid_user.encode())
            ok_pass = hmac.compare_digest(password.encode(), valid_pass.encode())
            if ok_user and ok_pass:
                st.session_state["logged_in"] = True
                st.session_state["login_user"] = valid_user
                st.rerun()
            else:
                st.error("Username atau password salah.")
    st.stop()


def logout_button():
    """Tampilkan nama pengguna dan tombol keluar di sidebar."""
    st.caption(f"Masuk sebagai **{st.session_state.get('login_user', '')}**")
    if st.button("Keluar", width="stretch"):
        for key in ("logged_in", "login_user"):
            st.session_state.pop(key, None)
        st.rerun()
