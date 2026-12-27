"""
Bronze Parquet readers for Stage 2 Silver processing.

Reads exclusively from `data/bronze/` and attaches deterministic
`_bronze_row_number` and `_silver_row_fingerprint` lineage fields without
modifying Bronze inputs.
"""

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd


BRONZE_LINEAGE_COLS = (
    "_source_file",
    "_ingestion_timestamp_utc",
    "_source_file_hash",
    "_ingestion_batch_id",
)

EXPECTED_BRONZE_TABLES = (
    "orders",
    "customers",
    "stores",
    "riders",
    "experiment_assignment",
    "cost_rider_by_hour",
    "cost_sheet",
)


def compute_row_fingerprint(row_values: Dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 fingerprint for a dictionary of row values."""
    canonical = json.dumps(row_values, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def read_bronze_table(bronze_dir: Path, table_name: str) -> pd.DataFrame:
    """
    Read a Bronze Parquet table and attach deterministic `_bronze_row_number`.

    Raises FileNotFoundError if the expected Bronze Parquet file is missing.
    """
    parquet_path = bronze_dir / table_name / f"{table_name}.parquet"
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Missing Bronze table '{table_name}' at {parquet_path}")

    df = pd.read_parquet(parquet_path)
    df = df.reset_index(drop=True)
    # Deterministic 0-indexed row position in the Bronze Parquet file
    df["_bronze_row_number"] = df.index.astype("int64")

    missing_lineage = [c for c in BRONZE_LINEAGE_COLS if c not in df.columns]
    if missing_lineage:
        raise ValueError(
            f"Bronze table '{table_name}' is missing required lineage columns: {missing_lineage}"
        )

    return df


def read_all_bronze_tables(bronze_dir: Path) -> Dict[str, pd.DataFrame]:
    """Load all 7 expected Bronze tables."""
    return {name: read_bronze_table(bronze_dir, name) for name in EXPECTED_BRONZE_TABLES}
