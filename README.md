# MPLAD Insight

An end-to-end, beginner-readable data analytics project based on **SIH26102** for analysing **MPLADS** (Members of Parliament Local Area Development Scheme) works data, summarising fund allocations and project status, and flagging records for human review.

## Data Source & Limitations

- **Real dataset (`data/raw/MPLADS.csv`)**: 60,359 real MPLADS work recommendations (semicolon-delimited, 15.8 MB) compiled from MoSPI / eSAKSHI public reporting (`Vonter/india-mplads-works`), covering recommendation dates from `2023-04-26` to `2024-03-04`.
- **Important limitation**: This public export includes `MP NAME`, `WORK`, `CATEGORY`, `STATE`, `CONSTITUENCY`, `IDA`, `RECOMMENDED DATE`, `ALLOCATION AMOUNT`, `STATUS`, `IDA APPROVAL`, and `HOUSE`, but **does not include** `work_id`, `district`, `financial_year`, `sanctioned_amount`, `expenditure`, `sanction_date`, or `completion_date`.
- Per project rules, missing fields are **never invented**. Analyses and anomaly rules that require missing fields (utilisation %, `R1`–`R5`) are skipped on real data and documented in [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md).
- **Synthetic `SAMPLE` mode (`--sample`)**: `src/make_sample_data.py` generates `data/raw/SAMPLE_mplads_works.csv` (17 rows with all 17 canonical fields and planted anomalies) strictly for pipeline testing and demonstrating rules `R1`–`R6`. Every synthetic file and derived output is prefixed with `SAMPLE_` and tagged `data_source = SAMPLE`.

## Ethics Note

> **Flags are signals for human review, never accusations.**
> All outputs, code, SQL queries, and dashboard specs use **"flagged for review"** and **"verify"** — never "fraud" or "corrupt". Rules such as `R2_LONG_ONGOING` or `R3_NO_EXPENDITURE` can be triggered by reporting lag, and `R4_NEAR_DUPLICATE` or `R5_HIGH_COST_IQR` can represent genuine distinct works.

## Setup

```bash
# 1. (Recommended) Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Configure PostgreSQL credentials
copy .env.example .env      # then edit DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
```

## How to Run

```bash
# Run on real data (loads into PostgreSQL if .env is configured, otherwise skips cleanly)
python -m src.run_pipeline

# Run on real data explicitly skipping PostgreSQL
python -m src.run_pipeline --skip-db

# Run on synthetic SAMPLE data to test all 6 anomaly rules (outputs labelled SAMPLE_)
python -m src.run_pipeline --sample --skip-db

# Run unit tests
python -m pytest -v
```

## How to Refresh with New Data

1. Place the new CSV in `data/raw/` (never edit the raw file).
2. Update `config/column_map.yaml` and `config/settings.yaml` (`raw_file`, `raw_sep`) if column names or delimiters differ. No Python code changes are needed.
3. Re-run `python -m src.run_pipeline`.

## Folder Tour

```
mplad-insight/
├── config/          # column_map.yaml, settings.yaml, status_map.yaml
├── data/
│   ├── raw/         # original untouched CSVs
│   ├── interim/
│   └── processed/   # cleaned CSVs, cleaning_log.csv, summaries, flagged_records.csv, powerbi/
├── docs/            # DATA_DICTIONARY.md, SCOPE.md, LIMITATIONS.md
├── notebooks/       # 01–04 Jupyter notebooks calling src/ functions
├── powerbi/         # DASHBOARD_SPEC.md, measures.dax, theme.json
├── reports/         # PROJECT_REPORT.md and figures/*.png
├── sql/             # 01_schema.sql, 02_load_notes.md, 03_analysis_queries.sql
├── src/             # Python pipeline modules
└── tests/           # pytest unit tests
```

## Anomaly Rules Summary

| Rule ID | Check | Default Threshold |
|---|---|---|
| `R1_OVERSPEND` | `expenditure > sanctioned_amount` | `tolerance = 0%` |
| `R2_LONG_ONGOING` | `status == Ongoing` and `days_since_sanction > N` | `N = 730` days |
| `R3_NO_EXPENDITURE` | `days_since_sanction > N` and `expenditure == 0` (not missing) | `N = 365` days |
| `R4_NEAR_DUPLICATE` | Same `district` + `work_category` + similar description + sanction dates within `X` days | `similarity >= 0.90`, `X = 30` |
| `R5_HIGH_COST_IQR` | `sanctioned_amount > Q3 + k * IQR` within `work_category` (min group size 8) | `k = 1.5` |
| `R6_ENTRY_ERROR` | Negative/zero amounts, impossible years, or out-of-order dates | Flagged in cleaning |
