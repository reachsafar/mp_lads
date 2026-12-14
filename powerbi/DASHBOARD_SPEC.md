# Power BI Dashboard Specification — MPLAD Insight

## 1. Connecting Data
You can connect Power BI Desktop in either of two ways:
- **Option A (CSV — Fastest):** *Get Data → Text/CSV* and load the three files in `data/processed/powerbi/`:
  - `works.csv` (or `SAMPLE_works.csv` for full-schema demo)
  - `flagged_records.csv` (or `SAMPLE_flagged_records.csv`)
  - `dim_date.csv` (or `SAMPLE_dim_date.csv`)
- **Option B (PostgreSQL):** *Get Data → PostgreSQL database* → Server `localhost:5432`, Database `mplad_insight` → import `works` and `flagged_records`, plus `dim_date.csv`.

Import `powerbi/theme.json` via *View → Themes → Browse for themes* and create the DAX measures from `powerbi/measures.dax`.

## 2. Data Model & Relationships
- `works[work_id]` (1) → (*) `flagged_records[work_id]` (Cross-filter direction: Single, from `works` to `flagged_records`).
- `dim_date[date]` (1) → (*) `works[recommendation_date]` (Active).
- *(When `sanction_date` is present in `SAMPLE` or richer exports)*: `dim_date[date]` (1) → (*) `works[sanction_date]` (Inactive, activated via `USERELATIONSHIP` if needed).

## 3. Slicers (Every Page)
Add horizontal or left-rail slicers for the fields supported by the loaded dataset:
- `works[state]` (Always available)
- `works[work_category]` (Always available)
- `works[constituency]` / `works[house]` (Available in real data)
- `works[district]` and `works[financial_year]` (Available in `SAMPLE` or richer eSAKSHI exports; omit if null in current real export)

## 4. Dashboard Pages

### Page 1: Overview
- **KPI Cards**: `Total Works`, `Total Recommended (INR)`, `Total Sanctioned (INR)` (or `N/A` on real export), `Utilisation %`, `Flagged Works Count`.
- **Map / Horizontal Bar**: Works & Recommended/Sanctioned Amount by `works[state]`.
- **Donut Chart**: Work count by `works[status]` (`Completed`, `Ongoing`, `Pending`, `Other`).

### Page 2: Fund Analysis
- **Clustered Bar Chart**: `Total Sanctioned` vs `Total Expenditure` (or `Total Recommended` on real export) by `works[state]` / `works[district]`.
- **Bar Chart**: `Total Remaining` by `works[work_category]`.
- **Line / Column Chart**: `Utilisation %` by `dim_date[financial_year]` or `works[financial_year]`.

### Page 3: Project Monitoring
- **Stacked Bar Chart**: `Completed Count`, `Ongoing Count`, `Pending Count` by `works[work_category]`.
- **Bar Chart**: `Avg Project Cost` by `works[work_category]`.
- **Histogram / Column Chart**: Distribution of `works[days_since_sanction]` (where available).
- **Table**: Longest-ongoing works (`work_id`, `state`, `work_category`, `work_description`, `days_since_sanction`, `sanctioned_amount`).

### Page 4: Anomaly Report (Flagged for Review)
> Add a banner note: *"Records below are flagged for human review based on rule thresholds; flags are signals to verify, not accusations of wrongdoing."*
- **Bar Chart**: `Flagged Records Count` by `flagged_records[rule_id]`.
- **Table (Review Queue)**: `work_id`, `state`, `category`, `rule_id`, `severity`, `reason`, `supporting_values`, `reviewer_note`.
- **Drill-through**: Right-click any `work_id` to drill through to a Work Detail view showing `work_description`, `implementing_agency`, `mp_name`, and `recommendation_date`.
