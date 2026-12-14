"""Anomaly detection rules for MPLAD Insight.

All flags are signals for human review ("flagged for review", "verify"),
never accusations of wrongdoing.
"""

from difflib import SequenceMatcher
import pandas as pd
from src.config import get_settings, output_path


def _has_cols(df: pd.DataFrame, cols: list[str]) -> bool:
    """Return True if all required columns exist and have at least one non-null value."""
    return all(c in df.columns and df[c].notna().any() for c in cols)


def rule_r1_overspend(df: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series, pd.Series] | tuple[None, None, None]:
    """R1_OVERSPEND: Flagged for review when expenditure exceeds sanctioned_amount."""
    if not _has_cols(df, ["expenditure", "sanctioned_amount"]):
        return None, None, None
    tol = float(cfg.get("overspend_tolerance", 0.0))
    limit = df["sanctioned_amount"] * (1.0 + tol)
    mask = df["expenditure"].notna() & df["sanctioned_amount"].notna() & (df["expenditure"] > limit)
    reason = pd.Series(
        "Flagged for review: expenditure exceeds sanctioned amount — verify revision or entry",
        index=df.index,
    )
    supporting = (
        "sanctioned=" + df["sanctioned_amount"].round(2).astype(str)
        + ", expenditure=" + df["expenditure"].round(2).astype(str)
    )
    return mask, reason, supporting


def rule_r2_long_ongoing(df: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series, pd.Series] | tuple[None, None, None]:
    """R2_LONG_ONGOING: Flagged for review when Ongoing work exceeds N days since sanction."""
    if not _has_cols(df, ["status", "days_since_sanction"]):
        return None, None, None
    n_days = int(cfg.get("long_ongoing_days", 730))
    mask = (df["status"] == "Ongoing") & df["days_since_sanction"].notna() & (df["days_since_sanction"] > n_days)
    reason = pd.Series(
        f"Flagged for review: status Ongoing for > {n_days} days since sanction — verify progress update",
        index=df.index,
    )
    supporting = "days_since_sanction=" + df["days_since_sanction"].fillna(-1).astype(int).astype(str)
    return mask, reason, supporting


def rule_r3_no_expenditure(df: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series, pd.Series] | tuple[None, None, None]:
    """R3_NO_EXPENDITURE: Flagged for review when sanctioned > N days ago and expenditure is 0 (not missing)."""
    if not _has_cols(df, ["days_since_sanction", "expenditure"]):
        return None, None, None
    n_days = int(cfg.get("no_expenditure_days", 365))
    mask = (
        df["days_since_sanction"].notna()
        & (df["days_since_sanction"] > n_days)
        & df["expenditure"].notna()
        & (df["expenditure"] == 0)
    )
    reason = pd.Series(
        f"Flagged for review: > {n_days} days since sanction with 0 expenditure — verify utilisation or reporting lag",
        index=df.index,
    )
    supporting = (
        "days_since_sanction=" + df["days_since_sanction"].fillna(-1).astype(int).astype(str)
        + ", expenditure=0"
    )
    return mask, reason, supporting


def rule_r4_near_duplicate(df: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series, pd.Series] | tuple[None, None, None]:
    """R4_NEAR_DUPLICATE: Same district + category + similar description + sanction dates within X days."""
    if not _has_cols(df, ["district", "work_category", "work_description", "sanction_date"]):
        return None, None, None

    sim_thresh = float(cfg.get("near_dup_similarity", 0.90))
    day_window = int(cfg.get("near_dup_days", 30))

    mask = pd.Series(False, index=df.index)
    supporting = pd.Series("", index=df.index, dtype="object")
    reason = pd.Series(
        f"Flagged for review: near-duplicate work in same district & category within {day_window} days — verify if distinct",
        index=df.index,
    )

    work = df[["work_id", "district", "work_category", "work_description", "sanction_date"]].copy()
    work["sanction_dt"] = pd.to_datetime(work["sanction_date"], errors="coerce")
    work["desc_norm"] = work["work_description"].fillna("").astype(str).str.lower().str.strip()

    for (_, _), grp in work.groupby(["district", "work_category"], dropna=True):
        if len(grp) < 2:
            continue
        idxs = grp.index.tolist()
        for i in range(len(idxs)):
            idx_a = idxs[i]
            dt_a = work.at[idx_a, "sanction_dt"]
            desc_a = work.at[idx_a, "desc_norm"]
            if pd.isna(dt_a) or not desc_a:
                continue
            for j in range(i + 1, len(idxs)):
                idx_b = idxs[j]
                dt_b = work.at[idx_b, "sanction_dt"]
                desc_b = work.at[idx_b, "desc_norm"]
                if pd.isna(dt_b) or not desc_b:
                    continue
                if abs((dt_a - dt_b).days) <= day_window:
                    sim = SequenceMatcher(None, desc_a, desc_b).ratio()
                    if sim >= sim_thresh:
                        mask.at[idx_a] = True
                        mask.at[idx_b] = True
                        supporting.at[idx_a] = f"pair_with={work.at[idx_b, 'work_id']}, sim={sim:.2f}"
                        supporting.at[idx_b] = f"pair_with={work.at[idx_a, 'work_id']}, sim={sim:.2f}"

    return mask, reason, supporting


