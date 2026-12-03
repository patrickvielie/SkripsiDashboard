# TODOs

## A. Masalah besar (prioritas)

[x] **Judul di Lembar Persetujuan Skripsi (hal. ii) beda topik.** Di sana tertulis *"Perancangan Sistem Prediktif untuk Memprediksi Risiko Keterlambatan Pengiriman pada Rantai Pasok Menggunakan Machine Learning"*. Judul di sampul, kata pengantar, dan surat perusahaan adalah *"…Mengurangi Stockout dan Deadstock pada Perusahaan XYZ"*. Lembar persetujuan perlu diganti.

[x] **Jenis dokumen tidak jelas.** Sampul dan lembar persetujuan masih bertuliskan "PROPOSAL SKRIPSI" ("disetujui untuk diuji"), padahal isinya sudah sampai Bab 4. Sesuaikan dengan template skripsi.

3. **Isi skripsi tidak sama lagi dengan kode di repo:**
   - Skripsi menyebut file `etl_load.py` dan `dashboard_persediaan.py`, dengan `fit_linear` ada di dashboard. Di repo sekarang namanya `extract_transform_load.py`, `forecasting_model.py` (tempat `fit_linear` dan `calc_errors`), dan `dashboard.py`.
   - Screenshot Gambar 4.1 menjalankan `python etl_load2.py`, sedangkan teks menulis `etl_load.py`.
   - Fitur "sumber permintaan tahunan dari hasil forecasting" untuk EOQ sudah dihapus dari kode (lihat TODO.md). Tapi fitur ini masih dijelaskan di 2.2.4, 3.1, 3.3.2, dan 3.6.5. Hapus juga dari teks.
   - Versi pustaka di Tabel 4.2 tidak sama dengan `requirements.txt`: pandas 3.0.6 vs 3.1.1, NumPy 2.5.3 vs 2.5.5, Streamlit 1.65.0 vs 1.67.0. scikit-learn, matplotlib, dan Jupyter juga belum dicantumkan.

4. **Angka contoh regresi linear (hal. 24) saling bertentangan.**
   - ΣX ditulis 2.062.465 di pembilang, tapi 2.061.465 di bagian lain. Yang benar 2.061.465 (= 2030×2031/2).
   - Penyebutnya tertulis "2030 ∗ 279 − 536455", ini rusak. Seharusnya 2030 × 2.790.536.455 − (2.061.465)².
   - Dengan ΣXY = 6.006.083, hasil b sekitar 0,0078 dan a jadi negatif, bukan b = 0,000075. Kalau dihitung balik, b = 0,000075 hanya muncul bila ΣXY ≈ 600.654 (kemungkinan kelebihan satu digit). Hitung ulang ΣXY dari data.

5. **Stockout tidak pernah terjadi di data.** Di 4.1.4 `is_stockout_flag` bernilai 0 di semua baris. Padahal stockout adalah masalah utama di Bab 1. Ini harus dibahas tegas di subbab keterbatasan, dan subbab itu belum ada padahal sudah dirujuk.

6. **Evaluasi model dilakukan in-sample.** MAE, RMSE, dan MASE dihitung pada data yang sama dengan data yang dipakai untuk membentuk persamaan regresi. Di 1.6 kamu justru membandingkan dengan Anggrawan yang memakai split 12/3. Sebaiknya pakai data latih/uji, atau minimal akui ini sebagai keterbatasan.

## B. Inkonsistensi isi
- **Tingkat deadstock berbeda-beda:** di 3.4 "per item", di Tujuan 4 dan dashboard 3.6.5 "per SKU". Definisi operasional deadstock (berapa hari tanpa penjualan) juga belum ada di Bab 2/3.
- **Kategori kosong 407 sel, yang dipulihkan 309.** Sisa 98 tidak dijelaskan nasibnya (3.3.2, Tabel 4.6). Item kosong 409 vs dikeluarkan 397 dan quantity kosong 444 vs dikeluarkan 382 juga perlu penjelasan (kemungkinan tumpang tindih dengan duplikat).
- **Hasil UAT tidak cocok dengan rancangan:** UAT menguji "unggah data secara manual", tapi fitur upload tidak dijelaskan di Bab 3. Bab 4.1.1 bilang ETL dijalankan lewat terminal.
- **Angka mockup Gambar 3.6 tidak sama dengan Bab 4:** total penjualan 69.787 vs 67.134 unit. Ganti screenshot setelah data final.
- **Istilah tercampur:** "stock out" (transaksi keluar) dengan "stockout" (kehabisan stok), juga "deadstock" / "dead stock" / "stok mati". Sebaiknya seragamkan atau beri glosarium.
- **Penomoran persamaan acak:** MAE (2.19) muncul sebelum MASE (2.17) dan RMSE (2.18).
- **Kalimat contoh di 2.2.5.1 terbalik:** "hari tanpa penjualan dihitung nol agar rata-rata dan variasi *tidak terlalu besar*". Memasukkan hari nol justru membuat rata-rata lebih kecil, jadi alasan yang benar adalah agar estimasi tidak bias ke atas.
- **Fitted value dipotong ke 0** di kode (`np.maximum`), tapi rumus di 2.2.3 tidak menyebutkannya.

