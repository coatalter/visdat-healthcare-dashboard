"""KPI computation, filtering, statistical hypothesis tests, and automated insights."""

from __future__ import annotations

from datetime import date
from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy import stats

from src.config import (
    ADMISSION_TYPE_ORDER,
    AGE_GROUP_ORDER,
    CONDITION_ORDER,
    TEST_RESULTS_ORDER,
    format_int,
    format_pct,
    format_usd,
)


def apply_filters(
    df: pd.DataFrame,
    date_range: tuple[date, date] | list[date] | None = None,
    conditions: Iterable[str] | None = None,
    genders: Iterable[str] | None = None,
    age_groups: Iterable[str] | None = None,
    admission_types: Iterable[str] | None = None,
    insurance_providers: Iterable[str] | None = None,
    include_negative_billing: bool = False,
    exclude_iqr_outliers: bool = False,
) -> pd.DataFrame:
    """Filter cleaned dataset by sidebar selections."""
    mask = pd.Series(True, index=df.index)

    if date_range and len(date_range) == 2:
        start_dt = pd.Timestamp(date_range[0])
        end_dt = pd.Timestamp(date_range[1]) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
        mask &= (df["Date of Admission"] >= start_dt) & (df["Date of Admission"] <= end_dt)

    if conditions:
        mask &= df["Medical Condition"].isin(list(conditions))
    if genders:
        mask &= df["Gender"].isin(list(genders))
    if age_groups:
        mask &= df["Age Group"].astype(str).isin(list(age_groups))
    if admission_types:
        mask &= df["Admission Type"].isin(list(admission_types))
    if insurance_providers:
        mask &= df["Insurance Provider"].isin(list(insurance_providers))

    if not include_negative_billing and "is_negative_billing" in df.columns:
        mask &= ~df["is_negative_billing"]

    if exclude_iqr_outliers and "is_billing_outlier" in df.columns:
        mask &= ~df["is_billing_outlier"]

    return df.loc[mask].copy()


def compute_kpis(
    filtered_df: pd.DataFrame,
    baseline_df: pd.DataFrame,
    total_clean_rows: int | None = None,
    include_negative_billing: bool = False,
) -> dict[str, Any]:
    """Compute top-row KPI metrics for active filtered cohort vs baseline."""
    total_filtered = int(len(filtered_df))
    total_baseline = int(len(baseline_df))
    denom = int(total_clean_rows) if total_clean_rows is not None else total_baseline

    if total_filtered == 0:
        return {
            "total_admissions": 0,
            "pct_of_total": 0.0,
            "avg_billing": 0.0,
            "avg_billing_delta": 0.0,
            "total_billing": 0.0,
            "avg_los": 0.0,
            "top_condition": "-",
            "top_condition_count": 0,
            "top_condition_pct": 0.0,
            "include_negative_billing": include_negative_billing,
        }

    avg_billing = float(filtered_df["Billing Amount"].mean())
    base_avg_billing = float(baseline_df["Billing Amount"].mean()) if total_baseline > 0 else avg_billing
    avg_billing_delta = avg_billing - base_avg_billing

    cond_counts = filtered_df["Medical Condition"].value_counts()
    top_condition = str(cond_counts.index[0])
    top_condition_count = int(cond_counts.iloc[0])
    top_condition_pct = top_condition_count / total_filtered * 100.0

    return {
        "total_admissions": total_filtered,
        "pct_of_total": (total_filtered / denom * 100.0) if denom > 0 else 0.0,
        "avg_billing": avg_billing,
        "avg_billing_delta": avg_billing_delta,
        "total_billing": float(filtered_df["Billing Amount"].sum()),
        "avg_los": float(filtered_df["Length of Stay"].mean()),
        "top_condition": top_condition,
        "top_condition_count": top_condition_count,
        "top_condition_pct": top_condition_pct,
        "include_negative_billing": include_negative_billing,
    }


