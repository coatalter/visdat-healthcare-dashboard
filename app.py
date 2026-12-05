"""Entry point for the Healthcare Analytics & Patient Insights Streamlit dashboard."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from src.analytics import apply_filters, compute_kpis, generate_tab_insights
from src.charts import (
    chart_admission_by_condition,
    chart_age_gender_pyramid,
    chart_billing_distribution,
    chart_billing_heatmap,
    chart_billing_outlier_histogram,
    chart_blood_type_distribution,
    chart_condition_age_heatmap,
    chart_condition_counts,
    chart_disease_trend,
    chart_gender_condition_comparison,
    chart_insurance_billing,
    chart_los_vs_billing,
    chart_medication_by_condition,
    chart_test_results_by_condition,
)
from src.components import (
    inject_custom_css,
    render_audit_cards,
    render_ethics_footer,
    render_header,
    render_insight_callout,
    render_kpi_row,
    render_section_header,
)
from src.config import (
    ADMISSION_TYPE_ORDER,
    AGE_GROUP_ORDER,
    CONDITION_ORDER,
    format_int,
    format_pct,
)
from src.data_loader import load_from_uploaded_file, load_processed_data

PLOTLY_CONFIG = {"displaylogo": False, "responsive": True}


def _init_filter_state(defaults: dict[str, Any]) -> None:
    """Initialize filter keys in session_state if absent."""
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _reset_filters(defaults: dict[str, Any]) -> None:
    """Callback to reset all sidebar filters back to default values."""
    for key, val in defaults.items():
        st.session_state[key] = val


def _render_missing_data_fallback() -> tuple[pd.DataFrame | None, dict[str, Any] | None]:
    """Render friendly acquisition guidance and temporary CSV uploader if dataset is absent."""
    st.warning(
        "Dataset `healthcare_dataset.csv` belum ditemukan di `data/raw/` atau `data/processed/`."
    )
    st.markdown(
        """
        **Langkah akuisisi data:**
        1. Unduh dataset dari Kaggle (`prasad22/healthcare-dataset`).
        2. Letakkan file `healthcare_dataset.csv` ke dalam folder `data/raw/`, lalu muat ulang halaman.
        3. Atau unggah file CSV sementara di bawah ini untuk langsung menjalankan pembersihan & analisis.
        """
    )
    uploaded = st.file_uploader("Unggah healthcare_dataset.csv sementara", type=["csv"])
    if uploaded is not None:
        try:
            return load_from_uploaded_file(uploaded)
        except Exception as exc:
            st.error(f"Gagal memproses file CSV: {exc}")
    return None, None


def main() -> None:
    st.set_page_config(
        page_title="Healthcare Analytics & Patient Insights",
        page_icon=":hospital:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_custom_css()

    df_full, audit_report = load_processed_data()
    if df_full is None or audit_report is None:
        df_full, audit_report = _render_missing_data_fallback()
        if df_full is None or audit_report is None:
            render_ethics_footer()
            st.stop()

    min_date: date = df_full["Date of Admission"].min().date()
    max_date: date = df_full["Date of Admission"].max().date()

    available_conditions = [
        c for c in CONDITION_ORDER if c in df_full["Medical Condition"].unique()
    ]
    available_genders = sorted(df_full["Gender"].dropna().unique().tolist())
    available_ages = [
        a for a in AGE_GROUP_ORDER if a in df_full["Age Group"].astype(str).unique()
    ]
    available_admissions = [
        a for a in ADMISSION_TYPE_ORDER if a in df_full["Admission Type"].unique()
    ]
    available_insurances = sorted(df_full["Insurance Provider"].dropna().unique().tolist())

    filter_defaults: dict[str, Any] = {
        "filter_date_range": (min_date, max_date),
        "filter_conditions": [],
        "filter_genders": [],
        "filter_age_groups": [],
        "filter_admissions": [],
        "filter_insurances": [],
        "filter_include_neg": False,
    }
    _init_filter_state(filter_defaults)

    # Global Sidebar Filters
    with st.sidebar:
        st.markdown("## Filter Global Pasien")
        st.caption("Kosongkan pilihan untuk menampilkan seluruh kategori.")

        date_input_val = st.date_input(
            "Rentang Tanggal Admisi",
            min_value=min_date,
            max_value=max_date,
            key="filter_date_range",
        )
        # Handle intermediate single-date selection gracefully while user picks range
        if isinstance(date_input_val, (tuple, list)) and len(date_input_val) == 2:
            active_date_range = (date_input_val[0], date_input_val[1])
        elif isinstance(date_input_val, (tuple, list)) and len(date_input_val) == 1:
            active_date_range = (date_input_val[0], date_input_val[0])
        else:
            active_date_range = (date_input_val, date_input_val)

        selected_conditions = st.multiselect(
            "Kondisi Medis",
            options=available_conditions,
            placeholder="Semua kondisi medis",
            key="filter_conditions",
        )
        selected_genders = st.multiselect(
            "Gender",
            options=available_genders,
            placeholder="Semua gender",
            key="filter_genders",
        )
        selected_ages = st.multiselect(
            "Kelompok Usia",
            options=available_ages,
            placeholder="Semua kelompok usia",
            key="filter_age_groups",
        )
        selected_admissions = st.multiselect(
            "Jenis Admisi",
            options=available_admissions,
            placeholder="Semua jenis admisi",
            key="filter_admissions",
        )
        selected_insurances = st.multiselect(
            "Penyedia Asuransi",
            options=available_insurances,
            placeholder="Semua penyedia asuransi",
            key="filter_insurances",
        )

        include_negative_billing = st.toggle(
            "Sertakan data Billing Amount negatif",
            key="filter_include_neg",
            help=(
                "Secara default 106 baris tagihan negatif (< $0) dikecualikan agar rata-rata biaya tidak terdistorsi."
            ),
        )

        st.button(
            "Reset Semua Filter",
            key="btn_reset_filters",
            on_click=_reset_filters,
            args=(filter_defaults,),
            type="secondary",
            width="stretch",
        )

    baseline_df = (
        df_full if include_negative_billing else df_full.loc[~df_full["is_negative_billing"]]
    )
    filtered_df = apply_filters(
        df_full,
        date_range=active_date_range,
        conditions=selected_conditions,
        genders=selected_genders,
        age_groups=selected_ages,
        admission_types=selected_admissions,
        insurance_providers=selected_insurances,
        include_negative_billing=include_negative_billing,
    )

    with st.sidebar:
        pct_active = (len(filtered_df) / len(df_full) * 100.0) if len(df_full) > 0 else 0.0
        st.markdown(
            f'<div class="filter-summary"><strong>Ringkasan Kohort:</strong><br>'
            f"{format_int(len(filtered_df))} dari {format_int(len(df_full))} pasien "
            f"({format_pct(pct_active)})</div>",
            unsafe_allow_html=True,
        )

    render_header(
        date_min=active_date_range[0].strftime("%Y-%m-%d"),
        date_max=active_date_range[1].strftime("%Y-%m-%d"),
        filtered_count=len(filtered_df),
        total_count=len(df_full),
    )

    if filtered_df.empty:
        st.warning(
            "Tidak ada data pasien yang sesuai dengan kombinasi filter saat ini (0 baris). "
            "Silakan perluas rentang tanggal atau ubah kombinasi filter, "
            "atau tekan tombol **Reset Semua Filter** di sidebar."
        )
        render_ethics_footer()
        st.stop()

    kpis = compute_kpis(
        filtered_df,
        baseline_df,
        total_clean_rows=len(df_full),
        include_negative_billing=include_negative_billing,
    )
    render_kpi_row(kpis)

    st.markdown("<div style='height: 0.75rem'></div>", unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Tren Penyakit & Operasional",
            "Analisis Biaya Pengobatan",
            "Perbandingan Demografis",
            "Kualitas Data & Eksplorasi",
        ]
    )

    # TAB 1: Disease Trends & Admissions
    with tab1:
        render_section_header(
            "Dinamika Kasus Penyakit & Operasional Admisi",
            "Pantau pergerakan volume admisi dari waktu ke waktu, komposisi urgensi, dan profil hasil tes klinis.",
        )

        ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([1.4, 1.1, 1.3], gap="medium")
        with ctrl_col1:
            granularity = st.radio(
                "Agregasi Waktu Tren",
                options=["Bulanan", "Kuartalan", "Tahunan"],
                index=1,
                horizontal=True,
                key="t1_granularity",
            )
        with ctrl_col2:
            highlight_cond = st.selectbox(
                "Sorot Kondisi",
                options=["Semua"] + available_conditions,
                index=0,
                key="t1_highlight_cond",
            )
        with ctrl_col3:
            st.markdown("<div style='height: 1.45rem'></div>", unsafe_allow_html=True)
            exclude_partial = st.toggle(
                "Sembunyikan periode parsial awal/akhir",
                value=True,
                key="t1_exclude_partial",
                help="Menghilangkan periode parsial di ujung rentang tanggal agar drop semu tidak menyesatkan.",
            )

        st.plotly_chart(
            chart_disease_trend(
                filtered_df,
                granularity=granularity,
                highlight_condition=highlight_cond,
                exclude_partial_edges=exclude_partial,
            ),
            width="stretch",
            theme=None,
            config=PLOTLY_CONFIG,
        )

        row1_c1, row1_c2 = st.columns(2, gap="large")
        with row1_c1:
            st.markdown("<div style='height: 2.35rem'></div>", unsafe_allow_html=True)
            st.plotly_chart(
                chart_condition_counts(filtered_df),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )
        with row1_c2:
            normalize_adm = st.toggle(
                "Tampilkan Admisi sebagai Proporsi 100%",
                value=False,
                key="t1_norm_adm",
            )
            st.plotly_chart(
                chart_admission_by_condition(filtered_df, normalize=normalize_adm),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )

        test_view = st.radio(
            "Tampilan Hasil Tes Medis",
            options=["Grouped Bar", "Heatmap"],
            horizontal=True,
            key="t1_test_view",
        )
        st.plotly_chart(
            chart_test_results_by_condition(filtered_df, view_mode=test_view),
            width="stretch",
            theme=None,
            config=PLOTLY_CONFIG,
        )

        render_insight_callout(
            "Insight Tren Penyakit & Operasional",
            generate_tab_insights(filtered_df, baseline_df, "trends"),
        )

    # TAB 2: Billing Amount Analysis
    with tab2:
        render_section_header(
            "Struktur & Variasi Biaya Pengobatan (Billing Amount)",
            "Evaluasi sebaran tagihan antar kondisi medis, penyedia asuransi, jenis admisi, dan korelasi lama rawat inap.",
        )

        t2_c1, t2_c2 = st.columns(2)
        with t2_c1:
            plot_type = st.radio(
                "Jenis Grafik Distribusi Biaya",
                options=["Box Plot", "Violin Plot"],
                horizontal=True,
                key="t2_plot_type",
            )
        with t2_c2:
            ins_metric = st.selectbox(
                "Metrik Perbandingan Asuransi",
                options=["Rata-rata Biaya", "Total Biaya", "Biaya per Hari"],
                key="t2_ins_metric",
            )

        row2_c1, row2_c2 = st.columns(2, gap="large")
        with row2_c1:
            st.plotly_chart(
                chart_billing_distribution(filtered_df, plot_type=plot_type),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )
        with row2_c2:
            st.plotly_chart(
                chart_insurance_billing(filtered_df, metric=ins_metric),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )

        row2_c3, row2_c4 = st.columns(2, gap="large")
        with row2_c3:
            st.plotly_chart(
                chart_billing_heatmap(filtered_df),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )
        with row2_c4:
            st.plotly_chart(
                chart_los_vs_billing(filtered_df),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )

        render_insight_callout(
            "Insight Analisis Biaya Pengobatan",
            generate_tab_insights(filtered_df, baseline_df, "billing"),
        )

    # TAB 3: Patient Demographics
    with tab3:
        render_section_header(
            "Profil Demografis Pasien & Pola Peresepan",
            "Bandingkan struktur usia, gender, golongan darah, serta keterkaitan obat yang diresepkan per diagnosis.",
        )

        row3_c1, row3_c2 = st.columns(2, gap="large")
        with row3_c1:
            st.plotly_chart(
                chart_age_gender_pyramid(filtered_df),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )
        with row3_c2:
            st.plotly_chart(
                chart_condition_age_heatmap(filtered_df),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )

        gender_metric = st.radio(
            "Metrik Perbandingan Gender × Kondisi Medis",
            options=["Jumlah Kasus", "Rata-rata Biaya (USD)"],
            horizontal=True,
            key="t3_gender_metric",
        )
        st.plotly_chart(
            chart_gender_condition_comparison(filtered_df, metric=gender_metric),
            width="stretch",
            theme=None,
            config=PLOTLY_CONFIG,
        )

        row3_c3, row3_c4 = st.columns(2, gap="large")
        with row3_c3:
            st.plotly_chart(
                chart_blood_type_distribution(filtered_df),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )
        with row3_c4:
            st.plotly_chart(
                chart_medication_by_condition(filtered_df),
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
            )

        render_insight_callout(
            "Insight Profil Demografis Pasien",
            generate_tab_insights(filtered_df, baseline_df, "demographics"),
        )

    # TAB 4: Data Quality, Methodology & Explorer
    with tab4:
        render_section_header(
            "Audit Kualitas Data, Metodologi & Eksplorasi Terfilter",
            "Transparansi penuh terhadap proses pembersihan data, penanganan nilai negatif/outlier, dan etika data sintetis.",
        )

        render_audit_cards(audit_report)

        st.markdown("<div style='height: 0.9rem'></div>", unsafe_allow_html=True)
        st.markdown("### Ringkasan Before vs After Pembersihan Data")
        steps_df = pd.DataFrame(audit_report["cleaning_steps"]).rename(
            columns={
                "step": "Tahap Pembersihan",
                "before": "Kondisi Sebelum (Before)",
                "after": "Kondisi Sesudah (After)",
                "action": "Tindakan Pipeline",
            }
        )
        st.dataframe(steps_df, width="stretch", hide_index=True)

        st.plotly_chart(
            chart_billing_outlier_histogram(df_full, audit_report["iqr_stats"]),
            width="stretch",
            theme=None,
            config=PLOTLY_CONFIG,
        )

        st.info(
            "**Catatan Metodologi & Etika Data:** Dataset berasal dari Kaggle "
            "(`prasad22/healthcare-dataset`) yang dihasilkan secara sintetis menggunakan Python `Faker`. "
            f"Sebanyak **{format_int(audit_report['duplicates_removed'])}** baris duplikat eksak telah dihapus, "
            f"dan **{format_int(audit_report['negative_billing_count'])}** baris dengan `Billing Amount < $0` "
            "ditandai serta dikecualikan secara default dari perhitungan biaya utama agar tidak mendistorsi rata-rata. "
            "Untuk menjaga privasi, kolom `Name` disembunyikan secara default pada tabel di bawah."
        )

        st.markdown("### Eksplorasi Data Terfilter")
        exp_c1, exp_c2 = st.columns([2, 1])
        with exp_c1:
            show_name = st.checkbox(
                "Tampilkan kolom Name (dinormalisasi, data sintetis)",
                value=False,
                key="t4_show_name",
            )
        with exp_c2:
            preview_limit = st.selectbox(
                "Jumlah baris pratinjau tabel",
                options=[100, 500, 1000],
                index=0,
                key="t4_preview_limit",
            )

        base_cols = [
            "Patient ID",
            "Age",
            "Age Group",
            "Gender",
            "Blood Type",
            "Medical Condition",
            "Date of Admission",
            "Discharge Date",
            "Length of Stay",
            "Admission Type",
            "Insurance Provider",
            "Billing Amount",
            "Billing per Day",
            "Medication",
            "Test Results",
            "is_negative_billing",
        ]
        display_cols = (["Patient ID", "Name"] + base_cols[1:]) if show_name else base_cols
        display_cols = [c for c in display_cols if c in filtered_df.columns]

        export_df = filtered_df[display_cols].copy()
        st.dataframe(
            export_df.head(preview_limit),
            width="stretch",
            hide_index=True,
        )

        csv_bytes = export_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"Download Filtered CSV ({format_int(len(export_df))} baris)",
            data=csv_bytes,
            file_name="healthcare_filtered_export.csv",
            mime="text/csv",
            key="t4_download_csv",
            width="content",
        )

    render_ethics_footer()


if __name__ == "__main__":
    main()
