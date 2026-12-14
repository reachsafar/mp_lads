# Project Scope — MPLAD Insight

## 1. Fields Available vs. Missing (Real Dataset: `data/raw/MPLADS.csv`)

### Fields Available
- `mp_name` (`MP NAME`)
- `work_description` (`WORK`)
- `work_category` (`CATEGORY`)
- `state` (`STATE`)
- `constituency` (`CONSTITUENCY`)
- `implementing_agency` (`IDA`)
- `recommended_amount` (`ALLOCATION AMOUNT`, in INR)
- `recommendation_date` (`RECOMMENDED DATE`)
- `status` (`STATUS`)
- `house` (`HOUSE`)
- Extra raw context fields: `IDA APPROVAL`, `CITY`, `WARD`, `BLOCK`, `VILLAGE`

### Fields Missing
- `work_id`
- `district`
- `financial_year`
- `sanctioned_amount`
- `expenditure`
- `sanction_date`
- `completion_date`

## 2. Objective Supportability Matrix

| Objective | Support Status | Details |
|---|---|---|
| Clean and standardise MPLADS works data | **Fully supported** | All available text, numeric, date, and status fields are cleaned, deduplicated, and logged. |
| Summarise recommended allocations by state, category, house, constituency, MP | **Fully supported** | `recommended_amount`, `state`, `work_category`, `house`, `constituency`, `mp_name` are present. |
| Summarise work status mix (`Completed` / `Ongoing` / `Pending` / `Other`) | **Fully supported** | `STATUS` maps cleanly to canonical statuses (with 811 nulls mapped to `Other` / logged). |
| Fund utilisation (`expenditure / sanctioned_amount`), remaining amount, days since sanction | **Not supported on real data** (Supported on `SAMPLE` data) | `sanctioned_amount`, `expenditure`, and `sanction_date` are missing in `MPLADS.csv`. Skipped on real data and documented in `LIMITATIONS.md`. |
| District-level and Financial-Year aggregations | **Not supported on real data** (Supported on `SAMPLE` data) | `district` and `financial_year` are missing in `MPLADS.csv`. Skipped on real data; constituency/IDA summaries are provided instead. |
| Anomaly Rules R1 (`OVERSPEND`), R2 (`LONG_ONGOING`), R3 (`NO_EXPENDITURE`), R4 (`NEAR_DUPLICATE`), R5 (`HIGH_COST_IQR`) | **Not supported on real data** (Supported on `SAMPLE` data) | Require `sanctioned_amount`, `expenditure`, `sanction_date`, or `district`. Skipped on real data; verified via `--sample` mode and `pytest`. |
| Anomaly Rule R6 (`ENTRY_ERROR`: zero/negative amounts, invalid dates, etc.) | **Fully supported** | Runs on both real and sample data (flags e.g. 9 zero-amount recommendations in real data). |
| MySQL schema, idempotent loader, and SQL queries | **Fully supported** | Schema supports all canonical fields (nullable where missing in real data). |
| Power BI dashboard spec, DAX measures, and CSV exports | **Partly supported on real data / Fully on SAMPLE** | Slicers and visuals adapt to available columns; utilisation/anomaly pages note missing real fields. |
