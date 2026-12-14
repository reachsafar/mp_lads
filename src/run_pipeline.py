"""One-command pipeline runner for MPLAD Insight.

Usage:
    python -m src.run_pipeline
    python -m src.run_pipeline --skip-db
    python -m src.run_pipeline --sample --skip-db
"""

import argparse
from src.load_data import load_raw_data
from src.clean import clean_dataframe
from src.metrics import run_metrics
from src.anomalies import run_anomaly_detection
from src.export_for_powerbi import export_powerbi_tables
from src.db import load_to_postgres


def main(sample: bool = False, skip_db: bool = False) -> None:
    """Execute load -> clean -> metrics -> anomalies -> Power BI export -> optional MySQL."""
    label = "SAMPLE" if sample else "REAL"
    print(f"=== MPLAD Insight Pipeline ({label} mode) ===")

    # 1. Load
    raw_df, data_source = load_raw_data(sample=sample)
    print(f"[1/6] Loaded {len(raw_df):,} raw rows (data_source={data_source})")

    # 2. Clean
    clean_df, log_df = clean_dataframe(raw_df, data_source=data_source, sample=sample, save_outputs=True)
    print(f"[2/6] Cleaned data: {len(clean_df):,} rows | entry_errors={int(clean_df['entry_error'].sum())}")

    # 3. Metrics & charts
    enriched_df, summaries, charts = run_metrics(clean_df, sample=sample, save_outputs=True)
    print(f"[3/6] Metrics computed: {len(summaries)} summary tables, {len(charts)} charts")

    # 4. Anomaly detection
    flagged_df, anomaly_summary_df, skipped_rules = run_anomaly_detection(
        enriched_df, sample=sample, save_outputs=True
    )
    print(
        f"[4/6] Anomalies: {len(flagged_df):,} flags raised for review | "
        f"skipped_rules={skipped_rules if skipped_rules else 'None'}"
    )

    # 5. Power BI export
    pbi_files = export_powerbi_tables(enriched_df, flagged_df, sample=sample)
    print(f"[5/6] Exported {len(pbi_files)} Power BI CSVs")

    # 6. Optional PostgreSQL load
    if skip_db:
        print("[6/6] PostgreSQL load skipped (--skip-db)")
    else:
        ok, msg = load_to_postgres(enriched_df, flagged_df)
        print(f"[6/6] {msg}")

    print("=== Pipeline complete ===")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the MPLAD Insight analytics pipeline.")
    parser.add_argument("--sample", action="store_true", help="Run on synthetic SAMPLE data instead of real data.")
    parser.add_argument("--skip-db", action="store_true", help="Skip MySQL database loading.")
    args = parser.parse_args()
    main(sample=args.sample, skip_db=args.skip_db)
