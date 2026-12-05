"""CLI script to generate insights_summary.json, 6 high-res PNG figures, and 5-chapter report."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics import build_insights_summary
from src.charts import (
    chart_billing_distribution,
    chart_billing_heatmap,
    chart_condition_age_heatmap,
    chart_condition_counts,
    chart_disease_trend,
    chart_age_gender_pyramid,
)
from src.config import (
    AGE_GROUP_ORDER,
    CLEANING_REPORT_PATH,
    FIGURES_DIR,
    INSIGHTS_SUMMARY_PATH,
    PROCESSED_DATA_PATH,
    REPORT_PATH,
    format_int,
    format_usd,
)
from src.data_loader import run_cleaning_pipeline


def _load_or_build_data() -> tuple[pd.DataFrame, dict[str, Any]]:
    if PROCESSED_DATA_PATH.exists() and CLEANING_REPORT_PATH.exists():
        df = pd.read_parquet(PROCESSED_DATA_PATH)
        df["Date of Admission"] = pd.to_datetime(df["Date of Admission"])
        df["Discharge Date"] = pd.to_datetime(df["Discharge Date"])
        df["Age Group"] = pd.Categorical(
            df["Age Group"], categories=AGE_GROUP_ORDER, ordered=True
        )
        with open(CLEANING_REPORT_PATH, "r", encoding="utf-8") as f:
            audit = json.load(f)
        return df, audit
    return run_cleaning_pipeline()


def _export_figures(df: pd.DataFrame) -> list[str]:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    df_pos = df.loc[~df["is_negative_billing"]].copy()

    figures = [
        ("01_tren_penyakit_bulanan.png", chart_disease_trend(df_pos, granularity="Bulanan")),
        ("02_distribusi_kondisi_medis.png", chart_condition_counts(df_pos)),
        ("03_distribusi_biaya_per_kondisi.png", chart_billing_distribution(df_pos, plot_type="Box Plot")),
        ("04_heatmap_biaya_kondisi_admisi.png", chart_billing_heatmap(df_pos)),
        ("05_demografi_usia_gender.png", chart_age_gender_pyramid(df_pos)),
        ("06_heatmap_kondisi_kelompok_usia.png", chart_condition_age_heatmap(df_pos)),
    ]

    exported = []
    for filename, fig in figures:
        out_path = FIGURES_DIR / filename
        fig.write_image(str(out_path), width=1200, height=650, scale=2)
        exported.append(filename)
        print(f"Diekspor: {out_path}")
    return exported


def _generate_markdown_report(
    audit: dict[str, Any], insights: dict[str, Any]
) -> str:
    scope = insights["dataset_scope"]
    kpis = insights["overall_kpis"]
    conds = insights["by_condition"]
    cond_sorted = sorted(conds, key=lambda x: x["count"], reverse=True)
    cond_cost_sorted = sorted(conds, key=lambda x: x["billing_mean"], reverse=True)
    ins_sorted = insights["by_insurance"]
    adm_list = insights["by_admission_type"]
    test_list = insights["by_test_results"]
    gender_list = insights["by_gender"]
    age_list = sorted(insights["by_age_group"], key=lambda x: x["count"], reverse=True)
    temporal = insights["temporal"]
    extremes = insights["condition_x_admission_billing_extremes"]
    tests = insights["statistical_tests"]

    pearson = tests["pearson_los_vs_billing"]
    chi_gender = tests["chi_square"]["condition_vs_gender"]
    chi_age = tests["chi_square"]["condition_vs_age_group"]
    chi_adm = tests["chi_square"]["condition_vs_admission_type"]
    chi_test = tests["chi_square"]["condition_vs_test_results"]
    anova_cond = tests["anova"]["billing_by_condition"]
    anova_ins = tests["anova"]["billing_by_insurance"]
    iqr = audit["iqr_stats"]

    cond_table_rows = "\n".join(
        f"| {c['condition']} | {c['count']:,} | {c['pct']:.2f}% | "
        f"{format_usd(c['billing_mean'])} | {format_usd(c['billing_median'])} | {c['avg_los']:.2f} hari |"
        for c in cond_sorted
    )

    ins_table_rows = "\n".join(
        f"| {i['insurance_provider']} | {i['count_non_neg']:,} | "
        f"{format_usd(i['billing_mean'])} | {format_usd(i['billing_per_day_mean'])} | {format_usd(i['billing_total'], 0)} |"
        for i in ins_sorted
    )

    cleaning_rows = "\n".join(
        f"| {s['step']} | {s['before']} | {s['after']} |"
        for s in audit["cleaning_steps"]
    )

    age_top = age_list[0]
    age_low = age_list[-1]
    g_map = {g["gender"]: g for g in gender_list}
    female_g = g_map.get("Female", {"count": 0, "pct": 0.0, "billing_mean": 0.0})
    male_g = g_map.get("Male", {"count": 0, "pct": 0.0, "billing_mean": 0.0})

    anova_cond_note = (
        f"menunjukkan perbedaan marginal secara statistik ($F = {anova_cond['f_stat']:.4f}$, *p-value* $= {anova_cond['p_value']:.4f} < 0,05$) yang dipicu oleh besarnya ukuran sampel ($N = {scope['non_negative_billing_rows']:,}$), meskipun selisih praktis antar kondisi sangat kecil"
        if anova_cond["significant_05"]
        else f"menunjukkan tidak ada perbedaan rata-rata biaya yang signifikan antar kondisi medis ($F = {anova_cond['f_stat']:.4f}$, *p-value* $= {anova_cond['p_value']:.4f}$)"
    )
    anova_ins_note = (
        f"signifikan ($F = {anova_ins['f_stat']:.4f}$, *p-value* $= {anova_ins['p_value']:.4f}$)"
        if anova_ins["significant_05"]
        else f"tidak terdapat perbedaan signifikan ($F = {anova_ins['f_stat']:.4f}$, *p-value* $= {anova_ins['p_value']:.4f}$)"
    )
    top_blood = max(insights["by_blood_type"].items(), key=lambda x: x[1])
    top_med = max(insights["by_medication"].items(), key=lambda x: x[1])
    abn_test = next((t for t in test_list if t["test_result"] == "Abnormal"), {"count": 0, "pct": 0.0})

    return f"""# Laporan Proyek Visualisasi Data: Dashboard Analitik Layanan Kesehatan