## C. Struktur dan format
- **Lembar persetujuan perusahaan:** tanda tangan bertuliskan "Plai Management", padahal ada janji nama perusahaan disamarkan. Surat bertanggal "9 Oktober" tanpa tahun, sedangkan persetujuan dosen 19 September 2026.
- **"Jakarta,...2026"** di Kata Pengantar belum diisi.
- **Abstrak tidak ada.**
- **Hasil UAT (hal. iv–vi)** ada di halaman awal. Seharusnya dipindah ke Bab 4 Pengujian. Respondennya cuma 1, dan ada jawaban "website sedikit rumit untuk orang awam", jadi perlu dibahas.
- **2.1.5 Key Performance Indicator** hanya judul, isinya kosong.
- **2.2.2 Star Schema** muncul dua kali (hal. 21 dan 22).
- **Daftar Isi:**
  - 2.2.9 Waterfall dan 2.3 Tahapan Penelitian belum masuk.
  - Bab 4 belum masuk.
  - Halaman Referensi tertulis 61, aslinya 70.
- **Daftar Gambar:**
  - Masih ada "Error! Bookmark not defined."
  - Nomornya bergeser: Star Schema 3.2 → 3.3, Use Case 3.3 → 3.4, Activity 3.4 → 3.5.
  - Mockup tercatat dua bagian, padahal di isi hanya satu gambar.
  - Gambar 2.1 dan Gambar 4.x belum tercantum.
- **Daftar Tabel:** baru berisi Tabel 1.1. Tabel 4.11 tidak punya caption.
- **Referensi:**
  - [26] dikutip di 2.2.9, tapi daftar referensi hanya sampai [24].
  - [11] judulnya nama file ("12.+Penerapan+BI…REVISI-3").
  - Penulis [17], [19], dan [21] rusak (afiliasi atau nama jurnal masuk sebagai penulis).
  - [8] (iklim Bandung) dan [10] (dashboard rumah sakit) kurang relevan untuk klaim yang dikutip.
- **Typo dan pembulatan:**
  - "ML" di Batasan 1.3 seharusnya "M-L".
  - "Struktur Struktur" di 3.4.
  - Titik ganda ".." di beberapa tempat.
  - 14.616.000/308 = 47.455,8, jadi dibulatkan Rp47.456.
- **Anggrawan dkk.:** disebut "15 periode", padahal datanya harian selama 15 bulan.

## D. Bagian Bab 4 yang belum ada
- Sisa 4.1.5: Tabel 4.12 dan Gambar 4.3 (`calc_errors`) sudah dirujuk tapi belum dibuat.
- Implementasi EOQ, ROP, dan safety stock.
- Implementasi dashboard (screenshot final).
- Pengujian:
  - black box testing
  - validasi hasil sistem terhadap perhitungan manual di Bab 2 (contoh Jog Crew XXL: MAE 0,43676, SS 2,84, ROP 4,70, EOQ 28,61)
  - UAT
- Pembahasan hasil forecasting untuk seluruh SKU, misalnya sebaran MASE.
- Jawaban untuk tiap rumusan masalah.
- Subbab keterbatasan penelitian.
- Bab 5 (Kesimpulan dan Saran) juga belum ada.

Angka-angka lain sudah saya cek dan semuanya konsisten: 50.921, 48.927, 3.938/44.989, 93.916, 67.134, 2.030 hari, 625.240 / 92,8%, 85 produk, 308 SKU, 14 ukuran, serta perhitungan EOQ, SS, ROP, MAE, MASE, dan RMSE di Bab 2.