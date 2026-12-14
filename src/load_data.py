"""Load raw MPLADS data (real or clearly labelled SAMPLE)."""

import pandas as pd
from src.config import PROJECT_ROOT, get_settings
from src.make_sample_data import generate_sample_csv


def load_raw_data(sample: bool = False) -> tuple[pd.DataFrame, str]:
    """Load the raw dataset without modifying it.

    Returns (dataframe, data_source_label).
    """
    settings = get_settings()
    paths = settings["paths"]

    if sample:
        sample_path = PROJECT_ROOT / paths["sample_file"]
        if not sample_path.exists():
            generate_sample_csv(paths["sample_file"])
        df = pd.read_csv(sample_path, sep=paths.get("sample_sep", ","), dtype=str, keep_default_na=True)
        return df, "SAMPLE"

    raw_path = PROJECT_ROOT / paths["raw_file"]
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Raw data file not found at {raw_path}. "
            "Place the official CSV in data/raw/ or run with --sample for pipeline testing."
        )

    sep = paths.get("raw_sep", ",")
    df = pd.read_csv(raw_path, sep=sep, dtype=str, keep_default_na=True, low_memory=False)
    return df, "REAL_MPLADS"
