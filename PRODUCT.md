# PRODUCT.md — Healthcare Analytics & Patient Insights Dashboard

## 1. Product Identity & Context
- **Product Name:** Healthcare Analytics & Patient Insights Dashboard (AmbaSehat VisualData)
- **Domain:** Clinical & Hospital Operations Analytics (Academic Project — *Visualisasi Data*)
- **Design Mode:** **Operate Mode** (Analytics & Operations Dashboard UI)
- **Dataset Source:** Kaggle Healthcare Dataset (`prasad22/healthcare-dataset`), 55,500 raw admission records (54,966 unique records post-cleaning) across 6 medical conditions, 5 insurance providers, and 3 admission types (`2019-05-08` to `2024-05-07`).

## 2. Target Users & Primary Jobs-to-be-Done
1. **Hospital Operations & Clinical Analysts:** Monitor admission volume trends across diseases, compare emergency vs. elective capacity demand, and evaluate length-of-stay (LOS) and billing patterns across insurance providers.
2. **Academic Reviewers & Data Literacy Evaluators:** Inspect end-to-end data cleaning rigor (duplicates, casing normalization, negative billing flags, IQR outlier detection), statistical hypothesis testing, visual perception compliance (Tufte/Few), and transparent synthetic-data ethics.

## 3. Core Analytical Workflows
1. **Global Cross-Filtering:** Users refine the active patient cohort via admission date range, medical condition, gender, age group, admission type, insurance provider, and negative-billing inclusion toggle, with instant KPI recalculation and one-click reset.
2. **Tab 1 — Tren Penyakit & Operasional Admisi:** Temporal admission trajectories (monthly/quarterly/yearly), disease caseload ranking, admission urgency mix, and clinical test result distributions.
3. **Tab 2 — Analisis Biaya Pengobatan (`Billing Amount`):** Cost distribution spread per condition (Box/Violin), insurance provider cost benchmarking, Condition × Admission Type cost matrix, and Length of Stay vs. Billing correlation.
4. **Tab 3 — Perbandingan Demografis Pasien:** Age-gender population pyramid, Condition × Age Group prevalence heatmap, gender cost/caseload comparison, blood type distribution, and medication prescription matrix.
5. **Tab 4 — Kualitas Data, Metodologi & Eksplorasi:** Full cleaning audit trail, before-vs-after pipeline summary, billing outlier distribution with IQR thresholds, anonymized data explorer (`Name` hidden by default), and filtered CSV export.

## 4. Data Ethics & Synthetic Disclosure
- **Synthetic Origin:** The dataset was synthetically generated using Python `Faker` for educational purposes and does not represent real patient medical records.
- **Privacy by Design:** Patient `Name` is normalized solely during deduplication/cleaning, never plotted in any analytical chart, and masked/hidden by default in the data explorer using generated `Patient ID` (`PT-XXXXX`).
- **Statistical Honesty:** Because synthetic `Faker` generators sample attributes roughly uniformly, statistical tests (Pearson $r$, Chi-Square, ANOVA) are computed verbatim and interpreted objectively—highlighting synthetic uniformity rather than fabricating spurious clinical correlations.