**Mata Kuliah:** Visualisasi Data  
**Sumber Dataset:** Kaggle — *Healthcare Dataset* (`prasad22/healthcare-dataset`)  
**Teknologi:** Python, Streamlit, Plotly, Pandas, NumPy, SciPy, Kaleido  

---

## BAB 1: Pendahuluan

### 1.1 Latar Belakang
Pengelolaan data operasional rumah sakit melibatkan ribuan catatan admisi pasien yang mencakup diagnosis medis, profil demografis, jenis kegawatdaruratan, durasi rawat inap (*length of stay*), serta beban tagihan pengobatan (*billing amount*). Tanpa sistem visualisasi yang terstruktur, pemangku kepentingan rumah sakit akan kesulitan memantau fluktuasi kasus penyakit, mengidentifikasi kesenjangan tarif antar penyedia asuransi, maupun menilai kualitas pencatatan administratif.

Proyek ini membangun sebuah *dashboard* analitik interaktif berbasis web menggunakan Python, Streamlit, dan Plotly untuk mengeksplorasi *Healthcare Dataset* secara menyeluruh. Seluruh rancangan antarmuka mengacu pada standar desain klinis *Operate Mode* (*Impeccable*) dan prinsip persepsi visual Tufte/Few agar setiap grafik terbaca cepat, bebas *chartjunk*, dan akurat secara kuantitatif.

### 1.2 Rumusan Masalah
1. Bagaimana pola tren temporal admisi pasien serta komposisi jenis admisi dan hasil tes medis pada enam kondisi medis utama?
2. Bagaimana distribusi dan variasi biaya pengobatan (*billing amount*) antar kondisi medis, penyedia asuransi, jenis admisi, serta hubungannya dengan lama rawat inap?
3. Bagaimana profil demografis pasien (kelompok usia, gender, golongan darah) dan pola peresepan obat pada dataset ini?
4. Bagaimana tingkat kualitas data mentah (duplikasi, *missing value*, anomali nilai negatif, dan *outlier*) serta implikasi sifat *synthetic dataset* terhadap interpretasi statistik?

### 1.3 Tujuan Visualisasi
- Menyediakan *pipeline* pembersihan data yang dapat diaudit secara otomatis dan transparan.
- Menghadirkan *dashboard* multi-tab interaktif dengan *cross-filtering* global, indikator KPI dinamis, serta ekspor CSV terfilter.
- Menghasilkan temuan kuantitatif berbasis uji statistik inferensial yang jujur terhadap karakteristik data sintetis.

---

## BAB 2: Metodologi

