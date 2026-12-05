# DESIGN.md — Clinical Light Design System (Impeccable Operate Mode)

## 1. Design Philosophy: Operate Mode
This dashboard prioritizes **rapid analytical scanning, scannable hierarchy, and zero visual noise**. Controls, KPIs, and visualizations follow a restrained clinical palette with high legibility, generous breathing room, and strict Tufte/Few perceptual integrity.

## 2. Color Tokens
### Surface & Typography (WCAG >= 4.5:1 Contrast)
| Token | Hex | Role |
| :--- | :--- | :--- |
| `--bg-canvas` | `#F8FAFC` | Application canvas background |
| `--bg-surface` | `#FFFFFF` | Card, chart container, and sidebar surface |
| `--border-subtle` | `#E2E8F0` | 1px hairlines, dividers, and chart gridlines |
| `--text-primary` | `#0F172A` | Headings, primary KPI values, axis titles (Contrast vs `#FFFFFF`: 17.7:1) |
| `--text-secondary` | `#475569` | Subtitles, axis tick labels, helper copy (Contrast vs `#FFFFFF`: 7.5:1) |
| `--text-muted` | `#64748B` | Captions, footer metadata (Contrast vs `#FFFFFF`: 4.7:1) |

### Clinical Accents
| Token | Hex | Role |
| :--- | :--- | :--- |
| `--accent-primary` | `#0F766E` | Deep Teal — primary actions, active tabs, insight callout stripe |
| `--accent-secondary` | `#0284C7` | Clinical Blue — secondary series, Male/comparison accents |
| `--alert-warning` | `#D97706` | Amber — warning banners, inconclusive test state |
| `--alert-danger` | `#DC2626` | Warm Coral/Red — `Abnormal` results, `Emergency` highlights, negative billing flags |

### Categorical Condition Palette (Colorblind-Safe, Okabe-Ito Inspired)
| Medical Condition | Hex |
| :--- | :--- |
| `Arthritis` | `#0F766E` |
| `Asthma` | `#0284C7` |
| `Cancer` | `#B91C1C` |
| `Diabetes` | `#D97706` |
| `Hypertension` | `#7C3AED` |
| `Obesity` | `#BE185D` |

### Sequential Heatmap Scale (`TEAL_COLORSCALE`)
`#F0FDFA` -> `#CCFBF1` -> `#5EEAD4` -> `#14B8A6` -> `#0F766E` -> `#115E59`

## 3. Typography & Numeric Alignment
- **Font Family:** `"IBM Plex Sans"`, `"Segoe UI"`, `system-ui`, `-apple-system`, `sans-serif`.
- **Heading Hierarchy:**
  - `h1` (`1.85rem`, weight `700`, letter-spacing `-0.02em`): Dashboard title only.
  - `h2` (`1.3rem`, weight `600`): Tab section titles.
  - `h3` (`0.95rem`, weight `600`): Sub-section headers / callout titles.
- **Tabular Numerals:** `font-variant-numeric: tabular-nums; font-feature-settings: "tnum" 1;` is enforced on every KPI card, delta badge, axis/annotation numeric label, and data table so USD amounts and percentages align vertically.

## 4. Layout & UX Hierarchy (`shape`)
1. **Global Header Bar:** Title, concise clinical subtitle, and inline status pills (active date window + active cohort size).
2. **Global Filter Sidebar:** Grouped cleanly into Time Window, Clinical & Demographic Filters, Data Quality Toggles, and a primary Reset button.
3. **Top KPI Strip:** 5 flat, single-border metric cards (`1px solid #E2E8F0`) with subtle top-left label, tabular primary number, and contextual sub-delta.
4. **4 Focused Tabs:** Logical analytical progression (`Trends` -> `Billing` -> `Demographics` -> `Data Quality & Explorer`), max 2 charts per row to preserve readability.
5. **Contextual Insight Callout:** Crisp `#F0FDFA` clinical tint surface with a `1px solid #99F6E4` full border and concise bullet points directly below each tab's visualizations.

## 5. Anti-Slop & Visualization Guardrails
- **Zero nested cards-in-cards:** Charts sit directly on clean tab columns without stacked multi-border wrappers.
- **Zero decorative AI tropes:** No purple-blue gradients, no floating icon circles above headings, no low-contrast grey text on tinted fills.
- **Perceptual Integrity:** Every bar chart enforces baseline `0` (`rangemode="tozero"` / explicit zero baseline); horizontal bars are used for multi-word category labels; zero 3D charts, zero dual-axis distortions, zero pie charts > 3 categories.
- **Action Titles:** Every chart pairs an informative insight/metric title with a subdued subtitle specifying unit and scope.
