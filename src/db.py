"""PostgreSQL database loader for MPLAD Insight (idempotent via SQLAlchemy + psycopg2)."""

import os
from pathlib import Path
from urllib.parse import quote_plus
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent

WORKS_DB_COLS = [
    "work_id", "state", "district", "constituency", "mp_name", "house",
    "financial_year", "work_category", "work_description", "implementing_agency",
    "recommended_amount", "sanctioned_amount", "expenditure", "remaining_amount",
    "expenditure_pct", "recommendation_date", "sanction_date", "completion_date",
    "days_since_sanction", "status", "entry_error", "entry_error_reason", "data_source",
]

FLAGGED_DB_COLS = [
    "work_id", "state", "district", "category", "status",
    "sanctioned_amount", "expenditure", "rule_id", "reason",
    "supporting_values", "severity", "reviewer_note", "data_source",
]


def _get_db_config() -> dict | None:
    """Read PostgreSQL credentials from .env, or return None if unconfigured."""
    load_dotenv()
    host = os.getenv("DB_HOST")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    db_name = os.getenv("DB_NAME", "mplad_insight")
    port = os.getenv("DB_PORT", "5432")

    if not host or not user or password in (None, "", "your_password_here"):
        return None
    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "db_name": db_name,
    }


def _build_url(cfg: dict, db_name: str) -> str:
    """Build SQLAlchemy PostgreSQL connection URL."""
    user_q = quote_plus(cfg["user"])
    pass_q = quote_plus(cfg["password"])
    return f"postgresql+psycopg2://{user_q}:{pass_q}@{cfg['host']}:{cfg['port']}/{db_name}"


def _ensure_database_and_schema(cfg: dict) -> None:
    """Create the target database if missing, and apply sql/01_schema.sql."""
    admin_engine = create_engine(_build_url(cfg, "postgres"), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": cfg["db_name"]},
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{cfg["db_name"]}"'))
    admin_engine.dispose()

    schema_path = PROJECT_ROOT / "sql" / "01_schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")
    target_engine = create_engine(_build_url(cfg, cfg["db_name"]))
    with target_engine.begin() as conn:
        for stmt in schema_sql.split(";"):
            stmt_clean = stmt.strip()
            if stmt_clean:
                conn.execute(text(stmt_clean))
    target_engine.dispose()


def _align_columns(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Ensure DataFrame has exactly the target DB columns (filling missing with None)."""
    out = pd.DataFrame(index=df.index)
    for col in cols:
        out[col] = df[col] if col in df.columns else None
    return out


def load_to_postgres(works_df: pd.DataFrame, flagged_df: pd.DataFrame) -> tuple[bool, str]:
    """Load works and flagged_records idempotently into PostgreSQL.

    Returns (success, status_message).
    """
    cfg = _get_db_config()
    if not cfg:
        return False, "PostgreSQL skipped: .env not configured with valid DB credentials."

    try:
        _ensure_database_and_schema(cfg)
        engine = create_engine(_build_url(cfg, cfg["db_name"]), pool_pre_ping=True)
        data_source = works_df["data_source"].iloc[0] if not works_df.empty else "REAL_MPLADS"
        works_aligned = _align_columns(works_df, WORKS_DB_COLS)
        flagged_aligned = _align_columns(flagged_df, FLAGGED_DB_COLS)

        with engine.begin() as conn:
            conn.execute(text("DELETE FROM flagged_records WHERE data_source = :ds"), {"ds": data_source})
            conn.execute(text("DELETE FROM works WHERE data_source = :ds"), {"ds": data_source})

            works_aligned.to_sql("works", con=conn, if_exists="append", index=False, method="multi", chunksize=1000)
            if not flagged_aligned.empty:
                flagged_aligned.to_sql("flagged_records", con=conn, if_exists="append", index=False, method="multi", chunksize=1000)

        engine.dispose()
        return True, (
            f"Loaded {len(works_aligned):,} works and {len(flagged_aligned):,} flagged records "
            f"into PostgreSQL ({cfg['db_name']}, data_source={data_source})."
        )
    except Exception as exc:
        return False, f"PostgreSQL skipped (connection/load error): {exc}"
