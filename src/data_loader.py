"""Data loading, schema validation, cleaning pipeline, and audit report generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from src.config import (
    AGE_GROUP_ORDER,
    CLEANING_REPORT_PATH,
    FALLBACK_RAW_DATA_PATH,
    PROCESSED_DATA_PATH,
    RAW_DATA_PATH,
    REQUIRED_COLUMNS,
)


def validate_schema(df: pd.DataFrame) -> None:
    """Validate that all 15 required columns exist in the dataframe."""
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Skema dataset tidak valid. Kolom wajib yang hilang: {', '.join(missing_cols)}"
        )


def _normalize_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim whitespace and standardize casing on categorical/text columns."""
    out = df.copy()
    obj_cols = out.select_dtypes(include=["object", "string"]).columns.tolist()
    for col in obj_cols:
        out[col] = out[col].astype("string").str.strip()

    if "Name" in out.columns:
        out["Name"] = out["Name"].str.title()

    title_cols = [
        "Gender",
        "Medical Condition",
        "Admission Type",
        "Medication",
        "Test Results",
    ]
    for col in title_cols:
        if col in out.columns:
            out[col] = out[col].str.title()

    if "Insurance Provider" in out.columns:
        canonical_ins = {
            "aetna": "Aetna",
            "blue cross": "Blue Cross",
            "cigna": "Cigna",
            "medicare": "Medicare",
            "unitedhealthcare": "UnitedHealthcare",
        }
        lowered = out["Insurance Provider"].str.lower()
        out["Insurance Provider"] = lowered.map(canonical_ins).fillna(
            out["Insurance Provider"]
        )

    if "Blood Type" in out.columns:
        out["Blood Type"] = out["Blood Type"].str.upper()

    return out


