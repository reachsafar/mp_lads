# PostgreSQL Load Notes — MPLAD Insight

## 1. Setup
1. Copy `.env.example` to `.env` and fill in `DB_HOST`, `DB_PORT` (`5432`), `DB_USER` (`postgres`), `DB_PASSWORD`, and `DB_NAME` (`mplad_insight`).
2. `src/db.py` automatically creates the `mplad_insight` database (if it does not exist) and ensures the `works` and `flagged_records` tables from `sql/01_schema.sql` exist before loading.
3. Run the pipeline:
   ```bash
   python -m src.run_pipeline
   ```

## 2. Idempotency
`src/db.py` loads data idempotently per `data_source` (`REAL_MPLADS` or `SAMPLE`):
- Before inserting, it deletes existing rows in `flagged_records` and `works` matching that `data_source` inside a transaction.
- Re-running `python -m src.run_pipeline` never creates duplicate rows and keeps `REAL_MPLADS` and `SAMPLE` cleanly separated.

## 3. Fallback
If PostgreSQL is not reachable, `src/run_pipeline.py` skips the DB step with a clear message and continues exporting all CSVs, charts, and Power BI files.
