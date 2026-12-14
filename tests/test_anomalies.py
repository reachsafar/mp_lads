"""Unit tests for src/anomalies.py."""

from src.make_sample_data import build_sample_dataframe
from src.clean import clean_dataframe
from src.metrics import add_work_metrics
from src.anomalies import run_anomaly_detection


def test_anomaly_rules_catch_planted_cases_and_skip_small_iqr_group():
    raw = build_sample_dataframe()
    clean, _ = clean_dataframe(raw, data_source="SAMPLE", sample=True, save_outputs=False)
    enriched = add_work_metrics(clean, snapshot_date="2024-03-31")
    flagged, summary, skipped = run_anomaly_detection(enriched, sample=True, save_outputs=False)

    assert skipped == []
    assert not flagged.empty

    by_rule = flagged.groupby("rule_id")["work_id"].apply(set).to_dict()

    # Planted anomalies caught
    assert "SAMPLE_A01" in by_rule["R1_OVERSPEND"]
    assert "SAMPLE_A02" in by_rule["R2_LONG_ONGOING"]
    assert "SAMPLE_A03" in by_rule["R3_NO_EXPENDITURE"]
    assert {"SAMPLE_W001", "SAMPLE_A04"}.issubset(by_rule["R4_NEAR_DUPLICATE"])
    assert "SAMPLE_A05" in by_rule["R5_HIGH_COST_IQR"]
    assert "SAMPLE_A06" in by_rule["R6_ENTRY_ERROR"]

    # Clean baseline rows W002..W010 are NOT flagged by any rule
    clean_ids = {f"SAMPLE_W00{i}" for i in range(2, 10)} | {"SAMPLE_W010"}
    assert set(flagged["work_id"]).isdisjoint(clean_ids)

    # Drinking Water group (< 8 works) must be skipped by R5 even though SAMPLE_W010 is 9,500,000
    assert "SAMPLE_W010" not in by_rule.get("R5_HIGH_COST_IQR", set())

    # Wording check: never say fraud or corrupt
    reasons_text = " ".join(flagged["reason"].astype(str).str.lower())
    assert "fraud" not in reasons_text
    assert "corrupt" not in reasons_text
