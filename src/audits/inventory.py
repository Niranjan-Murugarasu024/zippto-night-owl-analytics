"""
Independent Bronze and Silver table inventory and SHA-256 hash verification.
"""

import hashlib
from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd
import pyarrow.parquet as pq

from src.audits import AuditCheck


BRONZE_TABLES = (
    "orders",
    "customers",
    "stores",
    "riders",
    "experiment_assignment",
    "cost_rider_by_hour",
    "cost_sheet",
)

SILVER_TABLES = (
    "orders",
    "refunds",
    "customers",
    "stores",
    "riders",
    "experiment_assignment",
    "cost_rider_by_hour",
    "cost_sheet",
)

QUARANTINE_TABLES = (
    "conflicting_order_ids",
    "invalid_timestamps",
    "unknown_city_values",
    "referential_integrity_exceptions",
)

PRIMARY_KEYS = {
    "orders": "order_id",
    "refunds": "refund_id",
    "customers": "customer_id",
    "stores": "store_id",
    "riders": "rider_id",
    "experiment_assignment": "customer_id",
    "cost_rider_by_hour": "hour",
    "cost_sheet": None,
}

LINEAGE_COLS = (
    "_source_file",
    "_ingestion_timestamp_utc",
    "_source_file_hash",
    "_ingestion_batch_id",
)


def compute_sha256(path: Path, chunk_size: int = 65536) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def snapshot_input_hashes(project_root: Path) -> Dict[str, str]:
    """Compute SHA-256 hashes of all Bronze, Silver, and Silver audit/metadata files."""
    hashes: Dict[str, str] = {}
    for layer_dir in (project_root / "data" / "bronze", project_root / "data" / "silver"):
        if not layer_dir.exists():
            continue
        for p in sorted(layer_dir.rglob("*")):
            if p.is_file():
                rel = p.relative_to(project_root).as_posix()
                hashes[rel] = compute_sha256(p)
    return hashes


def _inspect_parquet(
    layer: str,
    name: str,
    path: Path,
    pk_col: str | None,
) -> Tuple[Dict[str, Any], pd.DataFrame | None]:
    exists = path.is_file()
    if not exists:
        return {
            "layer": layer,
            "dataset": name,
            "path": str(path),
            "exists": False,
            "readable": False,
            "file_size_bytes": 0,
            "sha256": None,
            "row_count": None,
            "column_count": None,
            "columns": [],
            "dtypes": {},
            "total_nulls": None,
            "exact_duplicate_rows": None,
            "primary_key": pk_col,
            "lineage_columns_present": [],
        }, None

    size_bytes = path.stat().st_size
    sha = compute_sha256(path)
    try:
        df = pd.read_parquet(path)
        readable = True
    except Exception:
        return {
            "layer": layer,
            "dataset": name,
            "path": str(path),
            "exists": True,
            "readable": False,
            "file_size_bytes": size_bytes,
            "sha256": sha,
            "row_count": None,
            "column_count": None,
            "columns": [],
            "dtypes": {},
            "total_nulls": None,
            "exact_duplicate_rows": None,
            "primary_key": pk_col,
            "lineage_columns_present": [],
        }, None

    lineage_present = [c for c in list(LINEAGE_COLS) + ["_bronze_row_number"] if c in df.columns]
    # Exact duplicate count ignoring list/unhashable types if any
    try:
        dup_count = int(df.duplicated().sum())
    except TypeError:
        dup_count = 0

    meta = {
        "layer": layer,
        "dataset": name,
        "path": str(path),
        "exists": True,
        "readable": readable,
        "file_size_bytes": int(size_bytes),
        "sha256": sha,
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": [str(c) for c in df.columns],
        "dtypes": {str(c): str(df[c].dtype) for c in df.columns},
        "total_nulls": int(df.isna().sum().sum()),
        "exact_duplicate_rows": dup_count,
        "primary_key": pk_col,
        "lineage_columns_present": lineage_present,
    }
    return meta, df


def build_inventory(
    project_root: Path,
) -> Tuple[List[Dict[str, Any]], Dict[str, pd.DataFrame], Dict[str, pd.DataFrame], Dict[str, pd.DataFrame], List[AuditCheck]]:
    """Load and inventory all Bronze, Silver, and Quarantine Parquet files."""
    bronze_dir = project_root / "data" / "bronze"
    silver_dir = project_root / "data" / "silver"

    inventory_rows: List[Dict[str, Any]] = []
    bronze_dfs: Dict[str, pd.DataFrame] = {}
    silver_dfs: Dict[str, pd.DataFrame] = {}
    quarantine_dfs: Dict[str, pd.DataFrame] = {}

    missing_or_unreadable: List[str] = []

    for name in BRONZE_TABLES:
        meta, df = _inspect_parquet("bronze", name, bronze_dir / name / f"{name}.parquet", PRIMARY_KEYS.get(name))
        inventory_rows.append(meta)
        if df is not None:
            bronze_dfs[name] = df
        else:
            missing_or_unreadable.append(f"bronze/{name}")

    for name in SILVER_TABLES:
        meta, df = _inspect_parquet("silver", name, silver_dir / name / f"{name}.parquet", PRIMARY_KEYS.get(name))
        inventory_rows.append(meta)
        if df is not None:
            silver_dfs[name] = df
        else:
            missing_or_unreadable.append(f"silver/{name}")

    for name in QUARANTINE_TABLES:
        meta, df = _inspect_parquet("quarantine", name, silver_dir / "quarantine" / f"{name}.parquet", None)
        inventory_rows.append(meta)
        if df is not None:
            quarantine_dfs[name] = df
        else:
            missing_or_unreadable.append(f"silver/quarantine/{name}")

    checks = [
        AuditCheck(
            check_id="INV-001",
            category="Inventory",
            description="All expected Bronze, Silver, and Quarantine Parquet files exist and are readable",
            severity="CRITICAL",
            status="PASS" if not missing_or_unreadable else "FAIL",
            actual_value=f"{len(inventory_rows) - len(missing_or_unreadable)}/{len(inventory_rows)} readable",
            expected_condition="19/19 Parquet files exist and are readable",
            discrepancy_count=len(missing_or_unreadable),
            evidence=", ".join(missing_or_unreadable) if missing_or_unreadable else "All 19 Parquet files",
            recommended_action="None" if not missing_or_unreadable else f"Restore missing/unreadable tables: {missing_or_unreadable}",
        )
    ]

    return inventory_rows, bronze_dfs, silver_dfs, quarantine_dfs, checks
