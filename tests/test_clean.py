"""Unit tests for src/clean.py."""

import pandas as pd
from src.clean import parse_amount, parse_dates_robust, clean_dataframe
from src.make_sample_data import build_sample_dataframe


def test_parse_amount_formats():
    assert parse_amount("5,00,000") == 500000.0
    assert parse_amount("Rs 600000") == 600000.0
    assert parse_amount("₹ 2.5 lakh") == 250000.0
    assert parse_amount("1.2 crore") == 12000000.0
    assert pd.isna(parse_amount(""))
    assert pd.isna(parse_amount("not-a-number"))


def test_parse_dates_robust_mixed_and_invalid():
    s = pd.Series(["2022-05-10", "13/05/2022", "bad-date", None])
    parsed, invalid = parse_dates_robust(s, dayfirst=True)
    assert parsed.iloc[0] == pd.Timestamp("2022-05-10")
    assert parsed.iloc[1] == pd.Timestamp("2022-05-13")
    assert pd.isna(parsed.iloc[2])
    assert pd.isna(parsed.iloc[3])
    assert invalid == 1


def test_clean_dataframe_sample():
    raw = build_sample_dataframe()
    clean, log = clean_dataframe(raw, data_source="SAMPLE", sample=True, save_outputs=False)

    # Exact duplicate of SAMPLE_W001 should be removed (17 -> 16)
    assert len(raw) == 17
    assert len(clean) == 16
    assert (clean["data_source"] == "SAMPLE").all()

    # Missing expenditure in SAMPLE_W007 stays NaN with flag True
    w007 = clean[clean["work_id"] == "SAMPLE_W007"].iloc[0]
    assert pd.isna(w007["expenditure"])
    assert bool(w007["expenditure_missing"]) is True

    # SAMPLE_A06 has negative sanctioned_amount and sanction before recommendation
    a06 = clean[clean["work_id"] == "SAMPLE_A06"].iloc[0]
    assert bool(a06["entry_error"]) is True
    assert "Negative sanctioned_amount" in a06["entry_error_reason"]
    assert "sanction_date before recommendation_date" in a06["entry_error_reason"]
    assert not log.empty
