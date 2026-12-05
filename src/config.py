"""Configuration constants, palettes, ordered categories, and formatters."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# File paths
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "healthcare_dataset.csv"
FALLBACK_RAW_DATA_PATH = BASE_DIR / "dataset" / "raw" / "healthcare_dataset.csv"
PROCESSED_DATA_PATH = BASE_DIR / "data" / "processed" / "healthcare_cleaned.parquet"
CLEANING_REPORT_PATH = BASE_DIR / "outputs" / "cleaning_report.json"
INSIGHTS_SUMMARY_PATH = BASE_DIR / "outputs" / "insights_summary.json"
FIGURES_DIR = BASE_DIR / "outputs" / "figures"
REPORT_PATH = BASE_DIR / "docs" / "LAPORAN_PROJECT.md"
CSS_PATH = BASE_DIR / "assets" / "styles.css"

# Required 15 raw dataset columns
REQUIRED_COLUMNS = [
    "Name",
    "Age",
    "Gender",
    "Blood Type",
    "Medical Condition",
    "Date of Admission",
    "Doctor",
    "Hospital",
    "Insurance Provider",
    "Billing Amount",
    "Room Number",
    "Admission Type",
    "Discharge Date",
    "Medication",
    "Test Results",
]

# Canonical ordered categories
AGE_GROUP_ORDER = [
    "<18 (Anak/Remaja)",
    "18–34 (Dewasa Muda)",
    "35–49 (Dewasa)",
    "50–64 (Pra-Lansia)",
    "65+ (Lansia)",
]
ADMISSION_TYPE_ORDER = ["Emergency", "Urgent", "Elective"]
TEST_RESULTS_ORDER = ["Normal", "Inconclusive", "Abnormal"]
CONDITION_ORDER = [
    "Arthritis",
    "Asthma",
    "Cancer",
    "Diabetes",
    "Hypertension",
    "Obesity",
]

# Design tokens — Clean Clinical Light Theme (Impeccable Operate Mode)
THEME_COLORS = {
    "bg_canvas": "#F8FAFC",
    "bg_surface": "#FFFFFF",
    "border_subtle": "#E2E8F0",
    "text_primary": "#0F172A",
    "text_secondary": "#475569",
    "text_muted": "#64748B",
    "accent_primary": "#0F766E",
    "accent_secondary": "#0284C7",
    "alert_warning": "#D97706",
    "alert_danger": "#DC2626",
}

# Colorblind-safe Okabe-Ito-inspired categorical condition palette
CONDITION_COLORS = {
    "Arthritis": "#0F766E",
    "Asthma": "#0284C7",
    "Cancer": "#B91C1C",
    "Diabetes": "#D97706",
    "Hypertension": "#7C3AED",
    "Obesity": "#BE185D",
}

ADMISSION_COLORS = {
    "Emergency": "#DC2626",
    "Urgent": "#D97706",
    "Elective": "#0F766E",
}

TEST_RESULT_COLORS = {
    "Normal": "#0F766E",
    "Inconclusive": "#D97706",
    "Abnormal": "#DC2626",
}

GENDER_COLORS = {
    "Male": "#0284C7",
    "Female": "#0F766E",
}

TEAL_COLORSCALE = [
    [0.0, "#F0FDFA"],
    [0.25, "#CCFBF1"],
    [0.5, "#5EEAD4"],
    [0.75, "#14B8A6"],
    [0.9, "#0F766E"],
    [1.0, "#115E59"],
]

FONT_FAMILY = "'IBM Plex Sans', 'Segoe UI', system-ui, -apple-system, sans-serif"


def format_usd(value: float, decimals: int = 2) -> str:
    """Format numeric value as USD string with thousand separators."""
    if value is None:
        return "$0.00"
    if value < 0:
        return f"-${abs(value):,.{decimals}f}"
    return f"${value:,.{decimals}f}"


def format_int(value: int | float) -> str:
    """Format integer with comma thousand separators."""
    if value is None:
        return "0"
    return f"{int(round(value)):,}"


def format_pct(value: float, decimals: int = 1) -> str:
    """Format percentage value (0-100 scale)."""
    if value is None:
        return "0.0%"
    return f"{value:.{decimals}f}%"