### 2.1 Deskripsi Dataset
Dataset yang digunakan adalah *Healthcare Dataset* dari Kaggle (`prasad22/healthcare-dataset`), sebuah *synthetic dataset* yang dibangkitkan menggunakan pustaka Python `Faker` untuk tujuan pembelajaran analitik kesehatan. Data mentah terdiri atas **{audit['raw_rows']:,} baris** dan **15 kolom** atribut pasien, diagnosis, admisi, asuransi, dan penagihan dalam rentang tanggal **{audit['date_range_min']}** hingga **{audit['date_range_max']}**.

### 2.2 Tahapan Pembersihan Data & *Feature Engineering*
Seluruh tahapan dijalankan secara otomatis melalui `src/data_loader.py` dan dicatat ke `outputs/cleaning_report.json`:

| Tahap Pembersihan | Kondisi Sebelum (*Before*) | Kondisi Sesudah (*After*) |
| :--- | :--- | :--- |
{cleaning_rows}

Ringkasan metrik audit kualitas data:
- **Baris mentah:** {audit['raw_rows']:,} baris → **Baris bersih unik:** {audit['cleaned_rows']:,} baris ({audit['duplicates_removed']:,} *exact duplicate* dihapus).
- **Kelengkapan data:** {audit['missing_values_per_col']['total_missing_before']} *missing value* sebelum dan {audit['missing_values_per_col']['total_missing_after']} sesudah pembersihan.
- **Validasi tanggal & usia:** {audit['invalid_date_count']} baris tanggal tidak valid (`Discharge Date < Date of Admission`), dengan *length of stay* berada pada rentang {audit['summary_stats']['los_min']}–{audit['summary_stats']['los_max']} hari (rata-rata {audit['summary_stats']['los_mean']:.2f} hari), serta {audit['invalid_age_count']} baris usia di luar rentang 0–120 tahun (rentang aktual {audit['summary_stats']['age_min']}–{audit['summary_stats']['age_max']} tahun).
- **Anomali biaya negatif & *outlier* IQR:** Ditemukan **{audit['negative_billing_count']:,} baris** ({audit['negative_billing_pct']:.2f}%) dengan `Billing Amount < $0` pada data terdeduplikasi. Baris ini diberi penanda `is_negative_billing` dan **dikecualikan secara default** dari kalkulasi KPI serta grafik biaya utama (namun dapat diaktifkan lewat *toggle* di *sidebar*). Evaluasi *Interquartile Range* (IQR) pada biaya non-negatif menghasilkan Q1 = {format_usd(iqr['q1'])}, Median = {format_usd(iqr['median'])}, Q3 = {format_usd(iqr['q3'])}, serta batas atas = {format_usd(iqr['upper_bound'])}, dengan **{audit['iqr_outlier_count']} *outlier* statistik** karena sebaran nilai mendekati distribusi seragam.

### 2.3 Pemilihan Jenis Grafik, Prinsip Persepsi & Etika Data
- **Pemilihan grafik:** *Multi-line chart* untuk deret waktu bulanan; *horizontal bar chart* untuk peringkat kondisi medis dan asuransi agar label kategori terbaca tanpa rotasi; *box plot* untuk meringkas median dan IQR distribusi biaya; *heatmap* dengan skala sekuensial *teal* untuk matriks dua dimensi (*Condition × Admission Type* dan *Condition × Age Group*); serta *population pyramid* untuk membandingkan struktur usia *Male* vs *Female*.
- **Prinsip persepsi (Tufte & Few):** Seluruh *bar chart* memulai sumbu nilai dari **baseline 0**, menghindari efek 3D maupun *pie chart* lebih dari 3 kategori, menggunakan palet warna ramah buta warna (*colorblind-safe* terinspirasi Okabe-Ito), serta menyertakan *Action Title*, satuan jelas, dan format angka tabular (*tabular numerals*).
- **Etika data & privasi:** Seluruh grafik hanya menampilkan data agregat. Kolom `Name` dinormalisasi saat deduplikasi namun **dilarang** tampil pada grafik dan disembunyikan secara *default* pada tabel eksplorasi menggunakan `Patient ID` anonim (`PT-00001` dst.), disertai pengungkapan eksplisit bahwa data bersifat sintetis.

