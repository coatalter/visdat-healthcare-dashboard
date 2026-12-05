"""Reusable Streamlit UI components adhering to Impeccable Operate Mode."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from src.config import CSS_PATH, format_int, format_pct, format_usd


def inject_custom_css() -> None:
    """Inject clinical light theme stylesheet from assets/styles.css."""
    if CSS_PATH.exists():
        css_text = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)


def render_header(
    date_min: str,
    date_max: str,
    filtered_count: int,
    total_count: int,
) -> None:
    """Render top Operate-Mode header with active date window and cohort badge."""
    pct = (filtered_count / total_count * 100.0) if total_count > 0 else 0.0
    html_block = f"""
    <header class="clinical-header">
      <div>
        <h1>Healthcare Analytics &amp; Patient Insights Dashboard</h1>
        <p class="clinical-subtitle">
          Analisis tren penyakit, struktur biaya pengobatan, demografi pasien, dan audit kualitas data.
        </p>
      </div>
      <div class="header-badges">
        <span class="clinical-badge">Periode: {html.escape(date_min)} s.d. {html.escape(date_max)}</span>
        <span class="clinical-badge clinical-badge--accent">
          Kohort Aktif: {format_int(filtered_count)} / {format_int(total_count)} ({format_pct(pct)})
        </span>
      </div>
    </header>
    """
    st.markdown(html_block, unsafe_allow_html=True)


def _kpi_card_html(label: str, value: str, sub: str, sub_class: str = "") -> str:
    cls = f"kpi-sub {sub_class}".strip()
    return (
        '<div class="kpi-card">'
        f'<div class="kpi-label">{html.escape(label)}</div>'
        f'<div class="kpi-value">{html.escape(value)}</div>'
        f'<div class="{cls}">{html.escape(sub)}</div>'
        "</div>"
    )


def render_kpi_row(kpis: dict[str, Any]) -> None:
    """Render 5 top-level KPI cards in a balanced horizontal row."""
    delta = float(kpis["avg_billing_delta"])
    if abs(delta) < 0.01:
        delta_str = "Sama dengan rata-rata baseline"
        delta_cls = ""
    elif delta > 0:
        delta_str = f"+{format_usd(delta)} vs rata-rata total"
        delta_cls = "kpi-sub--warning"
    else:
        delta_str = f"{format_usd(delta)} vs rata-rata total"
        delta_cls = "kpi-sub--positive"

    include_neg = bool(kpis.get("include_negative_billing", False))
    pct_suffix = "dari data bersih (termasuk < $0)" if include_neg else "dari data bersih (billing ≥ $0)"

    cols = st.columns(5, gap="medium")
    cards = [
        (
            "Total Admisi Pasien",
            format_int(kpis["total_admissions"]),
            f"{format_pct(kpis['pct_of_total'])} {pct_suffix}",
            "",
        ),
        (
            "Rata-rata Biaya",
            format_usd(kpis["avg_billing"]),
            delta_str,
            delta_cls,
        ),
        (
            "Total Biaya Pengobatan",
            format_usd(kpis["total_billing"], decimals=0),
            "Akumulasi tagihan kohort aktif",
            "",
        ),
        (
            "Rata-rata Lama Rawat",
            f"{kpis['avg_los']:.1f} Hari",
            "Durasi rawat inap pasien",
            "",
        ),
        (
            "Kondisi Terbanyak",
            str(kpis["top_condition"]),
            f"{format_int(kpis['top_condition_count'])} kasus ({format_pct(kpis['top_condition_pct'])})",
            "",
        ),
    ]
    for col, (lbl, val, sub, sub_cls) in zip(cols, cards):
        with col:
            st.markdown(_kpi_card_html(lbl, val, sub, sub_cls), unsafe_allow_html=True)


def render_section_header(title: str, caption: str) -> None:
    """Render semantic h2 section heading with concise caption."""
    st.markdown(
        f'<h2 class="section-heading">{html.escape(title)}</h2>'
        f'<p class="section-caption">{html.escape(caption)}</p>',
        unsafe_allow_html=True,
    )


def render_insight_callout(title: str, bullets: list[str]) -> None:
    """Render left-accented clinical insight box."""
    items = "".join(f"<li>{html.escape(b)}</li>" for b in bullets)
    st.markdown(
        f"""
        <section class="insight-callout">
          <h3>{html.escape(title)}</h3>
          <ul>{items}</ul>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_audit_cards(audit_report: dict[str, Any]) -> None:
    """Render 5 data quality audit KPI cards for Tab 4."""
    cols = st.columns(5, gap="medium")
    cards = [
        (
            "Baris Data Mentah",
            format_int(audit_report["raw_rows"]),
            f"Menjadi {format_int(audit_report['cleaned_rows'])} baris unik",
            "",
        ),
        (
            "Duplikat Dihapus",
            format_int(audit_report["duplicates_removed"]),
            "Exact duplicate rows",
            "kpi-sub--positive",
        ),
        (
            "Missing Value",
            format_int(audit_report["missing_values_per_col"]["total_missing_after"]),
            f"Sebelum cleaning: {format_int(audit_report['missing_values_per_col']['total_missing_before'])}",
            "kpi-sub--positive",
        ),
        (
            "Billing Negatif (< $0)",
            format_int(audit_report["negative_billing_count"]),
            f"{audit_report['negative_billing_pct']:.2f}% (dikecualikan default)",
            "kpi-sub--warning",
        ),
        (
            "Outlier IQR (1.5x)",
            format_int(audit_report["iqr_outlier_count"]),
            f"Batas atas: {format_usd(audit_report['iqr_stats']['upper_bound'], decimals=0)}",
            "",
        ),
    ]
    for col, (lbl, val, sub, sub_cls) in zip(cols, cards):
        with col:
            st.markdown(_kpi_card_html(lbl, val, sub, sub_cls), unsafe_allow_html=True)


def render_ethics_footer() -> None:
    """Render transparent data ethics and synthetic-data disclosure footer."""
    st.markdown(
        """
        <footer class="ethics-footer">
          <strong>Catatan Etika Data &amp; Transparansi:</strong>
          Dataset bersumber dari <em>Kaggle Healthcare Dataset</em> (<code>prasad22/healthcare-dataset</code>)
          yang bersifat <strong>data sintetis</strong> (dibuat menggunakan Python <code>Faker</code> untuk keperluan akademik)
          dan tidak merepresentasikan rekam medis pasien nyata. Demi prinsip privasi dan agregasi, kolom <code>Name</code>
          tidak pernah ditampilkan pada grafik analitik dan disembunyikan secara default pada tabel eksplorasi.
        </footer>
        """,
        unsafe_allow_html=True,
    )