def _cramers_v(chi2_stat: float, n: int, r: int, c: int) -> float:
    """Compute bias-unadjusted Cramer's V effect size for contingency table."""
    min_dim = min(r - 1, c - 1)
    if n <= 0 or min_dim <= 0:
        return 0.0
    return float(np.sqrt(chi2_stat / (n * min_dim)))


def _chi_square_summary(df: pd.DataFrame, col_a: str, col_b: str) -> dict[str, Any]:
    """Run Pearson Chi-Square test of independence between two categorical columns."""
    ct = pd.crosstab(df[col_a], df[col_b])
    chi2, p_val, dof, _ = stats.chi2_contingency(ct)
    n = int(ct.to_numpy().sum())
    v = _cramers_v(float(chi2), n, ct.shape[0], ct.shape[1])
    return {
        "variables": f"{col_a} vs {col_b}",
        "n": n,
        "chi2": round(float(chi2), 4),
        "dof": int(dof),
        "p_value": round(float(p_val), 6),
        "cramers_v": round(v, 4),
        "significant_05": bool(p_val < 0.05),
    }


def _anova_summary(df: pd.DataFrame, group_col: str, target_col: str) -> dict[str, Any]:
    """Run one-way ANOVA across groups of a categorical feature."""
    groups = [
        grp[target_col].dropna().to_numpy()
        for _, grp in df.groupby(group_col, observed=True)
        if len(grp) > 1
    ]
    if len(groups) < 2:
        return {
            "grouping": group_col,
            "target": target_col,
            "f_stat": 0.0,
            "p_value": 1.0,
            "significant_05": False,
        }
    f_stat, p_val = stats.f_oneway(*groups)
    return {
        "grouping": group_col,
        "target": target_col,
        "f_stat": round(float(f_stat), 4),
        "p_value": round(float(p_val), 6),
        "significant_05": bool(p_val < 0.05),
    }


def compute_statistical_tests(df: pd.DataFrame) -> dict[str, Any]:
    """Compute inferential statistical tests (Pearson r, Chi-Square, ANOVA)."""
    billing_df = (
        df.loc[~df["is_negative_billing"]] if "is_negative_billing" in df.columns else df
    )

    valid_corr = billing_df[["Length of Stay", "Billing Amount"]].dropna()
    if len(valid_corr) >= 3:
        r_val, p_corr = stats.pearsonr(
            valid_corr["Length of Stay"].astype(float),
            valid_corr["Billing Amount"].astype(float),
        )
    else:
        r_val, p_corr = 0.0, 1.0

    return {
        "pearson_los_vs_billing": {
            "n": int(len(valid_corr)),
            "r": round(float(r_val), 5),
            "p_value": round(float(p_corr), 6),
            "significant_05": bool(p_corr < 0.05),
        },
        "chi_square": {
            "condition_vs_gender": _chi_square_summary(df, "Medical Condition", "Gender"),
            "condition_vs_age_group": _chi_square_summary(df, "Medical Condition", "Age Group"),
            "condition_vs_admission_type": _chi_square_summary(
                df, "Medical Condition", "Admission Type"
            ),
            "condition_vs_test_results": _chi_square_summary(
                df, "Medical Condition", "Test Results"
            ),
        },
        "anova": {
            "billing_by_condition": _anova_summary(
                billing_df, "Medical Condition", "Billing Amount"
            ),
            "billing_by_insurance": _anova_summary(
                billing_df, "Insurance Provider", "Billing Amount"
            ),
        },
    }


