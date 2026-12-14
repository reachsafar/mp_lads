# Build Log — MPLAD Insight

## Step 0: Discover and Confirm Scope
- Downloaded real MPLADS dataset `data/raw/MPLADS.csv` (60,359 rows, 15 columns, semicolon-delimited, 15.8 MB).
- Documented schema and availability in `docs/DATA_DICTIONARY.md`, `docs/SCOPE.md`, and `docs/LIMITATIONS.md`.
- Created `config/column_map.yaml`, `config/settings.yaml`, `config/status_map.yaml`, `requirements.txt`, `.env.example`, and `.gitignore`.

## Step 1: Cleaning (`src/clean.py`, `src/load_data.py`, `src/make_sample_data.py`)
- Implemented `parse_amount`, `parse_dates_robust` (preserving ISO `YYYY-MM-DD` while supporting `dayfirst=True`), status mapping, missing-value flags, exact deduplication, and `entry_error` flagging.
- Real run: 60,359 raw rows → 56,138 cleaned rows (4,221 exact duplicates removed, 9 `entry_error` rows flagged).

## Step 2: Metrics & Visualisations (`src/metrics.py`)
- Implemented per-work metrics (`remaining_amount`, `expenditure_pct`, `days_since_sanction`) with divide-by-zero and missing guards, plus dimension aggregations and matplotlib charts.
- Real run: generated `summary_by_state.csv`, `summary_by_work_category.csv`, and 3 charts in `reports/figures/`.

## Step 3: Anomaly Rules (`src/anomalies.py`)
- Implemented all 6 rules (`R1_OVERSPEND` through `R6_ENTRY_ERROR`) with automatic skipping when required columns are absent.
- Real run: `R6_ENTRY_ERROR` flagged 9 records for review; `R1`–`R5` skipped due to missing fields.
- Sample run (`--sample`): all 6 rules ran with 0 skipped, raising 8 flags on 16 cleaned rows.

## Step 4: PostgreSQL (`sql/`, `src/db.py`)
- Created `sql/01_schema.sql`, `sql/02_load_notes.md`, `sql/03_analysis_queries.sql` (12 analytical queries), and idempotent PostgreSQL loader `src/db.py`.
- Auto-creates database `mplad_insight` and tables if missing, and loads idempotently per `data_source`.

## Step 5: Power BI Support (`powerbi/`, `src/export_for_powerbi.py`)
- Created `powerbi/DASHBOARD_SPEC.md`, `powerbi/measures.dax`, `powerbi/theme.json`, and CSV exports (`works.csv`, `flagged_records.csv`, `dim_date.csv`) in `data/processed/powerbi/`.

## Step 6: Tests, Notebooks, Pipeline & Docs
- Ran `python -m pytest -v`: 6/6 tests passed (`tests/test_clean.py`, `tests/test_metrics.py`, `tests/test_anomalies.py`).
- Executed all 4 notebooks (`notebooks/01`–`04`) via `nbconvert --execute`.
- Completed `README.md` and `reports/PROJECT_REPORT.md`.
