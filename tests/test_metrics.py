"""Unit tests for src/metrics.py."""

import pandas as pd
from src.metrics import add_work_metrics, aggregate_by_dimension


def test_divide_by_zero_and_missing_guard():
    df = pd.DataFrame({
        "work_id": ["W1", "W2", "W3"],
        "state": ["StateA", "StateA", "StateB"],
        "sanctioned_amount": [1000.0, 0.0, 500.0],
        "expenditure": [500.0, 100.0, float("nan")],
        "sanction_date": ["2023-01-01", "2023-01-01", "2023-01-01"],
        "status": ["Completed", "Ongoing", "Pending"],
    })
    out = add_work_metrics(df, snapshot_date="2024-01-01")

    assert out.loc[0, "remaining_amount"] == 500.0
    assert out.loc[0, "expenditure_pct"] == 50.0
    # Divide-by-zero guarded -> NaN
    assert pd.isna(out.loc[1, "expenditure_pct"])
    # Missing expenditure -> NaN
    assert pd.isna(out.loc[2, "expenditure_pct"])
    assert out.loc[0, "days_since_sanction"] == 365


def test_aggregate_by_dimension():
    df = pd.DataFrame({
        "work_id": ["W1", "W2"],
        "state": ["StateA", "StateA"],
        "sanctioned_amount": [1000.0, 1000.0],
        "expenditure": [500.0, 1000.0],
        "remaining_amount": [500.0, 0.0],
        "status": ["Ongoing", "Completed"],
        "days_since_sanction": [100, 200],
    })
    agg = aggregate_by_dimension(df, "state")
    assert agg.loc[0, "count_of_works"] == 2
    assert agg.loc[0, "overall_utilisation_pct"] == 75.0
    assert agg.loc[0, "completed_count"] == 1
    assert agg.loc[0, "ongoing_count"] == 1
    assert agg.loc[0, "avg_days_since_sanction_non_completed"] == 100.0