def generate_tab_insights(
    filtered_df: pd.DataFrame, baseline_df: pd.DataFrame, tab_key: str
) -> list[str]:
    """Generate concise, data-driven Bahasa Indonesia insight bullets for a tab."""
    if filtered_df.empty:
        return ["Tidak ada data yang cocok dengan kombinasi filter saat ini."]

    n = len(filtered_df)

    if tab_key == "trends":
        cond_counts = filtered_df["Medical Condition"].value_counts()
        top_cond = str(cond_counts.index[0])
        top_cnt = int(cond_counts.iloc[0])
        low_cond = str(cond_counts.index[-1])
        low_cnt = int(cond_counts.iloc[-1])

        adm_counts = filtered_df["Admission Type"].value_counts()
        top_adm = str(adm_counts.index[0])
        top_adm_pct = adm_counts.iloc[0] / n * 100.0

        test_counts = filtered_df["Test Results"].value_counts()
        abn_cnt = int(test_counts.get("Abnormal", 0))
        abn_pct = abn_cnt / n * 100.0

        monthly = filtered_df.groupby("Admission Month").size()
        peak_month = str(monthly.idxmax())
        peak_month_cnt = int(monthly.max())

        return [
            f"Pada filter aktif ({format_int(n)} admisi), kondisi terbanyak adalah {top_cond} ({format_int(top_cnt)} kasus; {format_pct(top_cnt / n * 100)}), sedangkan terendah adalah {low_cond} ({format_int(low_cnt)} kasus).",
            f"Jenis admisi paling dominan adalah {top_adm} ({format_pct(top_adm_pct)}), dengan puncak volume bulanan terjadi pada {peak_month} ({format_int(peak_month_cnt)} admisi).",
            f"Proporsi hasil tes medis Abnormal tercatat sebesar {format_pct(abn_pct)} ({format_int(abn_cnt)} kasus) di seluruh diagnosis aktif.",
        ]

    if tab_key == "billing":
        cond_mean = (
            filtered_df.groupby("Medical Condition")["Billing Amount"]
            .agg(["mean", "median"])
            .sort_values("mean", ascending=False)
        )
        hi_cond = str(cond_mean.index[0])
        hi_val = float(cond_mean.iloc[0]["mean"])
        lo_cond = str(cond_mean.index[-1])
        lo_val = float(cond_mean.iloc[-1]["mean"])

        ins_mean = (
            filtered_df.groupby("Insurance Provider")["Billing Amount"]
            .mean()
            .sort_values(ascending=False)
        )
        hi_ins = str(ins_mean.index[0])
        lo_ins = str(ins_mean.index[-1])
        ins_gap = float(ins_mean.iloc[0] - ins_mean.iloc[-1])

        valid_corr = filtered_df[["Length of Stay", "Billing Amount"]].dropna()
        r_val = (
            float(
                stats.pearsonr(
                    valid_corr["Length of Stay"].astype(float),
                    valid_corr["Billing Amount"].astype(float),
                )[0]
            )
            if len(valid_corr) >= 3
            else 0.0
        )

        return [
            f"Rata-rata biaya tertinggi berada pada {hi_cond} ({format_usd(hi_val)}) dan terendah pada {lo_cond} ({format_usd(lo_val)}), dengan selisih {format_usd(hi_val - lo_val)}.",
            f"Di antara penyedia asuransi aktif, {hi_ins} memiliki rata-rata tagihan tertinggi ({format_usd(float(ins_mean.iloc[0]))}) dibandingkan {lo_ins} ({format_usd(float(ins_mean.iloc[-1]))}), berselisih {format_usd(ins_gap)}.",
            f"Korelasi Pearson antara Length of Stay dan Billing Amount sangat lemah (r = {r_val:.4f}), menunjukkan bahwa pada dataset sintetis ini tarif total tidak meningkat secara linear terhadap durasi rawat.",
        ]

    if tab_key == "demographics":
        age_counts = filtered_df["Age Group"].value_counts()
        top_age = str(age_counts.index[0])
        top_age_cnt = int(age_counts.iloc[0])

        gender_counts = filtered_df["Gender"].value_counts()
        male_cnt = int(gender_counts.get("Male", 0))
        female_cnt = int(gender_counts.get("Female", 0))

        blood_counts = filtered_df["Blood Type"].value_counts()
        top_blood = str(blood_counts.index[0])
        top_blood_pct = blood_counts.iloc[0] / n * 100.0

        med_counts = filtered_df["Medication"].value_counts()
        top_med = str(med_counts.index[0])
        top_med_cnt = int(med_counts.iloc[0])

        return [
            f"Kelompok usia dominan adalah {top_age} dengan {format_int(top_age_cnt)} pasien ({format_pct(top_age_cnt / n * 100)}), dengan komposisi gender Female {format_int(female_cnt)} ({format_pct(female_cnt / n * 100)}) dan Male {format_int(male_cnt)} ({format_pct(male_cnt / n * 100)}).",
            f"Golongan darah terbanyak adalah {top_blood} ({format_pct(top_blood_pct)}), sementara resep obat yang paling sering muncul adalah {top_med} ({format_int(top_med_cnt)} admisi).",
            "Sebaran kondisi medis lintas kelompok usia dan gender cenderung merata—karakteristik khas dataset sintetis berbasis Faker dengan probabilitas sampling mendekati seragam.",
        ]

    return []