def clean_healthcare_data(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean raw healthcare dataset, engineer features, and build an audit report."""
    validate_schema(df_raw)

    raw_rows = int(len(df_raw))
    missing_before = {
        col: {
            "count": int(df_raw[col].isna().sum()),
            "pct": round(float(df_raw[col].isna().mean() * 100), 4),
        }
        for col in REQUIRED_COLUMNS
    }
    raw_negative_billing_count = int((pd.to_numeric(df_raw["Billing Amount"], errors="coerce") < 0).sum())

    # Exact duplicate detection & removal
    duplicates_raw = int(df_raw.duplicated().sum())
    df = _normalize_text_columns(df_raw)
    duplicates_after_norm = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = raw_rows - int(len(df))

    # Numeric coercion
    df["Age"] = pd.to_numeric(df["Age"], errors="coerce").astype("Int64")
    df["Billing Amount"] = pd.to_numeric(df["Billing Amount"], errors="coerce").astype(float)
    df["Room Number"] = pd.to_numeric(df["Room Number"], errors="coerce").astype("Int64")

    # Date parsing & temporal validation
    df["Date of Admission"] = pd.to_datetime(df["Date of Admission"], errors="coerce")
    df["Discharge Date"] = pd.to_datetime(df["Discharge Date"], errors="coerce")
    df["Length of Stay"] = (df["Discharge Date"] - df["Date of Admission"]).dt.days

    invalid_date_mask = (
        df["Date of Admission"].isna()
        | df["Discharge Date"].isna()
        | (df["Length of Stay"] < 0)
    )
    invalid_date_count = int(invalid_date_mask.sum())
    df["is_invalid_date"] = invalid_date_mask

    # Age range validation
    invalid_age_mask = df["Age"].isna() | (df["Age"] < 0) | (df["Age"] > 120)
    invalid_age_count = int(invalid_age_mask.sum())
    df["is_invalid_age"] = invalid_age_mask

    # Negative billing & IQR outlier detection
    df["is_negative_billing"] = df["Billing Amount"] < 0
    negative_billing_count = int(df["is_negative_billing"].sum())

    valid_billing = df.loc[~df["is_negative_billing"], "Billing Amount"].dropna()
    q1 = float(valid_billing.quantile(0.25))
    median_b = float(valid_billing.quantile(0.50))
    q3 = float(valid_billing.quantile(0.75))
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    df["is_billing_outlier"] = (df["Billing Amount"] < lower_bound) | (
        df["Billing Amount"] > upper_bound
    )
    iqr_outlier_count = int(df["is_billing_outlier"].sum())

    # Feature engineering
    df["Length of Stay"] = df["Length of Stay"].astype("Int64")
    los_clipped = df["Length of Stay"].fillna(1).clip(lower=1).astype(float)
    df["Billing per Day"] = df["Billing Amount"] / los_clipped

    df["Admission Year"] = df["Date of Admission"].dt.year.astype("Int64")
    df["Admission Month"] = df["Date of Admission"].dt.strftime("%Y-%m")
    df["Admission Quarter"] = (
        df["Date of Admission"].dt.to_period("Q").astype(str).str.replace("Q", "-Q", regex=False)
    )

    age_bins = [-1, 17, 34, 49, 64, 150]
    df["Age Group"] = pd.Categorical(
        pd.cut(df["Age"].astype(float), bins=age_bins, labels=AGE_GROUP_ORDER),
        categories=AGE_GROUP_ORDER,
        ordered=True,
    )

    # Anonymized identifier for privacy-preserving explorer
    df["Patient ID"] = [f"PT-{idx + 1:05d}" for idx in range(len(df))]

    # Convert string columns from pandas StringDtype to standard object/str for Parquet & Plotly compatibility
    for col in df.select_dtypes(include=["string"]).columns:
        df[col] = df[col].astype(str)

    cleaned_rows = int(len(df))
    missing_after = {
        col: {
            "count": int(df[col].isna().sum()),
            "pct": round(float(df[col].isna().mean() * 100), 4),
        }
        for col in REQUIRED_COLUMNS
    }

    pos_df = df[~df["is_negative_billing"]]

    audit_report: dict[str, Any] = {
        "raw_rows": raw_rows,
        "cleaned_rows": cleaned_rows,
        "duplicates_raw": duplicates_raw,
        "duplicates_after_normalization": duplicates_after_norm,
        "duplicates_removed": duplicates_removed,
        "missing_values_per_col": {
            "before": missing_before,
            "after": missing_after,
            "total_missing_before": int(sum(v["count"] for v in missing_before.values())),
            "total_missing_after": int(sum(v["count"] for v in missing_after.values())),
        },
        "raw_negative_billing_count": raw_negative_billing_count,
        "negative_billing_count": negative_billing_count,
        "negative_billing_pct": round(negative_billing_count / cleaned_rows * 100, 3),
        "iqr_outlier_count": iqr_outlier_count,
        "iqr_stats": {
            "q1": round(q1, 2),
            "median": round(median_b, 2),
            "q3": round(q3, 2),
            "iqr": round(iqr, 2),
            "lower_bound": round(lower_bound, 2),
            "upper_bound": round(upper_bound, 2),
        },
        "invalid_date_count": invalid_date_count,
        "invalid_age_count": invalid_age_count,
        "date_range_min": df["Date of Admission"].min().strftime("%Y-%m-%d"),
        "date_range_max": df["Date of Admission"].max().strftime("%Y-%m-%d"),
        "summary_stats": {
            "age_min": int(df["Age"].min()),
            "age_max": int(df["Age"].max()),
            "age_mean": round(float(df["Age"].mean()), 2),
            "los_min": int(df["Length of Stay"].min()),
            "los_max": int(df["Length of Stay"].max()),
            "los_mean": round(float(df["Length of Stay"].mean()), 2),
            "billing_non_neg_rows": int(len(pos_df)),
            "billing_min_all": round(float(df["Billing Amount"].min()), 2),
            "billing_max_all": round(float(df["Billing Amount"].max()), 2),
            "billing_mean_non_neg": round(float(pos_df["Billing Amount"].mean()), 2),
            "billing_median_non_neg": round(float(pos_df["Billing Amount"].median()), 2),
            "billing_std_non_neg": round(float(pos_df["Billing Amount"].std()), 2),
            "billing_total_non_neg": round(float(pos_df["Billing Amount"].sum()), 2),
        },
        "cleaning_steps": [
            {
                "step": "1. Validasi Skema & Missing Value",
                "before": f"{raw_rows:,} baris, {sum(v['count'] for v in missing_before.values())} missing value",
                "after": f"15 kolom tervalidasi, {sum(v['count'] for v in missing_after.values())} missing value",
                "action": "Memastikan kelengkapan 15 kolom wajib serta pengecekan nilai kosong.",
            },
            {
                "step": "2. Penghapusan Baris Duplikat",
                "before": f"{raw_rows:,} baris ({duplicates_raw:,} duplikat eksak)",
                "after": f"{cleaned_rows:,} baris unik",
                "action": f"Menghapus {duplicates_removed:,} baris duplikat eksak menggunakan drop_duplicates().",
            },
            {
                "step": "3. Normalisasi Teks & Kapitalisasi",
                "before": "Kapitalisasi acak pada Name (mis. Bobby JacksOn) & spasi berlebih",
                "after": "Seluruh teks di-trim & distandarisasi (Name -> Title Case)",
                "action": "Menerapkan .str.strip() dan .str.title() serta kanonisasi kategori.",
            },
            {
                "step": "4. Validasi Tanggal & Durasi Rawat",
                "before": "Kolom tanggal bertipe string/object",
                "after": f"datetime64[ns], rentang {df['Date of Admission'].min().strftime('%Y-%m-%d')} s.d. {df['Date of Admission'].max().strftime('%Y-%m-%d')}, {invalid_date_count} tanggal invalid",
                "action": "Konversi ke datetime, hitung Length of Stay (1–30 hari), validasi Discharge >= Admission.",
            },
            {
                "step": "5. Penanganan Billing Negatif & Outlier IQR",
                "before": f"{raw_negative_billing_count} baris Billing < 0 pada data mentah",
                "after": f"{negative_billing_count} baris Billing < 0 ditandai (excluded default), {iqr_outlier_count} outlier IQR",
                "action": "Flag is_negative_billing (dikecualikan default dari metrik biaya utama) & flag IQR 1.5x.",
            },
            {
                "step": "6. Feature Engineering & Anonimisasi",
                "before": "15 kolom dasar tanpa fitur turunan",
                "after": "Ditambahkan Length of Stay, Billing per Day, Year/Month/Quarter, Age Group, Patient ID",
                "action": "Membentuk fitur temporal, rasio biaya harian, kelompok usia terurut, dan ID anonim.",
            },
        ],
    }

    return df, audit_report


def resolve_raw_csv_path() -> Path | None:
    """Find available raw CSV path in preferred project locations."""
    if RAW_DATA_PATH.exists():
        return RAW_DATA_PATH
    if FALLBACK_RAW_DATA_PATH.exists():
        return FALLBACK_RAW_DATA_PATH
    return None


def run_cleaning_pipeline(
    raw_path: Path | None = None,
    processed_path: Path = PROCESSED_DATA_PATH,
    report_path: Path = CLEANING_REPORT_PATH,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run full cleaning pipeline from raw CSV and persist Parquet + audit JSON."""
    source_path = raw_path or resolve_raw_csv_path()
    if source_path is None or not source_path.exists():
        raise FileNotFoundError(
            "File healthcare_dataset.csv tidak ditemukan di data/raw/ atau dataset/raw/."
        )

    df_raw = pd.read_csv(source_path)
    df_clean, audit_report = clean_healthcare_data(df_raw)

    processed_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    df_clean.to_parquet(processed_path, index=False)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(audit_report, f, indent=2, ensure_ascii=False)

    return df_clean, audit_report


@st.cache_data(show_spinner="Memuat dan memvalidasi dataset kesehatan...")
def load_processed_data() -> tuple[pd.DataFrame | None, dict[str, Any] | None]:
    """Load cleaned Parquet dataset + audit JSON, or generate from raw CSV if needed."""
    if PROCESSED_DATA_PATH.exists() and CLEANING_REPORT_PATH.exists():
        df = pd.read_parquet(PROCESSED_DATA_PATH)
        df["Date of Admission"] = pd.to_datetime(df["Date of Admission"])
        df["Discharge Date"] = pd.to_datetime(df["Discharge Date"])
        df["Age Group"] = pd.Categorical(
            df["Age Group"], categories=AGE_GROUP_ORDER, ordered=True
        )
        with open(CLEANING_REPORT_PATH, "r", encoding="utf-8") as f:
            audit_report = json.load(f)
        return df, audit_report

    source_path = resolve_raw_csv_path()
    if source_path is None:
        return None, None

    return run_cleaning_pipeline(raw_path=source_path)


def load_from_uploaded_file(uploaded_file: Any) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load and clean an uploaded CSV file buffer directly in memory."""
    df_raw = pd.read_csv(uploaded_file)
    return clean_healthcare_data(df_raw)
