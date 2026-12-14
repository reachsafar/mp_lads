# Limitations & Future Scope — MPLAD Insight

## 1. Limitations of the Real Dataset (`data/raw/MPLADS.csv`)

The real dataset (`data/raw/MPLADS.csv`, 60,359 rows) only contains MP recommendation-level fields and high-level status. The following canonical fields are **absent**:

- `work_id`: No official eSAKSHI work ID is present. A deterministic synthetic row key (`ROW_000001`, ...) is generated during cleaning for database and Power BI joins.
- `district`: No standalone district column is present (only `CONSTITUENCY`, `IDA`, `CITY`, `WARD`, `BLOCK`, `VILLAGE`).
- `financial_year`: No explicit financial year column is present (recommendation dates span `2023-04-26` to `2024-03-04`).
- `sanctioned_amount`: Only `ALLOCATION AMOUNT` (recommended amount) is present.
- `expenditure`: Actual expenditure per work is not present.
- `sanction_date`: Sanction date is not present.
- `completion_date`: Completion date is not present.

### Analyses Skipped on Real Data (Per Rule 6)
Because we never guess or invent missing fields:
1. **Fund Utilisation Metrics** (`remaining_amount`, `expenditure_pct`, `days_since_sanction`) are skipped when `sanctioned_amount`, `expenditure`, or `sanction_date` are missing.
2. **District & Financial Year Aggregations** are skipped when `district` or `financial_year` are missing.
3. **Anomaly Rules R1–R5**:
   - `R1_OVERSPEND`: skipped (requires `expenditure` and `sanctioned_amount`).
   - `R2_LONG_ONGOING`: skipped (requires `sanction_date`).
   - `R3_NO_EXPENDITURE`: skipped (requires `expenditure` and `sanction_date`).
   - `R4_NEAR_DUPLICATE`: skipped (requires `district` and `sanction_date`).
   - `R5_HIGH_COST_IQR`: skipped (requires `sanctioned_amount`).
   - `R6_ENTRY_ERROR`: **runs** on real data (flags e.g. zero/negative amounts, invalid dates).

> **Note:** All 6 rules (R1–R6) and all utilisation metrics are implemented, unit-tested in `tests/`, and demonstrated end-to-end using clearly labelled `SAMPLE` data (`python -m src.run_pipeline --sample`).

## 2. Future Scope
- **Richer eSAKSHI Export**: Once work-level sanction amount, expenditure, sanction date, and completion date exports are placed in `data/raw/`, update `config/column_map.yaml` and re-run without changing any code.
- **NLP on Work Descriptions**: Cluster or classify `work_description` into granular sectors (roads, water, solar lights, schools) beyond the coarse `CATEGORY` column.
- **Geospatial Mapping**: Geocode `STATE`, `CONSTITUENCY`, `BLOCK`, and `VILLAGE` for choropleth maps.
- **Automated Refresh**: Schedule periodic ingestion from official MoSPI/eSAKSHI feeds.