def build_insights_summary(df: pd.DataFrame, audit_report: dict[str, Any]) -> dict[str, Any]:
    """Build complete verified statistical & descriptive summary for outputs/insights_summary.json."""
    billing_df = df.loc[~df["is_negative_billing"]].copy()

    # Condition breakdown
    cond_stats = []
    for cond in CONDITION_ORDER:
        sub_all = df[df["Medical Condition"] == cond]
        sub_bill = billing_df[billing_df["Medical Condition"] == cond]
        cond_stats.append(
            {
                "condition": cond,
                "count": int(len(sub_all)),
                "pct": round(len(sub_all) / len(df) * 100.0, 2),
                "avg_los": round(float(sub_all["Length of Stay"].mean()), 2),
                "billing_mean": round(float(sub_bill["Billing Amount"].mean()), 2),
                "billing_median": round(float(sub_bill["Billing Amount"].median()), 2),
                "billing_std": round(float(sub_bill["Billing Amount"].std()), 2),
                "billing_min": round(float(sub_bill["Billing Amount"].min()), 2),
                "billing_max": round(float(sub_bill["Billing Amount"].max()), 2),
                "billing_total": round(float(sub_bill["Billing Amount"].sum()), 2),
            }
        )

    # Insurance breakdown
    ins_stats = []
    for ins, grp in billing_df.groupby("Insurance Provider"):
        ins_stats.append(
            {
                "insurance_provider": str(ins),
                "count_non_neg": int(len(grp)),
                "billing_mean": round(float(grp["Billing Amount"].mean()), 2),
                "billing_median": round(float(grp["Billing Amount"].median()), 2),
                "billing_total": round(float(grp["Billing Amount"].sum()), 2),
                "billing_per_day_mean": round(float(grp["Billing per Day"].mean()), 2),
            }
        )
    ins_stats.sort(key=lambda x: x["billing_mean"], reverse=True)

    # Admission type breakdown
    adm_stats = []
    for adm in ADMISSION_TYPE_ORDER:
        sub_all = df[df["Admission Type"] == adm]
        sub_bill = billing_df[billing_df["Admission Type"] == adm]
        adm_stats.append(
            {
                "admission_type": adm,
                "count": int(len(sub_all)),
                "pct": round(len(sub_all) / len(df) * 100.0, 2),
                "billing_mean": round(float(sub_bill["Billing Amount"].mean()), 2),
                "avg_los": round(float(sub_all["Length of Stay"].mean()), 2),
            }
        )

    # Test results breakdown
    test_stats = []
    for tr in TEST_RESULTS_ORDER:
        sub = df[df["Test Results"] == tr]
        test_stats.append(
            {
                "test_result": tr,
                "count": int(len(sub)),
                "pct": round(len(sub) / len(df) * 100.0, 2),
            }
        )

    # Gender breakdown
    gender_stats = []
    for g in sorted(df["Gender"].unique()):
        sub_all = df[df["Gender"] == g]
        sub_bill = billing_df[billing_df["Gender"] == g]
        gender_stats.append(
            {
                "gender": str(g),
                "count": int(len(sub_all)),
                "pct": round(len(sub_all) / len(df) * 100.0, 2),
                "avg_age": round(float(sub_all["Age"].mean()), 2),
                "billing_mean": round(float(sub_bill["Billing Amount"].mean()), 2),
            }
        )

    # Age group breakdown
    age_stats = []
    for ag in AGE_GROUP_ORDER:
        sub_all = df[df["Age Group"].astype(str) == ag]
        sub_bill = billing_df[billing_df["Age Group"].astype(str) == ag]
        age_stats.append(
            {
                "age_group": ag,
                "count": int(len(sub_all)),
                "pct": round(len(sub_all) / len(df) * 100.0, 2),
                "billing_mean": round(float(sub_bill["Billing Amount"].mean()), 2),
            }
        )

    # Blood type & Medication breakdown
    blood_counts = {
        str(k): int(v) for k, v in df["Blood Type"].value_counts().items()
    }
    med_counts = {
        str(k): int(v) for k, v in df["Medication"].value_counts().items()
    }

    # Temporal peaks (monthly & yearly)
    monthly_counts = df.groupby("Admission Month").size()
    yearly_counts = df.groupby("Admission Year").size()

    # Heatmap max/min cell for Condition x Admission Type
    pivot_cost = billing_df.pivot_table(
        index="Medical Condition",
        columns="Admission Type",
        values="Billing Amount",
        aggfunc="mean",
    )
    max_cell = pivot_cost.stack().idxmax()
    min_cell = pivot_cost.stack().idxmin()

    return {
        "dataset_scope": {
            "cleaned_rows": int(len(df)),
            "non_negative_billing_rows": int(len(billing_df)),
            "negative_billing_rows_excluded_from_cost": int(
                audit_report["negative_billing_count"]
            ),
            "date_min": audit_report["date_range_min"],
            "date_max": audit_report["date_range_max"],
        },
        "overall_kpis": {
            "total_admissions": int(len(df)),
            "avg_billing_usd": round(float(billing_df["Billing Amount"].mean()), 2),
            "median_billing_usd": round(float(billing_df["Billing Amount"].median()), 2),
            "total_billing_usd": round(float(billing_df["Billing Amount"].sum()), 2),
            "avg_los_days": round(float(df["Length of Stay"].mean()), 2),
            "avg_age_years": round(float(df["Age"].mean()), 2),
        },
        "by_condition": cond_stats,
        "by_insurance": ins_stats,
        "by_admission_type": adm_stats,
        "by_test_results": test_stats,
        "by_gender": gender_stats,
        "by_age_group": age_stats,
        "by_blood_type": blood_counts,
        "by_medication": med_counts,
        "temporal": {
            "yearly_counts": {str(int(k)): int(v) for k, v in yearly_counts.items()},
            "peak_month": str(monthly_counts.idxmax()),
            "peak_month_count": int(monthly_counts.max()),
            "lowest_month": str(monthly_counts.idxmin()),
            "lowest_month_count": int(monthly_counts.min()),
            "num_months": int(len(monthly_counts)),
        },
        "condition_x_admission_billing_extremes": {
            "highest_combo": f"{max_cell[0]} × {max_cell[1]}",
            "highest_mean_usd": round(float(pivot_cost.loc[max_cell]), 2),
            "lowest_combo": f"{min_cell[0]} × {min_cell[1]}",
            "lowest_mean_usd": round(float(pivot_cost.loc[min_cell]), 2),
        },
        "statistical_tests": compute_statistical_tests(df),
    }
