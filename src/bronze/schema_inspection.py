"""
Schema inspection and raw data loading for Stage 1 Bronze ingestion.

Reads CSV and JSON files without modifying source values, preserving raw
timestamp strings, duplicates, negative refunds, inconsistent city spellings,
and test records.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd
import pyarrow as pa


def load_raw_dataframe(file_path: Path, file_format: str) -> pd.DataFrame:
    """Load a raw source file into a pandas DataFrame preserving raw fidelity."""
    fmt = file_format.lower()
    if fmt == "csv":
        return pd.read_csv(file_path, low_memory=False)
    if fmt == "json":
        with open(file_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict):
            return pd.DataFrame([payload])
        if isinstance(payload, list):
            return pd.DataFrame(payload)
        raise ValueError(f"Unsupported JSON root structure in {file_path}: {type(payload).__name__}")
    raise ValueError(f"Unsupported source format '{file_format}' for {file_path}")


def inspect_schema(
    df: pd.DataFrame,
    critical_columns: List[str],
) -> Dict[str, Any]:
    """Inspect column names, pandas dtypes, PyArrow types, and critical column presence."""
    arrow_table = pa.Table.from_pandas(df, preserve_index=False)
    columns_info: List[Dict[str, Any]] = []
    for col in df.columns:
        pa_field = arrow_table.schema.field(col)
        columns_info.append(
            {
                "name": str(col),
                "pandas_dtype": str(df[col].dtype),
                "pyarrow_type": str(pa_field.type),
                "nullable": bool(pa_field.nullable),
            }
        )

    existing_cols = set(map(str, df.columns))
    missing_critical = [c for c in critical_columns if c not in existing_cols]

    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "column_names": [str(c) for c in df.columns],
        "dtypes": {str(c): str(df[c].dtype) for c in df.columns},
        "pyarrow_types": {str(c): str(arrow_table.schema.field(c).type) for c in df.columns},
        "columns": columns_info,
        "critical_columns_present": len(missing_critical) == 0,
        "missing_critical_columns": missing_critical,
    }


def add_bronze_metadata_columns(
    df: pd.DataFrame,
    source_file: str,
    ingestion_timestamp_utc: str,
    source_file_hash: str,
    ingestion_batch_id: str,
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Append technical Bronze metadata columns without mutating business columns.

    Returns the augmented DataFrame and the list of metadata column names added.
    """
    meta_cols = {
        "_source_file": source_file,
        "_ingestion_timestamp_utc": ingestion_timestamp_utc,
        "_source_file_hash": source_file_hash,
        "_ingestion_batch_id": ingestion_batch_id,
    }
    conflicts = [k for k in meta_cols if k in df.columns]
    if conflicts:
        raise ValueError(f"Business columns collide with Bronze metadata columns: {conflicts}")

    bronze_df = df.copy()
    for col_name, col_val in meta_cols.items():
        bronze_df[col_name] = col_val
    return bronze_df, list(meta_cols.keys())