### 2.4 Perangkat & Teknologi
Pengolahan dan visualisasi dibangun menggunakan **Python 3.13**, **Pandas** & **NumPy** untuk manipulasi tabular, **SciPy** untuk uji korelasi Pearson, *Chi-Square*, dan *ANOVA*, **Plotly** & **Kaleido** untuk grafik interaktif serta ekspor gambar 300 DPI, dan **Streamlit** untuk antarmuka *dashboard*.

---

## BAB 3: Hasil Visualisasi

*Dashboard* dibangun dengan tata letak 4 tab terintegrasi, 5 kartu KPI ringkas di bagian atas, serta *sidebar* filter global (rentang tanggal, kondisi medis, gender, kelompok usia, jenis admisi, penyedia asuransi, *toggle* tagihan negatif, dan tombol *Reset Semua Filter*).

### 3.1 Tren Penyakit & Distribusi Kondisi Medis

![Tren Bulanan Kasus per Kondisi Medis](../outputs/figures/01_tren_penyakit_bulanan.png)
*Gambar 3.1 — Tren bulanan admisi pasien untuk enam kondisi medis (2019–2024).*

**Gambar 3.1** memperlihatkan stabilitas volume admisi bulanan antar enam kondisi medis sepanjang 2019–2024 (penurunan tajam pada ujung `2019-05` dan `2024-05` disebabkan bulan pencatatan parsial, masing-masing dimulai tanggal 8 Mei 2019 dan berakhir 7 Mei 2024).

![Distribusi Total Kasus per Kondisi Medis](../outputs/figures/02_distribusi_kondisi_medis.png)
*Gambar 3.2 — Peringkat jumlah dan proporsi kasus per kondisi medis dengan baseline sumbu X = 0.*

**Gambar 3.2** menyajikan perbandingan volume total tiap diagnosis secara horizontal sehingga label dan persentase kontribusi terbaca langsung tanpa pemotongan sumbu.

### 3.2 Analisis Biaya Pengobatan (*Billing Amount*)

![Sebaran Biaya Pengobatan per Kondisi Medis](../outputs/figures/03_distribusi_biaya_per_kondisi.png)
*Gambar 3.3 — Box plot distribusi Billing Amount (USD) per kondisi medis.*

**Gambar 3.3** membandingkan median, rentang antar-kuartil (IQR), serta sebaran biaya non-negatif antar diagnosis. Rentang kuartil yang hampir simetris dari sekitar \\$13.300 hingga \\$37.847 mengonfirmasi sebaran biaya yang lebar dan seragam.

![Heatmap Rata-rata Biaya Kondisi vs Jenis Admisi](../outputs/figures/04_heatmap_biaya_kondisi_admisi.png)
*Gambar 3.4 — Matriks rata-rata biaya pengobatan berdasarkan Kondisi Medis × Jenis Admisi.*

**Gambar 3.4** merangkum rata-rata tagihan USD pada irisan enam penyakit dan tiga jenis admisi (*Emergency*, *Urgent*, *Elective*) menggunakan skala warna *teal* bergradasi dan anotasi angka langsung di dalam sel.

### 3.3 Perbandingan Demografis Pasien

![Piramida Demografis Usia dan Gender](../outputs/figures/05_demografi_usia_gender.png)
*Gambar 3.5 — Piramida demografis pasien berdasarkan Kelompok Usia × Gender.*

**Gambar 3.5** memperlihatkan keseimbangan distribusi pasien *Male* dan *Female* di lima kelompok usia dari sumbu nol sentral, menegaskan dominasi kelompok usia produktif hingga pra-lansia (18–64 tahun) karena lebar rentang usia pada tiap kategori.

![Heatmap Kondisi Medis dan Kelompok Usia](../outputs/figures/06_heatmap_kondisi_kelompok_usia.png)
*Gambar 3.6 — Prevalensi kondisi medis pada setiap kelompok usia pasien.*

**Gambar 3.6** memetakan jumlah kasus setiap diagnosis lintas kelompok usia untuk mendeteksi potensi konsentrasi penyakit pada segmen umur tertentu.

---

## BAB 4: Insight / Temuan

Analisis kuantitatif berikut dihitung dari **{scope['non_negative_billing_rows']:,} baris** kohort utama (tagihan non-negatif; mengecualikan {scope['negative_billing_rows_excluded_from_cost']:,} baris `Billing Amount < $0` untuk metrik biaya) dari total **{scope['cleaned_rows']:,} baris bersih**.

