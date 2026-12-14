"""Export Power BI-ready CSV tables (works, flagged_records, dim_date)."""

from pathlib import Path
import pandas as pd
from src.config import get_settings, output_path


def build_date_table(df: pd.DataFrame) -> pd.DataFrame:
    """Build a calendar + Indian Financial Year date dimension table."""
    date_cols = [c for c in ["recommendation_date", "sanction_date", "completion_date"] if c in df.columns]
    dates = []
    for col in date_cols:
        parsed = pd.to_datetime(df[col], errors="coerce").dropna()
        if not parsed.empty:
            dates.append(parsed.min())
            dates.append(parsed.max())

    if dates:
        start = min(dates).normalize()
        end = max(dates).normalize()
    else:
        start = pd.Timestamp("2023-04-01")
        end = pd.Timestamp("2024-03-31")

    cal = pd.DataFrame({"date": pd.date_range(start=start, end=end, freq="D")})
    cal["year"] = cal["date"].dt.year
    cal["month_num"] = cal["date"].dt.month
    cal["month_name"] = cal["date"].dt.strftime("%b")
    cal["quarter"] = "Q" + cal["date"].dt.quarter.astype(str)
    # Indian Financial Year (April to March)
    fy_start = cal["year"].where(cal["month_num"] >= 4, cal["year"] - 1)
    cal["financial_year"] = fy_start.astype(str) + "-" + ((fy_start + 1) % 100).astype(str).str.zfill(2)
    cal["date"] = cal["date"].dt.strftime("%Y-%m-%d")
    return cal


def export_powerbi_tables(
    works_df: pd.DataFrame,
    flagged_df: pd.DataFrame,
    sample: bool = False,
) -> list[Path]:
    """Write Power BI CSVs into data/processed/powerbi/."""
    settings = get_settings()
    pbi_dir = settings["paths"]["powerbi_dir"]

    works_out = output_path(f"{pbi_dir}/works.csv", sample=sample)
    flagged_out = output_path(f"{pbi_dir}/flagged_records.csv", sample=sample)
    date_out = output_path(f"{pbi_dir}/dim_date.csv", sample=sample)

    works_df.to_csv(works_out, index=False)
    flagged_df.to_csv(flagged_out, index=False)
    dim_date = build_date_table(works_df)
    dim_date.to_csv(date_out, index=False)

    return [works_out, flagged_out, date_out]