def rule_r5_high_cost_iqr(df: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series, pd.Series] | tuple[None, None, None]:
    """R5_HIGH_COST_IQR: sanctioned_amount > Q3 + k*IQR within work_category (min group size 8)."""
    if not _has_cols(df, ["sanctioned_amount", "work_category"]):
        return None, None, None

    k = float(cfg.get("iqr_k", 1.5))
    min_size = int(cfg.get("iqr_min_group_size", 8))

    mask = pd.Series(False, index=df.index)
    supporting = pd.Series("", index=df.index, dtype="object")
    reason = pd.Series(
        f"Flagged for review: sanctioned amount above Q3 + {k}*IQR in category — verify scope/cost",
        index=df.index,
    )

    for cat, grp in df.groupby("work_category", dropna=True):
        valid = grp["sanctioned_amount"].dropna()
        if len(valid) < min_size:
            continue
        q1 = valid.quantile(0.25)
        q3 = valid.quantile(0.75)
        iqr = q3 - q1
        upper = q3 + k * iqr
        outliers = valid[valid > upper].index
        for idx in outliers:
            mask.at[idx] = True
            supporting.at[idx] = f"cat={cat}, sanctioned={df.at[idx, 'sanctioned_amount']:.0f}, upper_fence={upper:.0f}"

    return mask, reason, supporting


def rule_r6_entry_error(df: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series, pd.Series] | tuple[None, None, None]:
    """R6_ENTRY_ERROR: Flagged for review when cleaning detected an entry error."""
    if "entry_error" not in df.columns:
        return None, None, None
    mask = df["entry_error"].fillna(False).astype(bool)
    reason = pd.Series(
        "Flagged for review: data entry anomaly detected during cleaning — verify source record",
        index=df.index,
    )
    if "entry_error_reason" in df.columns:
        supporting = df["entry_error_reason"].fillna("").astype(str)
    else:
        supporting = pd.Series("entry_error=True", index=df.index)
    return mask, reason, supporting


RULES = [
    ("R1_OVERSPEND", rule_r1_overspend),
    ("R2_LONG_ONGOING", rule_r2_long_ongoing),
    ("R3_NO_EXPENDITURE", rule_r3_no_expenditure),
    ("R4_NEAR_DUPLICATE", rule_r4_near_duplicate),
    ("R5_HIGH_COST_IQR", rule_r5_high_cost_iqr),
    ("R6_ENTRY_ERROR", rule_r6_entry_error),
]


def run_anomaly_detection(
    df: pd.DataFrame,
    sample: bool = False,
    save_outputs: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Run all applicable anomaly rules and return (flagged_df, summary_df, skipped_rules)."""
    settings = get_settings()
    cfg = settings.get("anomalies", {})
    data_source = df["data_source"].iloc[0] if "data_source" in df.columns and len(df) > 0 else ("SAMPLE" if sample else "REAL_MPLADS")

    records: list[pd.DataFrame] = []
    skipped_rules: list[str] = []

    for rule_id, fn in RULES:
        mask, reason, supporting = fn(df, cfg)
        if mask is None:
            skipped_rules.append(rule_id)
            continue
        flagged_idx = df.index[mask]
        if len(flagged_idx) == 0:
            continue
        part = pd.DataFrame({
            "work_id": df.loc[flagged_idx, "work_id"] if "work_id" in df.columns else None,
            "state": df.loc[flagged_idx, "state"] if "state" in df.columns else None,
            "district": df.loc[flagged_idx, "district"] if "district" in df.columns else None,
            "category": df.loc[flagged_idx, "work_category"] if "work_category" in df.columns else None,
            "status": df.loc[flagged_idx, "status"] if "status" in df.columns else None,
            "sanctioned_amount": df.loc[flagged_idx, "sanctioned_amount"] if "sanctioned_amount" in df.columns else None,
            "expenditure": df.loc[flagged_idx, "expenditure"] if "expenditure" in df.columns else None,
            "rule_id": rule_id,
            "reason": reason.loc[flagged_idx].values,
            "supporting_values": supporting.loc[flagged_idx].values,
        })
        records.append(part)

    if records:
        flagged_df = pd.concat(records, ignore_index=True)
        sev = flagged_df.groupby("work_id")["rule_id"].nunique()
        flagged_df["severity"] = flagged_df["work_id"].map(sev).astype(int)
    else:
        flagged_df = pd.DataFrame(columns=[
            "work_id", "state", "district", "category", "status",
            "sanctioned_amount", "expenditure", "rule_id", "reason",
            "supporting_values", "severity",
        ])

    flagged_df["reviewer_note"] = ""
    flagged_df["data_source"] = data_source

    if not flagged_df.empty:
        summary_df = (
            flagged_df.assign(state=flagged_df["state"].fillna("Unknown"))
            .groupby(["rule_id", "state"], dropna=False)
            .size()
            .reset_index(name="flagged_count")
            .sort_values(["rule_id", "flagged_count"], ascending=[True, False])
            .reset_index(drop=True)
        )
        summary_df["data_source"] = data_source
    else:
        summary_df = pd.DataFrame(columns=["rule_id", "state", "flagged_count", "data_source"])

    if save_outputs:
        flagged_out = output_path(settings["paths"]["flagged_file"], sample=sample)
        summary_out = output_path(settings["paths"]["anomaly_summary_file"], sample=sample)
        flagged_df.to_csv(flagged_out, index=False)
        summary_df.to_csv(summary_out, index=False)

    return flagged_df, summary_df, skipped_rules