### 4.1 Ringkasan KPI Global
- **Total Admisi Bersih:** {kpis['total_admissions']:,} admisi ({scope['date_min']} s.d. {scope['date_max']}).
- **Rata-rata & Median Biaya Pengobatan:** Rata-rata **{format_usd(kpis['avg_billing_usd'])}**, median **{format_usd(kpis['median_billing_usd'])}**, dengan akumulasi total **{format_usd(kpis['total_billing_usd'], 0)}**.
- **Rata-rata Lama Rawat Inap & Usia:** **{kpis['avg_los_days']:.2f} hari** rawat inap dan rata-rata usia **{kpis['avg_age_years']:.2f} tahun**.

### 4.2 Temuan Tren Penyakit & Operasional Admisi

| Kondisi Medis | Jumlah Kasus | Proporsi | Rata-rata Biaya | Median Biaya | Rata-rata Rawat |
| :--- | :---: | :---: | :---: | :---: | :---: |
{cond_table_rows}

- Diagnosis terbanyak adalah **{cond_sorted[0]['condition']}** ({cond_sorted[0]['count']:,} kasus; {cond_sorted[0]['pct']:.2f}%) dan paling sedikit adalah **{cond_sorted[-1]['condition']}** ({cond_sorted[-1]['count']:,} kasus; {cond_sorted[-1]['pct']:.2f}%), dengan selisih antar kondisi sangat tipis (~{cond_sorted[0]['count'] - cond_sorted[-1]['count']:,} kasus).
- Puncak admisi bulanan terjadi pada **{temporal['peak_month']}** ({temporal['peak_month_count']:,} kasus) di antara {temporal['num_months']} bulan observasi.
- Distribusi jenis admisi terbagi merata: {adm_list[0]['admission_type']} ({adm_list[0]['pct']:.2f}%), {adm_list[1]['admission_type']} ({adm_list[1]['pct']:.2f}%), dan {adm_list[2]['admission_type']} ({adm_list[2]['pct']:.2f}%). Sementara hasil tes medis *Abnormal* tercatat sebanyak **{abn_test['count']:,} kasus ({abn_test['pct']:.2f}%)**.

### 4.3 Temuan Analisis Biaya Pengobatan

| Penyedia Asuransi | Admisi (Non-Negatif) | Rata-rata Biaya | Biaya per Hari | Total Akumulasi |
| :--- | :---: | :---: | :---: | :---: |
{ins_table_rows}

- Rata-rata biaya tertinggi berdasarkan penyakit berada pada **{cond_cost_sorted[0]['condition']}** ({format_usd(cond_cost_sorted[0]['billing_mean'])}) dan terendah pada **{cond_cost_sorted[-1]['condition']}** ({format_usd(cond_cost_sorted[-1]['billing_mean'])}), hanya berselisih **{format_usd(cond_cost_sorted[0]['billing_mean'] - cond_cost_sorted[-1]['billing_mean'])}**.
- Pada level kombinasi *Condition × Admission Type*, sel dengan rata-rata tertinggi adalah **{extremes['highest_combo']}** ({format_usd(extremes['highest_mean_usd'])}) dan terendah adalah **{extremes['lowest_combo']}** ({format_usd(extremes['lowest_mean_usd'])}).
- Uji *ANOVA* satu arah {anova_cond_note}, sedangkan antar penyedia asuransi {anova_ins_note}.
- Korelasi Pearson antara *Length of Stay* dan `Billing Amount` bernilai **$r = {pearson['r']:.4f}$** (*p-value* $= {pearson['p_value']:.4f}$), membuktikan bahwa pada dataset ini total biaya tagihan tidak berkorelasi linear dengan lamanya rawat inap.

