"""Data cleaning module for MPLAD Insight.

Applies step-by-step cleaning to raw MPLADS data and logs row counts and
changes at every stage to cleaning_log.csv.
"""

import re
import pandas as pd
from src.config import get_column_map, get_settings, get_status_map, output_path

AMOUNT_COLS = ["recommended_amount", "sanctioned_amount", "expenditure"]
DATE_COLS = ["recommendation_date", "sanction_date", "completion_date"]
TEXT_CASE_COLS = ["state", "district", "work_category"]


def parse_amount(value) -> float:
    """Parse a currency/amount string into INR (float).

    Handles commas, 'Rs', 'Rs.', 'INR', '₹', and 'lakh'/'crore' suffixes.
    Returns NaN if unparseable or missing.
    """
    if pd.isna(value):
        return float("nan")
    text = str(value).strip()
    if text == "" or text.lower() in {"nan", "none", "na", "null", "-"}:
        return float("nan")

    lower = text.lower()
    multiplier = 1.0
    if "crore" in lower or re.search(r"\bcr\b", lower):
        multiplier = 1e7
        lower = re.sub(r"crores?|cr", "", lower)
    elif "lakh" in lower or "lac" in lower:
        multiplier = 1e5
        lower = re.sub(r"lakhs?|lacs?", "", lower)

    cleaned = re.sub(r"[₹,]|rs\.?|inr", "", lower, flags=re.IGNORECASE).strip()
    try:
        return float(cleaned) * multiplier
    except ValueError:
        return float("nan")


def parse_dates_robust(series: pd.Series, dayfirst: bool = True) -> tuple[pd.Series, int]:
    """Parse a date Series across mixed formats without dropping invalid rows.

    ISO dates (YYYY-MM-DD) are parsed with explicit %Y-%m-%d so dayfirst=True
    never swaps month and day on ISO strings.
    Returns (parsed_datetime_series, invalid_non_null_count).
    """
    text = series.astype("string").str.strip()
    non_null_mask = series.notna() & (text != "")
    iso_mask = non_null_mask & text.str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)

    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    if iso_mask.any():
        parsed.loc[iso_mask] = pd.to_datetime(text.loc[iso_mask], format="%Y-%m-%d", errors="coerce")
    other_mask = non_null_mask & ~iso_mask
    if other_mask.any():
        parsed.loc[other_mask] = pd.to_datetime(
            text.loc[other_mask], format="mixed", dayfirst=dayfirst, errors="coerce"
        )

    invalid_count = int((non_null_mask & parsed.isna()).sum())
    return parsed, invalid_count


def _log_step(logs: list[dict], step: str, rows_in: int, rows_out: int, details: str) -> None:
    """Append a structured entry to the cleaning log list."""
    logs.append({
        "step": step,
        "rows_in": int(rows_in),
        "rows_out": int(rows_out),
        "details": details,
    })


