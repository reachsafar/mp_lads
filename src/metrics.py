"""Metrics and summary visualisations for MPLAD Insight."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.config import get_settings, output_path


def add_work_metrics(df: pd.DataFrame, snapshot_date: str | None = None) -> pd.DataFrame:
    """Compute per-work financial and duration metrics where columns exist."""
    out = df.copy()
    settings = get_settings()
    snap_str = snapshot_date if snapshot_date is not None else settings["metrics"].get("snapshot_date")
    snap_ts = pd.Timestamp(snap_str) if snap_str else pd.Timestamp.today().normalize()

    if "sanctioned_amount" in out.columns and "expenditure" in out.columns:
        out["remaining_amount"] = out["sanctioned_amount"] - out["expenditure"]
        valid_denom = out["sanctioned_amount"].notna() & (out["sanctioned_amount"] > 0) & out["expenditure"].notna()
        out["expenditure_pct"] = np.where(
            valid_denom,
            (out["expenditure"] / out["sanctioned_amount"]) * 100.0,
            np.nan,
        )

    if "sanction_date" in out.columns:
        sanction_dt = pd.to_datetime(out["sanction_date"], errors="coerce")
        out["days_since_sanction"] = (snap_ts - sanction_dt).dt.days

    return out


def aggregate_by_dimension(df: pd.DataFrame, dim_col: str) -> pd.DataFrame:
    """Aggregate work counts, amounts, status mix, and duration by dim_col."""
    if dim_col not in df.columns:
        return pd.DataFrame()

    work = df.copy()
    work[dim_col] = work[dim_col].fillna("Unknown")

    grouped = work.groupby(dim_col, dropna=False)
    agg = pd.DataFrame({dim_col: grouped.size().index, "count_of_works": grouped.size().values})

    if "recommended_amount" in work.columns:
        agg["total_recommended"] = grouped["recommended_amount"].sum(min_count=1).values
        agg["avg_recommended_cost"] = grouped["recommended_amount"].mean().values

    if "sanctioned_amount" in work.columns:
        agg["total_sanctioned"] = grouped["sanctioned_amount"].sum(min_count=1).values
        agg["avg_project_cost"] = grouped["sanctioned_amount"].mean().values

    if "expenditure" in work.columns:
        agg["total_expenditure"] = grouped["expenditure"].sum(min_count=1).values

    if "remaining_amount" in work.columns:
        agg["total_remaining"] = grouped["remaining_amount"].sum(min_count=1).values

    if "total_sanctioned" in agg.columns and "total_expenditure" in agg.columns:
        agg["overall_utilisation_pct"] = np.where(
            agg["total_sanctioned"] > 0,
            (agg["total_expenditure"] / agg["total_sanctioned"]) * 100.0,
            np.nan,
        )

    if "status" in work.columns:
        for st, col_name in [
            ("Completed", "completed_count"),
            ("Ongoing", "ongoing_count"),
            ("Pending", "pending_count"),
            ("Other", "other_count"),
        ]:
            counts = work.assign(_flag=work["status"] == st).groupby(dim_col)["_flag"].sum()
            agg[col_name] = agg[dim_col].map(counts).fillna(0).astype(int)

    if "days_since_sanction" in work.columns and "status" in work.columns:
        non_comp = work[work["status"] != "Completed"]
        avg_days = non_comp.groupby(dim_col)["days_since_sanction"].mean()
        agg["avg_days_since_sanction_non_completed"] = agg[dim_col].map(avg_days)

    if "data_source" in work.columns:
        agg["data_source"] = work["data_source"].iloc[0]

    sort_col = "total_sanctioned" if "total_sanctioned" in agg.columns else "count_of_works"
    return agg.sort_values(sort_col, ascending=False).reset_index(drop=True)


def generate_charts(
    df: pd.DataFrame,
    summaries: dict[str, pd.DataFrame],
    sample: bool = False,
) -> list[Path]:
    """Generate matplotlib summary charts into reports/figures/."""
    settings = get_settings()
    fig_dir = settings["paths"]["figures_dir"]
    tag = " [SAMPLE]" if sample else ""
    saved: list[Path] = []

    # 1. State chart: utilisation % if available, else top 10 states by recommended amount
    state_df = summaries.get("state")
    if state_df is not None and not state_df.empty:
        fig, ax = plt.subplots(figsize=(10, 5))
        if "overall_utilisation_pct" in state_df.columns:
            plot_df = state_df.dropna(subset=["overall_utilisation_pct"]).sort_values("overall_utilisation_pct")
            top_bottom = pd.concat([plot_df.head(5), plot_df.tail(5)]).drop_duplicates()
            ax.barh(top_bottom["state"], top_bottom["overall_utilisation_pct"], color="#2b6cb0")
            ax.set_xlabel("Overall Utilisation (%)")
            ax.set_title(f"State-wise Fund Utilisation % (Bottom & Top){tag}")
            fig.text(0.01, 0.01, "Unit: Percentage (expenditure / sanctioned_amount * 100)", fontsize=8, color="gray")
        else:
            top10 = state_df.sort_values("total_recommended", ascending=True).tail(10)
            ax.barh(top10["state"], top10["total_recommended"] / 1e7, color="#2b6cb0")
            ax.set_xlabel("Total Recommended Amount (INR Crore)")
            ax.set_title(f"Top 10 States by Total Recommended Amount{tag}")
            fig.text(0.01, 0.01, "Unit: INR Crore (1 Crore = 10,000,000 INR)", fontsize=8, color="gray")
        ax.set_ylabel("State")
        plt.tight_layout(rect=[0, 0.03, 1, 1])
        out1 = output_path(f"{fig_dir}/state_summary.png", sample=sample)
        fig.savefig(out1, dpi=150)
        plt.close(fig)
        saved.append(out1)

    # 2. Status mix chart
    if "status" in df.columns:
        counts = df["status"].value_counts()
        fig, ax = plt.subplots(figsize=(7, 4.5))
        colors = ["#2f855a", "#d69e2e", "#3182ce", "#718096"]
        ax.bar(counts.index, counts.values, color=colors[: len(counts)])
        ax.set_title(f"Work Status Mix{tag}")
        ax.set_xlabel("Canonical Status")
        ax.set_ylabel("Number of Works (Count)")
        fig.text(0.01, 0.01, "Unit: Count of works", fontsize=8, color="gray")
        plt.tight_layout(rect=[0, 0.03, 1, 1])
        out2 = output_path(f"{fig_dir}/status_mix.png", sample=sample)
        fig.savefig(out2, dpi=150)
        plt.close(fig)
        saved.append(out2)

    # 3. Average cost by category
    cat_df = summaries.get("work_category")
    if cat_df is not None and not cat_df.empty:
        cost_col = "avg_project_cost" if "avg_project_cost" in cat_df.columns else "avg_recommended_cost"
        if cost_col in cat_df.columns:
            plot_cat = cat_df.sort_values(cost_col, ascending=True)
            fig, ax = plt.subplots(figsize=(9, 4.5))
            ax.barh(plot_cat["work_category"], plot_cat[cost_col] / 1e5, color="#38a169")
            ax.set_title(f"Average Cost per Work by Category{tag}")
            ax.set_xlabel("Average Cost (INR Lakh)")
            ax.set_ylabel("Work Category")
            fig.text(0.01, 0.01, "Unit: INR Lakh (1 Lakh = 100,000 INR)", fontsize=8, color="gray")
            plt.tight_layout(rect=[0, 0.03, 1, 1])
            out3 = output_path(f"{fig_dir}/cost_by_category.png", sample=sample)
            fig.savefig(out3, dpi=150)
            plt.close(fig)
            saved.append(out3)

    return saved


def run_metrics(df: pd.DataFrame, sample: bool = False, save_outputs: bool = True) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], list[Path]]:
    """Compute per-work metrics, save dimension summaries, and create charts."""
    settings = get_settings()
    processed_dir = settings["paths"]["processed_dir"]

    enriched = add_work_metrics(df)
    dims = ["state", "district", "work_category", "financial_year"]
    summaries: dict[str, pd.DataFrame] = {}

    for dim in dims:
        agg = aggregate_by_dimension(enriched, dim)
        if not agg.empty:
            summaries[dim] = agg
            if save_outputs:
                out_csv = output_path(f"{processed_dir}/summary_by_{dim}.csv", sample=sample)
                agg.to_csv(out_csv, index=False)

    charts: list[Path] = []
    if save_outputs:
        charts = generate_charts(enriched, summaries, sample=sample)

    return enriched, summaries, charts
