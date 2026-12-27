"""
DuckDB connection & engine compatibility validation for Stage 4.
"""

from pathlib import Path
from typing import Tuple
import duckdb


MIN_DUCKDB_VERSION = (1, 4, 0)


def parse_version(ver_str: str) -> Tuple[int, ...]:
    parts = []
    for p in ver_str.split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def validate_duckdb_engine() -> str:
    """Verify DuckDB is installed and meets minimum version for MERGE INTO."""
    ver = duckdb.__version__
    if parse_version(ver) < MIN_DUCKDB_VERSION:
        raise RuntimeError(
            f"DuckDB >= 1.4.0 is required for MERGE INTO; found {ver}"
        )
    return ver


def get_duckdb_connection(db_path: Path) -> duckdb.DuckDBPyConnection:
    """Open a persistent DuckDB database connection."""
    validate_duckdb_engine()
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(db_path))
