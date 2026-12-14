"""Configuration loader for MPLAD Insight."""

from pathlib import Path
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_yaml(relative_path: str) -> dict:
    """Load a YAML file relative to the project root."""
    path = PROJECT_ROOT / relative_path
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_settings() -> dict:
    """Load config/settings.yaml."""
    return load_yaml("config/settings.yaml")


def get_column_map() -> dict:
    """Load config/column_map.yaml."""
    return load_yaml("config/column_map.yaml")


def get_status_map() -> dict:
    """Load config/status_map.yaml with lowercase keys."""
    raw = load_yaml("config/status_map.yaml")
    return {str(k).strip().lower(): str(v).strip() for k, v in raw.items()}


def resolve_path(relative_path: str) -> Path:
    """Resolve a path relative to the project root and ensure parent dir exists."""
    path = PROJECT_ROOT / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def output_path(relative_path: str, sample: bool = False) -> Path:
    """Return output path, prefixing filename with SAMPLE_ when sample=True."""
    p = resolve_path(relative_path)
    if sample and not p.name.startswith("SAMPLE_"):
        p = p.with_name(f"SAMPLE_{p.name}")
    return p
