"""Modular Plotly visualization builders adhering to clinical design & Tufte/Few rules."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats

from src.config import (
    ADMISSION_COLORS,
    ADMISSION_TYPE_ORDER,
    AGE_GROUP_ORDER,
    CONDITION_COLORS,
    CONDITION_ORDER,
    FONT_FAMILY,
    GENDER_COLORS,
    TEAL_COLORSCALE,
    TEST_RESULT_COLORS,
    TEST_RESULTS_ORDER,
    THEME_COLORS,
)


def apply_clinical_layout(
    fig: go.Figure,
    title: str,
    subtitle: str,
    x_title: str = "",
    y_title: str = "",
    height: int = 440,
    show_legend: bool = True,
    top_margin: int = 92,
) -> go.Figure:
    """Apply consistent Clean Clinical Light theme and typography to any Plotly figure."""
    title_html = (
        f"<b>{title}</b>"
        f"<br><span style='font-size:12px;color:{THEME_COLORS['text_secondary']};font-weight:400'>{subtitle}</span>"
    )

    fig.update_layout(
        title=dict(
            text=title_html,
            x=0.0,
            xanchor="left",
            y=0.97,
            yanchor="top",
            font=dict(size=15, color=THEME_COLORS["text_primary"], family=FONT_FAMILY),
        ),
        font=dict(family=FONT_FAMILY, size=12, color=THEME_COLORS["text_primary"]),
        paper_bgcolor=THEME_COLORS["bg_surface"],
        plot_bgcolor=THEME_COLORS["bg_surface"],
        height=height,
        margin=dict(l=72, r=32, t=top_margin, b=56),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(255,255,255,0)",
            font=dict(size=11, color=THEME_COLORS["text_secondary"]),
            title_text="",
        ),
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#0F172A",
            font=dict(family=FONT_FAMILY, size=12, color="#FFFFFF"),
        ),
    )

    fig.update_xaxes(
        title_text=x_title,
        title_font=dict(size=12, color=THEME_COLORS["text_secondary"]),
        title_standoff=12,
        tickfont=dict(size=11, color=THEME_COLORS["text_secondary"]),
        gridcolor=THEME_COLORS["border_subtle"],
        linecolor=THEME_COLORS["border_subtle"],
        zerolinecolor=THEME_COLORS["border_subtle"],
        automargin=True,
    )
    fig.update_yaxes(
        title_text=y_title,
        title_font=dict(size=12, color=THEME_COLORS["text_secondary"]),
        title_standoff=14,
        tickfont=dict(size=11, color=THEME_COLORS["text_secondary"]),
        gridcolor=THEME_COLORS["border_subtle"],
        linecolor=THEME_COLORS["border_subtle"],
        zerolinecolor=THEME_COLORS["border_subtle"],
        automargin=True,
    )
    return fig


def _add_contrast_heatmap_annotations(
    fig: go.Figure,
    x_labels: list[Any],
    y_labels: list[Any],
    z_vals: np.ndarray,
    text_grid: list[list[str]],
) -> None:
    """Add cell annotations with WCAG-safe light/dark text contrast against TEAL_COLORSCALE."""
    finite_vals = z_vals[np.isfinite(z_vals)]
    if finite_vals.size == 0:
        return
    z_min = float(finite_vals.min())
    z_max = float(finite_vals.max())
    span = (z_max - z_min) if z_max > z_min else 1.0

    annotations = []
    for r_idx, y_val in enumerate(y_labels):
        for c_idx, x_val in enumerate(x_labels):
            val = z_vals[r_idx, c_idx]
            norm = ((float(val) - z_min) / span) if np.isfinite(val) else 0.0
            font_color = "#FFFFFF" if norm >= 0.56 else THEME_COLORS["text_primary"]
            annotations.append(
                dict(
                    x=x_val,
                    y=y_val,
                    text=text_grid[r_idx][c_idx],
                    showarrow=False,
                    font=dict(size=12, color=font_color, family=FONT_FAMILY),
                )
            )
    fig.update_layout(annotations=annotations)


def chart_disease_trend(
    df: pd.DataFrame,
    granularity: str = "Kuartalan",
    highlight_condition: str | None = None,
    exclude_partial_edges: bool = False,
) -> go.Figure:
    """1. Multi-line chart of admission trends over time per Medical Condition."""
    col_map = {
        "Bulanan": ("Admission Month", "Bulan Admisi"),
        "Kuartalan": ("Admission Quarter", "Kuartal Admisi"),
        "Tahunan": ("Admission Year", "Tahun Admisi"),
    }
    time_col, x_label = col_map.get(granularity, ("Admission Quarter", "Kuartal Admisi"))

    grouped = (
        df.groupby([time_col, "Medical Condition"])
        .size()
        .reset_index(name="Admissions")
        .sort_values(time_col)
    )
    if granularity == "Tahunan":
        grouped[time_col] = grouped[time_col].astype(str)

    # Optionally trim incomplete leading/trailing periods to prevent artificial edge drops
    trimmed_edges = False
    periods = sorted(grouped[time_col].unique().tolist())
    if exclude_partial_edges and len(periods) >= 3 and "Date of Admission" in df.columns:
        min_dt = df["Date of Admission"].min()
        max_dt = df["Date of Admission"].max()
        if granularity == "Bulanan":
            drop_first = min_dt.day > 1
            drop_last = not max_dt.is_month_end
        elif granularity == "Kuartalan":
            drop_first = not min_dt.is_quarter_start
            drop_last = not max_dt.is_quarter_end
        else:
            drop_first = not min_dt.is_year_start
            drop_last = not max_dt.is_year_end

        keep_periods = periods[:]
        if drop_first and len(keep_periods) > 2:
            keep_periods = keep_periods[1:]
            trimmed_edges = True
        if drop_last and len(keep_periods) > 1:
            keep_periods = keep_periods[:-1]
            trimmed_edges = True
        grouped = grouped[grouped[time_col].isin(keep_periods)]

    active_highlight = (
        highlight_condition
        if highlight_condition and highlight_condition != "Semua"
        else None
    )
    if active_highlight:
        draw_order = [c for c in CONDITION_ORDER if c != active_highlight] + [active_highlight]
    else:
        draw_order = list(CONDITION_ORDER)

    fig = go.Figure()
    for cond in draw_order:
        sub = grouped[grouped["Medical Condition"] == cond]
        if sub.empty:
            continue
        is_muted = active_highlight is not None and cond != active_highlight
        line_color = "#CBD5E1" if is_muted else CONDITION_COLORS[cond]
        line_width = 1.4 if is_muted else (3.2 if active_highlight == cond else 2.2)
        trace_opacity = 0.55 if is_muted else 1.0
        mode = "lines+markers" if (granularity != "Bulanan" and not is_muted) else "lines"

        fig.add_trace(
            go.Scatter(
                x=sub[time_col],
                y=sub["Admissions"],
                mode=mode,
                name=cond,
                opacity=trace_opacity,
                line=dict(color=line_color, width=line_width),
                marker=dict(size=6, color=line_color),
                hovertemplate=(
                    f"<b>{cond}</b><br>"
                    f"{x_label}: %{{x}}<br>"
                    "Jumlah Admisi: %{y:,} pasien<extra></extra>"
                ),
            )
        )

    edge_note = (
        "Periode parsial awal/akhir disembunyikan"
        if trimmed_edges
        else "Catatan: awal/akhir rentang dapat mencakup periode parsial"
    )
    focus_note = f"Sorotan: {active_highlight} | " if active_highlight else ""
    apply_clinical_layout(
        fig,
        title=f"Tren {granularity} Admisi Pasien per Kondisi Medis",
        subtitle=f"Satuan: Jumlah admisi pasien | {focus_note}{edge_note}",
        x_title=x_label,
        y_title="Jumlah Admisi (Pasien)",
        height=440,
        top_margin=104,
    )
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(showgrid=False, type="category" if granularity == "Tahunan" else None)
    return fig


def chart_condition_counts(df: pd.DataFrame) -> go.Figure:
    """2. Horizontal bar chart of total admissions per Medical Condition (baseline 0)."""
    counts = df["Medical Condition"].value_counts().reset_index()
    counts.columns = ["Medical Condition", "Count"]
    total = counts["Count"].sum()
    counts["Pct"] = counts["Count"] / total * 100.0 if total > 0 else 0.0
    counts = counts.sort_values("Count", ascending=True)

    colors = [CONDITION_COLORS.get(c, THEME_COLORS["accent_primary"]) for c in counts["Medical Condition"]]
    labels = [f"{cnt:,} ({pct:.1f}%)" for cnt, pct in zip(counts["Count"], counts["Pct"])]

    fig = go.Figure(
        go.Bar(
            x=counts["Count"],
            y=counts["Medical Condition"],
            orientation="h",
            marker=dict(color=colors),
            text=labels,
            textposition="outside",
            textfont=dict(size=11, color=THEME_COLORS["text_primary"]),
            customdata=counts["Pct"],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Jumlah Kasus: %{x:,} pasien<br>"
                "Proporsi: %{customdata:.2f}%<extra></extra>"
            ),
        )
    )

    max_x = float(counts["Count"].max()) if not counts.empty else 10.0
    apply_clinical_layout(
        fig,
        title="Distribusi Total Kasus per Kondisi Medis",
        subtitle="Satuan: Jumlah pasien & persentase dari kohort aktif | Sumbu X dimulai dari 0",
        x_title="Jumlah Pasien",
        y_title="",
        height=400,
        show_legend=False,
        top_margin=76,
    )
    fig.update_xaxes(range=[0, max_x * 1.24], rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    return fig


def chart_admission_by_condition(df: pd.DataFrame, normalize: bool = False) -> go.Figure:
    """3. Stacked bar chart of Admission Type per Medical Condition (Count or 100%)."""
    ct = pd.crosstab(df["Medical Condition"], df["Admission Type"])
    for adm in ADMISSION_TYPE_ORDER:
        if adm not in ct.columns:
            ct[adm] = 0
    ct = ct[ADMISSION_TYPE_ORDER]

    if normalize:
        row_sums = ct.sum(axis=1).replace(0, 1)
        plot_df = ct.div(row_sums, axis=0) * 100.0
        y_title = "Proporsi Admisi (%)"
        subtitle = "Satuan: Persentase komposisi jenis admisi per kondisi medis (100% stacked, baseline 0)"
    else:
        plot_df = ct
        y_title = "Jumlah Admisi (Pasien)"
        subtitle = "Satuan: Jumlah pasien menurut jenis admisi per kondisi medis (baseline 0)"

    fig = go.Figure()
    for adm in ADMISSION_TYPE_ORDER:
        y_vals = plot_df[adm]
        raw_vals = ct[adm]
        hover = (
            f"<b>%{{x}} — {adm}</b><br>Proporsi: %{{y:.1f}}%<br>Jumlah: %{{customdata:,}} pasien<extra></extra>"
            if normalize
            else f"<b>%{{x}} — {adm}</b><br>Jumlah: %{{y:,}} pasien<extra></extra>"
        )
        fig.add_trace(
            go.Bar(
                x=plot_df.index,
                y=y_vals,
                name=adm,
                marker=dict(color=ADMISSION_COLORS[adm]),
                customdata=raw_vals,
                hovertemplate=hover,
            )
        )

    apply_clinical_layout(
        fig,
        title="Komposisi Jenis Admisi per Kondisi Medis",
        subtitle=subtitle,
        x_title="Kondisi Medis",
        y_title=y_title,
        height=420,
        top_margin=98,
    )
    fig.update_layout(barmode="stack")
    fig.update_yaxes(rangemode="tozero", range=[0, 105] if normalize else None)
    fig.update_xaxes(showgrid=False)
    return fig


def chart_test_results_by_condition(df: pd.DataFrame, view_mode: str = "Grouped Bar") -> go.Figure:
    """4. Grouped Bar or Heatmap of Test Results per Medical Condition."""
    ct = pd.crosstab(df["Medical Condition"], df["Test Results"])
    for tr in TEST_RESULTS_ORDER:
        if tr not in ct.columns:
            ct[tr] = 0
    ct = ct[TEST_RESULTS_ORDER]

    if view_mode == "Heatmap":
        z_vals = ct.to_numpy().astype(float)
        text_grid = [[f"{int(val):,}" for val in row] for row in z_vals]
        y_labels = ct.index.tolist()
        fig = go.Figure(
            go.Heatmap(
                z=z_vals,
                x=TEST_RESULTS_ORDER,
                y=y_labels,
                colorscale=TEAL_COLORSCALE,
                hovertemplate=(
                    "<b>%{y} × %{x}</b><br>"
                    "Jumlah Pasien: %{z:,}<extra></extra>"
                ),
                colorbar=dict(title="Pasien", thickness=14),
            )
        )
        apply_clinical_layout(
            fig,
            title="Matriks Hasil Tes Medis per Kondisi Medis",
            subtitle="Satuan: Jumlah pasien (Normal, Inconclusive, Abnormal)",
            x_title="Hasil Tes Medis",
            y_title="",
            height=420,
            show_legend=False,
            top_margin=76,
        )
        _add_contrast_heatmap_annotations(fig, TEST_RESULTS_ORDER, y_labels, z_vals, text_grid)
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(showgrid=False)
        return fig

    fig = go.Figure()
    for tr in TEST_RESULTS_ORDER:
        fig.add_trace(
            go.Bar(
                x=ct.index,
                y=ct[tr],
                name=tr,
                marker=dict(color=TEST_RESULT_COLORS[tr]),
                hovertemplate=(
                    f"<b>%{{x}} — {tr}</b><br>"
                    "Jumlah Pasien: %{y:,}<extra></extra>"
                ),
            )
        )

    apply_clinical_layout(
        fig,
        title="Distribusi Hasil Tes Medis per Kondisi Medis",
        subtitle="Satuan: Jumlah pasien per kategori hasil tes | Sumbu Y dimulai dari 0",
        x_title="Kondisi Medis",
        y_title="Jumlah Pasien",
        height=420,
        top_margin=98,
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(showgrid=False)
    return fig


def chart_billing_distribution(df: pd.DataFrame, plot_type: str = "Box Plot") -> go.Figure:
    """5. Box Plot or Violin Plot of Billing Amount per Medical Condition."""
    med_order = (
        df.groupby("Medical Condition")["Billing Amount"]
        .median()
        .sort_values(ascending=False)
        .index.tolist()
    )

    fig = go.Figure()
    for cond in med_order:
        vals = df.loc[df["Medical Condition"] == cond, "Billing Amount"]
        color = CONDITION_COLORS.get(cond, THEME_COLORS["accent_primary"])
        if plot_type == "Violin Plot":
            fig.add_trace(
                go.Violin(
                    y=vals,
                    name=cond,
                    line_color=color,
                    fillcolor=color,
                    opacity=0.65,
                    box_visible=True,
                    meanline_visible=True,
                    points=False,
                    hovertemplate=f"<b>{cond}</b><br>Biaya: $%{{y:,.2f}}<extra></extra>",
                )
            )
        else:
            fig.add_trace(
                go.Box(
                    y=vals,
                    name=cond,
                    marker_color=color,
                    line=dict(color=color, width=1.8),
                    boxmean=True,
                    boxpoints="outliers",
                    hovertemplate=f"<b>{cond}</b><br>Biaya: $%{{y:,.2f}}<extra></extra>",
                )
            )

    apply_clinical_layout(
        fig,
        title="Sebaran Biaya Pengobatan (Billing Amount) per Kondisi Medis",
        subtitle=f"Visualisasi: {plot_type} diurutkan berdasarkan median tertinggi | Satuan: USD ($)",
        x_title="Kondisi Medis",
        y_title="Billing Amount (USD)",
        height=440,
        show_legend=False,
        top_margin=78,
    )
    fig.update_yaxes(tickprefix="$", tickformat=",.0f", rangemode="tozero")
    fig.update_xaxes(showgrid=False)
    return fig


def chart_insurance_billing(df: pd.DataFrame, metric: str = "Rata-rata Biaya") -> go.Figure:
    """6. Horizontal bar chart comparing Insurance Providers across billing metrics."""
    grouped = df.groupby("Insurance Provider").agg(
        avg_billing=("Billing Amount", "mean"),
        total_billing=("Billing Amount", "sum"),
        avg_per_day=("Billing per Day", "mean"),
        admissions=("Billing Amount", "count"),
    )

    metric_map = {
        "Rata-rata Biaya": ("avg_billing", "Rata-rata Billing Amount (USD)", "$%{x:,.2f}"),
        "Total Biaya": ("total_billing", "Total Billing Amount (USD)", "$%{x:,.0f}"),
        "Biaya per Hari": ("avg_per_day", "Rata-rata Biaya per Hari Rawat (USD/Hari)", "$%{x:,.2f}"),
    }
    col_key, x_label, hover_fmt = metric_map.get(metric, metric_map["Rata-rata Biaya"])

    grouped = grouped.sort_values(col_key, ascending=True).reset_index()
    if metric == "Total Biaya":
        text_labels = [f"${v / 1e6:,.2f}M" for v in grouped[col_key]]
    else:
        text_labels = [f"${v:,.2f}" for v in grouped[col_key]]

    fig = go.Figure(
        go.Bar(
            x=grouped[col_key],
            y=grouped["Insurance Provider"],
            orientation="h",
            marker=dict(color=THEME_COLORS["accent_secondary"]),
            text=text_labels,
            textposition="outside",
            textfont=dict(size=11, color=THEME_COLORS["text_primary"]),
            customdata=grouped["admissions"],
            hovertemplate=(
                "<b>%{y}</b><br>"
                f"{metric}: {hover_fmt}<br>"
                "Admisi: %{customdata:,} pasien<extra></extra>"
            ),
        )
    )

    max_val = float(grouped[col_key].max()) if not grouped.empty else 1.0
    apply_clinical_layout(
        fig,
        title=f"Perbandingan {metric} antar Penyedia Asuransi",
        subtitle="Satuan: Dolar AS (USD) | Sumbu X dimulai dari 0",
        x_title=x_label,
        y_title="",
        height=400,
        show_legend=False,
        top_margin=76,
    )
    fig.update_xaxes(range=[0, max_val * 1.24], tickprefix="$", tickformat=",.0f", rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    return fig


def chart_billing_heatmap(df: pd.DataFrame) -> go.Figure:
    """7. Heatmap of mean Billing Amount across Medical Condition x Admission Type."""
    pivot = df.pivot_table(
        index="Medical Condition",
        columns="Admission Type",
        values="Billing Amount",
        aggfunc="mean",
    )
    for adm in ADMISSION_TYPE_ORDER:
        if adm not in pivot.columns:
            pivot[adm] = np.nan
    pivot = pivot[ADMISSION_TYPE_ORDER]

    z_vals = pivot.to_numpy().astype(float)
    y_labels = pivot.index.tolist()
    text_grid = [
        [f"${v:,.0f}" if pd.notna(v) else "-" for v in row]
        for row in z_vals
    ]

    fig = go.Figure(
        go.Heatmap(
            z=z_vals,
            x=ADMISSION_TYPE_ORDER,
            y=y_labels,
            colorscale=TEAL_COLORSCALE,
            hovertemplate=(
                "<b>%{y} × %{x}</b><br>"
                "Rata-rata Biaya: $%{z:,.2f}<extra></extra>"
            ),
            colorbar=dict(title="Avg USD", tickprefix="$", tickformat=",.0f", thickness=14),
        )
    )

    apply_clinical_layout(
        fig,
        title="Rata-rata Biaya Pengobatan: Kondisi Medis × Jenis Admisi",
        subtitle="Satuan: Rata-rata Billing Amount dalam USD per kombinasi diagnosis dan urgensi admisi",
        x_title="Jenis Admisi",
        y_title="",
        height=430,
        show_legend=False,
        top_margin=78,
    )
    _add_contrast_heatmap_annotations(fig, ADMISSION_TYPE_ORDER, y_labels, z_vals, text_grid)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)
    return fig


def chart_los_vs_billing(df: pd.DataFrame) -> go.Figure:
    """8. Mean Billing Amount vs Length of Stay (with IQR/SD band, background sample & Pearson r)."""
    clean = df[["Length of Stay", "Billing Amount"]].dropna().copy()
    clean["Length of Stay"] = clean["Length of Stay"].astype(float)

    if len(clean) >= 3:
        r_val, p_val = stats.pearsonr(clean["Length of Stay"], clean["Billing Amount"])
    else:
        r_val, p_val = 0.0, 1.0

    # Sample up to 1200 points so browser/PNG stays crisp & fast
    sample_df = clean.sample(n=min(1200, len(clean)), random_state=42) if len(clean) > 0 else clean

    agg = (
        clean.groupby("Length of Stay")["Billing Amount"]
        .agg(["mean", "std", "count"])
        .reset_index()
        .sort_values("Length of Stay")
    )
    agg["std"] = agg["std"].fillna(0.0)
    upper = agg["mean"] + agg["std"]
    lower = (agg["mean"] - agg["std"]).clip(lower=0)

    fig = go.Figure()

    # Background sample dots
    fig.add_trace(
        go.Scatter(
            x=sample_df["Length of Stay"],
            y=sample_df["Billing Amount"],
            mode="markers",
            name="Sampel Pasien",
            marker=dict(color="#94A3B8", size=4, opacity=0.22),
            hovertemplate="Lama Rawat: %{x:.0f} hari<br>Biaya: $%{y:,.2f}<extra></extra>",
        )
    )

    # ±1 SD ribbon
    if not agg.empty:
        fig.add_trace(
            go.Scatter(
                x=pd.concat([agg["Length of Stay"], agg["Length of Stay"][::-1]]),
                y=pd.concat([upper, lower[::-1]]),
                fill="toself",
                fillcolor="rgba(15, 118, 110, 0.12)",
                line=dict(color="rgba(255,255,255,0)"),
                hoverinfo="skip",
                name="Rentang ±1 SD",
            )
        )

        # Mean line
        fig.add_trace(
            go.Scatter(
                x=agg["Length of Stay"],
                y=agg["mean"],
                mode="lines+markers",
                name="Rata-rata Biaya",
                line=dict(color=THEME_COLORS["accent_primary"], width=2.8),
                marker=dict(size=6, color=THEME_COLORS["accent_primary"]),
                customdata=agg["count"],
                hovertemplate=(
                    "<b>Lama Rawat: %{x:.0f} Hari</b><br>"
                    "Rata-rata Biaya: $%{y:,.2f}<br>"
                    "Jumlah Admisi: %{customdata:,}<extra></extra>"
                ),
            )
        )

    apply_clinical_layout(
        fig,
        title="Hubungan Lama Rawat Inap vs Biaya Pengobatan",
        subtitle=f"Korelasi Pearson r = {r_val:.4f} (p = {p_val:.4f}) | Garis rata-rata ±1 SD di atas sampel pasien",
        x_title="Lama Rawat Inap (Hari)",
        y_title="Billing Amount (USD)",
        height=430,
        top_margin=100,
    )
    fig.update_yaxes(tickprefix="$", tickformat=",.0f", rangemode="tozero")
    return fig


def chart_age_gender_pyramid(df: pd.DataFrame) -> go.Figure:
    """9. Population pyramid of Age Group by Gender (baseline 0 center axis)."""
    ct = pd.crosstab(df["Age Group"], df["Gender"]).reindex(AGE_GROUP_ORDER, fill_value=0)
    male_vals = ct["Male"] if "Male" in ct.columns else pd.Series(0, index=AGE_GROUP_ORDER)
    female_vals = ct["Female"] if "Female" in ct.columns else pd.Series(0, index=AGE_GROUP_ORDER)

    max_val = int(max(male_vals.max(), female_vals.max(), 10))
    step = max(1, int(np.ceil(max_val / 4 / 500.0) * 500)) if max_val >= 1000 else max(1, int(np.ceil(max_val / 4)))
    tick_vals = [-2 * step, -step, 0, step, 2 * step]
    if max_val > 2 * step:
        tick_vals = [-3 * step, -2 * step, -step, 0, step, 2 * step, 3 * step]
    tick_text = [f"{abs(v):,}" for v in tick_vals]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=AGE_GROUP_ORDER,
            x=-male_vals,
            orientation="h",
            name="Male",
            marker=dict(color=GENDER_COLORS["Male"]),
            customdata=male_vals,
            hovertemplate="<b>Male — %{y}</b><br>Jumlah Pasien: %{customdata:,}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=AGE_GROUP_ORDER,
            x=female_vals,
            orientation="h",
            name="Female",
            marker=dict(color=GENDER_COLORS["Female"]),
            hovertemplate="<b>Female — %{y}</b><br>Jumlah Pasien: %{x:,}<extra></extra>",
        )
    )

    apply_clinical_layout(
        fig,
        title="Piramida Demografis: Kelompok Usia × Gender",
        subtitle="Satuan: Jumlah pasien Male (kiri) vs Female (kanan) dari sumbu pusat 0",
        x_title="Jumlah Pasien",
        y_title="",
        height=430,
        top_margin=98,
    )
    fig.update_layout(barmode="relative", bargap=0.18)
    fig.update_xaxes(
        tickvals=tick_vals,
        ticktext=tick_text,
        range=[-max_val * 1.15, max_val * 1.15],
        zeroline=True,
        zerolinewidth=2,
        zerolinecolor=THEME_COLORS["text_primary"],
    )
    fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=AGE_GROUP_ORDER)
    return fig


def chart_condition_age_heatmap(df: pd.DataFrame) -> go.Figure:
    """10. Heatmap of Medical Condition prevalence across Age Groups."""
    ct = pd.crosstab(df["Medical Condition"], df["Age Group"]).reindex(
        columns=AGE_GROUP_ORDER, fill_value=0
    )
    z_vals = ct.to_numpy().astype(float)
    y_labels = ct.index.tolist()
    text_grid = [[f"{int(v):,}" for v in row] for row in z_vals]

    fig = go.Figure(
        go.Heatmap(
            z=z_vals,
            x=AGE_GROUP_ORDER,
            y=y_labels,
            colorscale=TEAL_COLORSCALE,
            hovertemplate="<b>%{y} × %{x}</b><br>Jumlah Pasien: %{z:,}<extra></extra>",
            colorbar=dict(title="Pasien", thickness=14),
        )
    )

    apply_clinical_layout(
        fig,
        title="Prevalensi Kondisi Medis berdasarkan Kelompok Usia",
        subtitle="Satuan: Jumlah admisi pasien pada setiap irisan diagnosis dan kelompok usia",
        x_title="Kelompok Usia",
        y_title="",
        height=430,
        show_legend=False,
        top_margin=78,
    )
    _add_contrast_heatmap_annotations(fig, AGE_GROUP_ORDER, y_labels, z_vals, text_grid)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)
    return fig


def chart_gender_condition_comparison(
    df: pd.DataFrame, metric: str = "Jumlah Kasus"
) -> go.Figure:
    """11. Grouped bar chart of Gender comparison per Medical Condition."""
    is_billing = metric != "Jumlah Kasus"

    if is_billing:
        agg = (
            df.groupby(["Medical Condition", "Gender"])["Billing Amount"]
            .mean()
            .unstack(fill_value=0)
        )
        y_title = "Rata-rata Biaya (USD)"
        subtitle = "Satuan: Rata-rata Billing Amount (USD) Male vs Female | Baseline 0"
        hover_fmt = "$%{y:,.2f}"
    else:
        agg = pd.crosstab(df["Medical Condition"], df["Gender"])
        y_title = "Jumlah Pasien"
        subtitle = "Satuan: Jumlah admisi pasien Male vs Female | Baseline 0"
        hover_fmt = "%{y:,} pasien"

    fig = go.Figure()
    for gender in ["Female", "Male"]:
        if gender not in agg.columns:
            continue
        fig.add_trace(
            go.Bar(
                x=agg.index,
                y=agg[gender],
                name=gender,
                marker=dict(color=GENDER_COLORS[gender]),
                hovertemplate=f"<b>%{{x}} — {gender}</b><br>{metric}: {hover_fmt}<extra></extra>",
            )
        )

    apply_clinical_layout(
        fig,
        title=f"Perbandingan {metric}: Gender × Kondisi Medis",
        subtitle=subtitle,
        x_title="Kondisi Medis",
        y_title=y_title,
        height=420,
        top_margin=98,
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(
        rangemode="tozero",
        tickprefix="$" if is_billing else "",
        tickformat=",.0f",
    )
    fig.update_xaxes(showgrid=False)
    return fig


def chart_blood_type_distribution(df: pd.DataFrame) -> go.Figure:
    """12. Horizontal bar chart of Blood Type distribution (baseline 0)."""
    counts = df["Blood Type"].value_counts().reset_index()
    counts.columns = ["Blood Type", "Count"]
    total = counts["Count"].sum()
    counts["Pct"] = counts["Count"] / total * 100.0 if total > 0 else 0.0
    counts = counts.sort_values("Count", ascending=True)

    fig = go.Figure(
        go.Bar(
            x=counts["Count"],
            y=counts["Blood Type"],
            orientation="h",
            marker=dict(color=THEME_COLORS["accent_primary"]),
            text=[f"{c:,} ({p:.1f}%)" for c, p in zip(counts["Count"], counts["Pct"])],
            textposition="outside",
            textfont=dict(size=11, color=THEME_COLORS["text_primary"]),
            customdata=counts["Pct"],
            hovertemplate="<b>Golongan Darah %{y}</b><br>Pasien: %{x:,} (%{customdata:.2f}%)<extra></extra>",
        )
    )

    max_x = float(counts["Count"].max()) if not counts.empty else 10.0
    apply_clinical_layout(
        fig,
        title="Distribusi Golongan Darah Pasien",
        subtitle="Satuan: Jumlah pasien & persentase dari kohort aktif | Sumbu X dimulai dari 0",
        x_title="Jumlah Pasien",
        y_title="",
        height=400,
        show_legend=False,
        top_margin=76,
    )
    fig.update_xaxes(range=[0, max_x * 1.24], rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    return fig


def chart_medication_by_condition(df: pd.DataFrame) -> go.Figure:
    """13. Heatmap of Medication prescribed across Medical Conditions."""
    ct = pd.crosstab(df["Medication"], df["Medical Condition"])
    z_vals = ct.to_numpy().astype(float)
    x_labels = ct.columns.tolist()
    y_labels = ct.index.tolist()
    text_grid = [[f"{int(v):,}" for v in row] for row in z_vals]

    fig = go.Figure(
        go.Heatmap(
            z=z_vals,
            x=x_labels,
            y=y_labels,
            colorscale=TEAL_COLORSCALE,
            hovertemplate="<b>%{y} untuk %{x}</b><br>Jumlah Resep: %{z:,}<extra></extra>",
            colorbar=dict(title="Resep", thickness=14),
        )
    )

    apply_clinical_layout(
        fig,
        title="Matriks Peresepan Obat × Kondisi Medis",
        subtitle="Satuan: Jumlah pasien yang menerima masing-masing obat per kondisi medis",
        x_title="Kondisi Medis",
        y_title="",
        height=400,
        show_legend=False,
        top_margin=76,
    )
    _add_contrast_heatmap_annotations(fig, x_labels, y_labels, z_vals, text_grid)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)
    return fig


def chart_billing_outlier_histogram(
    df_full: pd.DataFrame, iqr_stats: dict[str, Any]
) -> go.Figure:
    """14. Histogram of Billing Amount showing $0 threshold, Q1, Median, Q3, and negative zone."""
    vals = df_full["Billing Amount"].dropna()
    q1 = float(iqr_stats["q1"])
    med = float(iqr_stats["median"])
    q3 = float(iqr_stats["q3"])
    neg_count = int((vals < 0).sum())

    fig = go.Figure(
        go.Histogram(
            x=vals,
            nbinsx=55,
            marker=dict(color=THEME_COLORS["accent_secondary"], line=dict(color="#FFFFFF", width=0.6)),
            hovertemplate="Rentang Biaya: $%{x:,.0f}<br>Jumlah Admisi: %{y:,}<extra></extra>",
            name="Distribusi Biaya",
        )
    )

    # Shaded negative zone
    min_val = min(float(vals.min()), -2500.0) if not vals.empty else -2500.0
    fig.add_vrect(
        x0=min_val,
        x1=0,
        fillcolor="rgba(220, 38, 38, 0.14)",
        layer="below",
        line_width=0,
    )

    ref_lines = [
        (0.0, f"$0 ({neg_count} negatif)", THEME_COLORS["alert_danger"], "solid", "top left"),
        (q1, f"Q1: ${q1:,.0f}", "#475569", "dash", "top left"),
        (med, f"Median: ${med:,.0f}", THEME_COLORS["accent_primary"], "solid", "top right"),
        (q3, f"Q3: ${q3:,.0f}", "#475569", "dash", "top right"),
    ]
    for x_pos, label, color, dash, pos in ref_lines:
        fig.add_vline(
            x=x_pos,
            line_width=1.8,
            line_dash=dash,
            line_color=color,
            annotation_text=label,
            annotation_position=pos,
            annotation_font=dict(size=11, color=color),
        )

    apply_clinical_layout(
        fig,
        title="Distribusi Billing Amount & Validasi Anomali Nilai Negatif / IQR",
        subtitle="Menampilkan seluruh baris terdeduplikasi beserta zona negatif (<$0) dan kuartil Q1–Q3",
        x_title="Billing Amount (USD)",
        y_title="Jumlah Admisi",
        height=420,
        show_legend=False,
        top_margin=82,
    )
    fig.update_xaxes(tickprefix="$", tickformat=",.0f")
    fig.update_yaxes(rangemode="tozero")
    return fig
