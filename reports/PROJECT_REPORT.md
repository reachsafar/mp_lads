# MPLAD Insight — Project Report

## 1. Abstract
**MPLAD Insight** is an end-to-end data analytics and anomaly-flagging pipeline built for Smart India Hackathon problem statement **SIH26102**. It ingests public MPLADS (Members of Parliament Local Area Development Scheme) works data, standardises and cleans the records with full audit logging, computes state- and category-level summaries, flags records that deserve human review, and exports ready-to-use tables for MySQL and Power BI.

## 2. Problem Statement
MPLADS enables MPs to recommend local development works implemented through District Authorities. Because public records span tens of thousands of entries across states and implementing agencies, manual review of fund allocations, stalled works, and entry errors is slow. MPLAD Insight brings the data into a single clean structure and surfaces review signals transparently.

## 3. Method
1. **Configuration-Driven Mapping (`config/column_map.yaml`, `config/settings.yaml`, `config/status_map.yaml`)**: Maps raw columns to canonical names without hardcoding.
2. **Cleaning (`src/clean.py`)**: Trims whitespace, title-cases states/categories, parses amounts to INR, parses dates robustly (preserving ISO `YYYY-MM-DD` and `dayfirst=True`), maps statuses to `Completed / Ongoing / Pending / Other`, removes exact duplicates, and flags entry errors without silent deletion.
3. **Metrics & Visuals (`src/metrics.py`)**: Computes per-work metrics (where supported) and dimension summaries (`state`, `work_category`, and on `SAMPLE` data also `district`, `financial_year`), generating PNG charts in `reports/figures/`.
4. **Anomaly Detection (`src/anomalies.py`)**: Evaluates 6 rule checks (`R1_OVERSPEND`, `R2_LONG_ONGOING`, `R3_NO_EXPENDITURE`, `R4_NEAR_DUPLICATE`, `R5_HIGH_COST_IQR`, `R6_ENTRY_ERROR`), skipping rules whose required fields are absent in the dataset and labelling every flag **"flagged for review"** (never accusing wrongdoing).
5. **Database & BI (`sql/`, `src/db.py`, `src/export_for_powerbi.py`, `powerbi/`)**: Idempotent MySQL loader, 12 analytical SQL queries, Power BI CSV exports (`works.csv`, `flagged_records.csv`, `dim_date.csv`), DAX measures, and dashboard specification.

## 4. Results (Real Dataset: `data/raw/MPLADS.csv`)
- **Raw records loaded**: `60,359` (spanning `2023-04-26` to `2024-03-04`)
- **Exact duplicates removed**: `4,221`
- **Cleaned unique records**: `56,138` across `33` States/UTs
- **Total Recommended Amount**: `₹33,502,878,543` (`₹3,350.29 Crore`)
- **Average Recommended Amount per Work**: `₹596,795.01` (`₹5.97 Lakh`)
- **Status Distribution**:
  - `Pending`: `53,195` (`94.76%`)
  - `Completed`: `1,503` (`2.68%`)
  - `Other` (null/unmapped): `811` (`1.44%`)
  - `Ongoing`: `629` (`1.12%`)
- **Top 3 States by Work Count**: Uttar Pradesh (`6,122`), Bihar (`5,359`), Odisha (`4,617`)
- **Top 3 States by Total Recommended Amount**: Bihar (`₹394.36 Cr`), Tamil Nadu (`₹391.37 Cr`), Uttar Pradesh (`₹353.37 Cr`)
- **Flagged for Review (`R6_ENTRY_ERROR`)**: `9` works with `Zero recommended_amount` (Bihar: 5, Andhra Pradesh: 1, Gujarat: 1, Tamil Nadu: 1, Jharkhand: 1).
- **Rules Skipped on Real Data**: `R1_OVERSPEND`, `R2_LONG_ONGOING`, `R3_NO_EXPENDITURE`, `R4_NEAR_DUPLICATE`, `R5_HIGH_COST_IQR` (due to missing `sanctioned_amount`, `expenditure`, `sanction_date`, `district`). All 6 rules are verified in `tests/` and demonstrated on `SAMPLE` data (`--sample`).

## 5. Limitations
- `data/raw/MPLADS.csv` does not contain `work_id`, `district`, `financial_year`, `sanctioned_amount`, `expenditure`, `sanction_date`, or `completion_date`. Per project rules, these fields were not guessed and dependent metrics/rules were skipped and logged in [`docs/LIMITATIONS.md`](../docs/LIMITATIONS.md).
- MySQL database loading is skipped automatically when `.env` is not configured with a live MySQL instance.

## 6. Future Scope
- Ingest full work-level sanction and expenditure exports from eSAKSHI by updating only `config/column_map.yaml`.
- Apply NLP clustering/classification to `work_description` for granular sector insights (roads, drinking water, solar lights, schools).
- Add geospatial coordinates for district/constituency map visuals in Power BI.
- Automate scheduled ingestion and email/alerting for newly flagged records.
