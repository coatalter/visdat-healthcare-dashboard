"""CLI script to execute data cleaning, feature engineering, and audit JSON generation."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import CLEANING_REPORT_PATH, PROCESSED_DATA_PATH
from src.data_loader import run_cleaning_pipeline


def main() -> int:
    print("Menjalankan pipeline EDA & pembersihan data...")
    df_clean, audit = run_cleaning_pipeline()

    print(f"Dataset bersih disimpan ke : {PROCESSED_DATA_PATH}")
    print(f"Laporan audit disimpan ke  : {CLEANING_REPORT_PATH}")
    print("-" * 60)
    print(f"Baris mentah               : {audit['raw_rows']:,}")
    print(f"Duplikat dihapus           : {audit['duplicates_removed']:,}")
    print(f"Baris bersih               : {audit['cleaned_rows']:,}")
    print(
        f"Missing value (sebelum/sesudah): "
        f"{audit['missing_values_per_col']['total_missing_before']} / "
        f"{audit['missing_values_per_col']['total_missing_after']}"
    )
    print(f"Billing negatif (< $0)     : {audit['negative_billing_count']:,}")
    print(f"Outlier IQR                : {audit['iqr_outlier_count']:,}")
    print(f"Tanggal invalid (LOS < 0)  : {audit['invalid_date_count']:,}")
    print(f"Rentang tanggal admisi     : {audit['date_range_min']} s.d. {audit['date_range_max']}")
    print("Ringkasan metrik (non-negatif):")
    print(json.dumps(audit["summary_stats"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
