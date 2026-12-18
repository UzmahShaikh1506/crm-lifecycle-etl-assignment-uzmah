"""
Feature 1: Extract — load the five raw CSV files into DataFrames.
Logs row counts at load time.
"""

import logging
import pandas as pd
from pathlib import Path

logger = logging.getLogger(__name__)


def load_csv(path: Path) -> pd.DataFrame:
    """Read one CSV; every column is kept as string to avoid silent coercion."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df.columns = df.columns.str.strip().str.lower()
    logger.info(f"Loaded {path.name}: {len(df)} rows, {len(df.columns)} columns")
    return df


def extract_all(data_dir: str | Path) -> dict[str, pd.DataFrame]:
    """Return a dict of DataFrames keyed by table name."""
    data_dir = Path(data_dir)
    tables = {}
    for name in ("leads", "activities", "opportunities", "orders", "tickets"):
        tables[name] = load_csv(data_dir / f"{name}.csv")
    return tables