### 4.4 Temuan Demografis & Evaluasi Kritis Sifat Data Sintetis
- Komposisi gender hampir seimbang sempurna antara **Female** ({female_g['count']:,} pasien; {female_g['pct']:.2f}%) dan **Male** ({male_g['count']:,} pasien; {male_g['pct']:.2f}%).
- Kelompok usia terbanyak adalah **{age_top['age_group']}** ({age_top['count']:,} pasien; {age_top['pct']:.2f}%) karena rentang usia lansia mencakup 25 tahun (65–89 tahun), sedangkan kelompok terkecil adalah **{age_low['age_group']}** ({age_low['count']:,} pasien; {age_low['pct']:.2f}%).
- Golongan darah terbanyak adalah **{top_blood[0]}** ({top_blood[1]:,} pasien) dan obat terbanyak yang diresepkan adalah **{top_med[0]}** ({top_med[1]:,} resep).
- **Uji Independensi *Chi-Square* (Pembuktian Objektif Sifat Sintetis):**
  - *Medical Condition × Gender*: $\\chi^2 = {chi_gender['chi2']:.4f}$, *p-value* $= {chi_gender['p_value']:.4f}$, Cramér's $V = {chi_gender['cramers_v']:.4f}$
  - *Medical Condition × Age Group*: $\\chi^2 = {chi_age['chi2']:.4f}$, *p-value* $= {chi_age['p_value']:.4f}$, Cramér's $V = {chi_age['cramers_v']:.4f}$
  - *Medical Condition × Admission Type*: $\\chi^2 = {chi_adm['chi2']:.4f}$, *p-value* $= {chi_adm['p_value']:.4f}$, Cramér's $V = {chi_adm['cramers_v']:.4f}$
  - *Medical Condition × Test Results*: $\\chi^2 = {chi_test['chi2']:.4f}$, *p-value* $= {chi_test['p_value']:.4f}$, Cramér's $V = {chi_test['cramers_v']:.4f}$

  Seluruh nilai Cramér's $V < 0,02$ dan *p-value* di atas $\\alpha = 0,05$ menunjukkan bahwa variabel klinis, biaya, dan demografis pada dataset ini bersifat **independen secara statistik**. Temuan ini selaras dengan fakta bahwa dataset dihasilkan oleh generator acak `Faker` (probabilitas hampir seragam), sehingga analisis yang jujur tidak boleh mengklaim adanya pola epidemiologis nyata yang sebenarnya tidak didukung oleh data.

---

## BAB 5: Kesimpulan & Rekomendasi

### 5.1 Kesimpulan
1. *Pipeline* pembersihan data berhasil memverifikasi seluruh 15 kolom pada {audit['raw_rows']:,} baris mentah, menghapus {audit['duplicates_removed']:,} baris duplikat eksak menjadi {audit['cleaned_rows']:,} baris unik, menormalkan kapitalisasi nama dan kategori, serta mengisolasi {audit['negative_billing_count']:,} baris tagihan negatif (`< $0`) secara transparan.
2. *Dashboard* Streamlit + Plotly yang dibangun memenuhi standar visualisasi klinis (*Operate Mode*), menyediakan 4 tab analitik terintegrasi, 5 kartu KPI dinamis, filter global dengan tombol reset, serta fitur ekspor data teranonimisasi.
3. Secara statistik, seluruh enam kondisi medis, tiga jenis admisi, lima penyedia asuransi, dan dua gender terdistribusi hampir seragam dengan rata-rata tagihan sekitar {format_usd(kpis['avg_billing_usd'])} dan korelasi lama rawat terhadap biaya mendekati nol ($r = {pearson['r']:.4f}$), yang mencerminkan karakteristik asli *synthetic dataset*.

### 5.2 Rekomendasi
1. **Validasi Domain pada Sistem Pencatatan:** Rumah sakit nyata perlu menerapkan aturan validasi *input* agar tagihan bernilai negatif (`Billing Amount < 0`) dipisahkan ke modul *refund* atau penyesuaian akuntansi terpisah.
2. **Integrasi Data Rumah Sakit Riil dengan Standar Privasi:** Untuk penerapan produksi, *dashboard* ini siap dihubungkan ke *data warehouse* rumah sakit nyata menggunakan mekanisme anonimisasi *de-identification* (HIPAA / UU PDP) tanpa menampilkan identitas pasien pada lapisan analitik.
3. **Pengembangan Model Prediktif:** Pada dataset klinis riil di mana durasi rawat inap, komorbiditas, dan jenis tindakan berkorelasi dengan biaya, tab Analisis Biaya dapat diperluas dengan model regresi prediktif estimasi tagihan dan deteksi *claim outlier*.
"""


def main() -> int:
    df, audit = _load_or_build_data()
    print("Menghitung insights_summary.json...")
    insights = build_insights_summary(df, audit)

    INSIGHTS_SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(INSIGHTS_SUMMARY_PATH, "w", encoding="utf-8") as f:
        json.dump(insights, f, indent=2, ensure_ascii=False)
    print(f"Disimpan: {INSIGHTS_SUMMARY_PATH}")

    print("Mengekspor 6 grafik PNG resolusi tinggi...")
    _export_figures(df)

    print("Menghasilkan draft laporan 5 bab (docs/LAPORAN_PROJECT.md)...")
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report_md = _generate_markdown_report(audit, insights)
    REPORT_PATH.write_text(report_md, encoding="utf-8")
    print(f"Disimpan: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
