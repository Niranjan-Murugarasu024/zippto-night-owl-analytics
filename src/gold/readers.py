"""
Silver Parquet readers for Stage 3 Gold transformation.

Reads exclusively from `data/silver/` without modifying Silver inputs.
"""

from pathlib import Path
from typing import Dict
import pandas as pd


EXPECTED_SILVER_TABLES = (
    "orders",
    "refunds",
    "customers",
    "stores",
    "riders",
    "experiment_assignment",
    "cost_rider_by_hour",
    "cost_sheet",
)


def read_silver_table(silver_dir: Path, table_name: str) -> pd.DataFrame:
    """Read a single Silver Parquet table; raise FileNotFoundError if missing."""
    path = silver_dir / table_name / f"{table_name}.parquet"
    if not path.is_file():
        raise FileNotFoundError(f"Missing Silver table '{table_name}' at {path}")
    return pd.read_parquet(path)


def read_all_silver_tables(silver_dir: Path) -> Dict[str, pd.DataFrame]:
    """Load all 8 expected Silver Parquet tables."""
    return {name: read_silver_table(silver_dir, name) for name in EXPECTED_SILVER_TABLES}
