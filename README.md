# Healthcare Analytics & Patient Insights Dashboard

*Dashboard* analitik kesehatan interaktif berbasis **Python, Streamlit, dan Plotly** untuk mengeksplorasi tren penyakit, struktur biaya pengobatan (*billing amount*), profil demografis pasien, serta transparansi kualitas data pada *Healthcare Dataset* (Kaggle).

## Fitur Utama
- **Pipeline Pembersihan Data Ter-audit (`scripts/eda_and_clean.py`):** Validasi 15 kolom skema, penghapusan duplikat eksak, normalisasi teks/kapitalisasi (`Name`), validasi rentang tanggal & *Length of Stay*, deteksi `Billing Amount < 0` serta *outlier* IQR, *feature engineering*, dan ekspor audit JSON (`outputs/cleaning_report.json`).
- **Desain Klinis *Operate Mode* (Impeccable):** Tema terang klinis (`#F8FAFC` / `#FFFFFF`), palet warna ramah buta warna (*colorblind-safe*), angka tabular (`tabular-nums`), dan kepatuhan prinsip persepsi Tufte/Few (sumbu batang dari baseline 0, tanpa 3D, tanpa *pie chart* berlebih).
- **Dashboard 4 Tab dengan Cross-Filtering Global:**
  1. **Tren Penyakit & Operasional:** Tren bulanan/kuartalan/tahunan, distribusi kondisi medis, komposisi jenis admisi (jumlah & 100%), dan hasil tes klinis.
  2. **Analisis Biaya Pengobatan:** *Box/Violin plot* sebaran biaya, perbandingan penyedia asuransi, *heatmap* Kondisi × Jenis Admisi, dan korelasi *Length of Stay* vs *Billing Amount*.
  3. **Perbandingan Demografis:** Piramida usia × gender, *heatmap* prevalensi kondisi × kelompok usia, perbandingan gender, golongan darah, dan matriks peresepan obat.
  4. **Kualitas Data & Eksplorasi:** Ringkasan audit *Before vs After*, histogram distribusi & batas kuartil biaya, catatan etika data sintetis, serta tabel interaktif + unduh CSV terfilter.
- **Ekspor Aset Laporan Otomatis (`scripts/export_report_assets.py`):** Menghasilkan `outputs/insights_summary.json`, 6 grafik PNG resolusi tinggi di `outputs/figures/`, dan draf laporan akademik 5 bab di `docs/LAPORAN_PROJECT.md`.

## Struktur Direktori
```text
VisualData - AmbaSehat/
├── app.py                          # Entry point aplikasi Streamlit
├── PRODUCT.md                      # Konteks produk & pengguna
├── DESIGN.md                       # Sistem desain & token visual
├── requirements.txt                # Dependensi Python
├── README.md                       # Panduan proyek
├── .streamlit/config.toml          # Tema Clinical Light Streamlit
├── assets/styles.css               # Custom CSS (Operate Mode, tabular-nums)
├── data/
│   ├── raw/healthcare_dataset.csv  # Dataset mentah Kaggle
│   └── processed/                  # healthcare_cleaned.parquet
├── src/
│   ├── config.py                   # Konstanta warna, kategori, & formatter
│   ├── data_loader.py              # Pipeline pembersihan & cached loader
│   ├── analytics.py                # KPI, filter, uji statistik & insight
│   ├── charts.py                   # 14 builder grafik Plotly modular
│   └── components.py               # Komponen UI Streamlit
├── scripts/
│   ├── eda_and_clean.py            # CLI pembersihan data & audit JSON
│   └── export_report_assets.py     # CLI ekspor PNG 300 DPI + laporan 5 bab
├── outputs/
│   ├── cleaning_report.json        # Laporan audit before/after
│   ├── insights_summary.json       # Statistik deskriptif & inferensial
│   └── figures/                    # 6 grafik PNG resolusi tinggi
└── docs/
    └── LAPORAN_PROJECT.md          # Draft laporan 5 bab
```

## Akuisisi Dataset
1. Unduh dataset dari Kaggle: `https://www.kaggle.com/datasets/prasad22/healthcare-dataset/data` (atau melalui Kaggle CLI: `kaggle datasets download -d prasad22/healthcare-dataset -p data/raw --unzip`).
2. Pastikan file berada di `data/raw/healthcare_dataset.csv`.
3. Jika file belum tersedia saat aplikasi dibuka, *dashboard* menyediakan panduan langkah dan pengunggah CSV sementara (`st.file_uploader`).

## Instalasi & Menjalankan Proyek

### 1. Setup Virtual Environment & Dependensi
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Jalankan Pipeline Pembersihan Data
```powershell
.\.venv\Scripts\python.exe scripts\eda_and_clean.py
```

### 3. Ekspor Grafik Laporan, Statistik, & Draft Laporan 5 Bab
```powershell
.\.venv\Scripts\python.exe scripts\export_report_assets.py
```

### 4. Jalankan Aplikasi Dashboard Streamlit
```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

## Etika Data & Privasi
Dataset yang digunakan merupakan **data sintetis** yang dibangkitkan dengan pustaka Python `Faker` untuk tujuan akademik dan tidak merepresentasikan rekam medis pasien nyata. Demi prinsip privasi dan agregasi, kolom `Name` tidak pernah ditampilkan pada grafik analitik dan disembunyikan secara *default* pada penjelajah tabel dengan identitas anonim `Patient ID` (`PT-XXXXX`).