def clean_dataframe(
    raw_df: pd.DataFrame,
    data_source: str = "REAL_MPLADS",
    sample: bool = False,
    save_outputs: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clean raw MPLADS DataFrame and optionally save cleaned CSV + cleaning log.

    Returns (clean_df, log_df).
    """
    settings = get_settings()
    col_map = get_column_map()
    status_map = get_status_map()
    logs: list[dict] = []

    df = raw_df.copy()
    rows_start = len(df)
    _log_step(logs, "01_load_raw", rows_start, rows_start, f"Loaded source={data_source}")

    # 1. Rename columns via column_map.yaml (unless sample already uses canonical names)
    if sample:
        rename_dict = {c: c for c in df.columns}
    else:
        rename_dict = {
            raw_col: canon_col
            for canon_col, raw_col in col_map.items()
            if raw_col is not None and raw_col in df.columns
        }
        df = df.rename(columns=rename_dict)

    # Trim whitespace on all string/object columns
    for col in df.columns:
        if df[col].dtype == object or pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].astype("string").str.strip()
            df[col] = df[col].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})

    # Normalise case for state, district, work_category
    for col in TEXT_CASE_COLS:
        if col in df.columns:
            df[col] = df[col].str.title()

    _log_step(
        logs,
        "02_rename_and_normalise_text",
        rows_start,
        len(df),
        f"Mapped {len(rename_dict)} columns; trimmed whitespace & title-cased { [c for c in TEXT_CASE_COLS if c in df.columns] }",
    )

    # 2. Convert amounts to numeric (INR)
    unit = settings["cleaning"].get("amount_unit", "INR")
    amount_notes = []
    for col in AMOUNT_COLS:
        if col in df.columns:
            non_null_before = int(df[col].notna().sum())
            df[col] = df[col].apply(parse_amount)
            non_null_after = int(df[col].notna().sum())
            failed = non_null_before - non_null_after
            amount_notes.append(f"{col}: parsed={non_null_after}, failed={failed}")
    _log_step(
        logs,
        "03_parse_amounts",
        len(df),
        len(df),
        f"Unit={unit}; " + "; ".join(amount_notes),
    )

    # 3. Parse dates robustly
    dayfirst = settings["cleaning"].get("dayfirst", True)
    date_notes = []
    for col in DATE_COLS:
        if col in df.columns:
            df[col], invalid_cnt = parse_dates_robust(df[col], dayfirst=dayfirst)
            date_notes.append(f"{col}: invalid_to_NaT={invalid_cnt}")
    _log_step(logs, "04_parse_dates", len(df), len(df), "; ".join(date_notes))

    # 4. Map status text
    if "status" in df.columns:
        raw_status = df["status"].fillna("").astype(str).str.strip().str.lower()
        unmapped_vals = sorted(
            {v for v in raw_status.unique() if v != "" and v not in status_map}
        )
        df["status_raw"] = df["status"]
        df["status"] = raw_status.map(status_map).fillna("Other")
        _log_step(
            logs,
            "05_map_status",
            len(df),
            len(df),
            f"Mapped to canonical statuses; unmapped_raw={unmapped_vals}",
        )

    # 5. Missing value handling (never blanket fill with 0)
    missing_notes = []
    if "expenditure" in df.columns:
        df["expenditure_missing"] = df["expenditure"].isna()
        missing_notes.append(f"expenditure_missing={int(df['expenditure_missing'].sum())}")
    for col in ["constituency", "district", "status"]:
        if col in df.columns:
            missing_notes.append(f"{col}_null={int(df[col].isna().sum())}")
    _log_step(
        logs,
        "06_flag_missing_values",
        len(df),
        len(df),
        "; ".join(missing_notes) if missing_notes else "No tracked missing flags",
    )

    # 6. Remove exact duplicate rows (keep first)
    rows_before_dedup = len(df)
    if settings["cleaning"].get("drop_exact_duplicates", True):
        df = df.drop_duplicates(keep="first").reset_index(drop=True)
    rows_after_dedup = len(df)
    _log_step(
        logs,
        "07_drop_exact_duplicates",
        rows_before_dedup,
        rows_after_dedup,
        f"Removed {rows_before_dedup - rows_after_dedup} exact duplicate rows",
    )

    # Generate deterministic row key if work_id is missing
    if "work_id" not in df.columns or df["work_id"].isna().all():
        df["work_id"] = [f"ROW_{i + 1:06d}" for i in range(len(df))]

    # 7. Flag obvious entry errors rather than deleting
    reasons = pd.Series("", index=df.index, dtype="object")

    def _add_reason(mask: pd.Series, msg: str) -> None:
        nonlocal reasons
        mask = mask.fillna(False)
        reasons = reasons.where(~mask, reasons.where(reasons == "", reasons + "; ") + msg)

    for col in AMOUNT_COLS:
        if col in df.columns:
            _add_reason(df[col] < 0, f"Negative {col}")
    if "recommended_amount" in df.columns:
        _add_reason(df["recommended_amount"] == 0, "Zero recommended_amount")
    if "sanctioned_amount" in df.columns:
        _add_reason(df["sanctioned_amount"] == 0, "Zero sanctioned_amount")

    if "sanction_date" in df.columns and "recommendation_date" in df.columns:
        _add_reason(
            df["sanction_date"] < df["recommendation_date"],
            "sanction_date before recommendation_date",
        )
    if "completion_date" in df.columns and "sanction_date" in df.columns:
        _add_reason(
            df["completion_date"] < df["sanction_date"],
            "completion_date before sanction_date",
        )
    for col in DATE_COLS:
        if col in df.columns:
            yrs = df[col].dt.year
            _add_reason((yrs < 1993) | (yrs > 2027), f"Impossible year in {col}")

    df["entry_error"] = reasons != ""
    df["entry_error_reason"] = reasons
    _log_step(
        logs,
        "08_flag_entry_errors",
        len(df),
        len(df),
        f"Flagged {int(df['entry_error'].sum())} rows with entry_error",
    )

    df["data_source"] = data_source
    log_df = pd.DataFrame(logs)

    if save_outputs:
        clean_out = output_path(settings["paths"]["clean_file"], sample=sample)
        log_out = output_path(settings["paths"]["cleaning_log"], sample=sample)
        df.to_csv(clean_out, index=False)
        log_df.to_csv(log_out, index=False)

    return df, log_df
