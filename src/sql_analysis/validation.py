"""
SQL validation runner for Stage 4 DuckDB warehouse.
"""

from pathlib import Path
from typing import Any, Dict, List
import duckdb
import pandas as pd


def run_sql_validations(
    con: duckdb.DuckDBPyConnection,
    validation_dir: Path,
    dim_val_sql: Path,
    run_id: str,
    out_validation_dir: Path,
) -> Dict[str, Any]:
    """Execute 04_validation/*.sql and 01_dimensions/003_dimension_validation.sql."""
    out_validation_dir.mkdir(parents=True, exist_ok=True)

    val_rows: List[Dict[str, Any]] = []
    for vpath in sorted(validation_dir.glob("[0-9][0-9][0-9]_*.sql")):
        df = con.execute(vpath.read_text(encoding="utf-8")).fetchdf()
        for _, r in df.iterrows():
            row_dict = {
                "run_id": run_id,
                "check_id": str(r["check_id"]),
                "category": str(r["category"]),
                "description": str(r["description"]),
                "status": str(r["status"]),
                "actual_value": str(r["actual_value"]),
                "expected_value": str(r["expected_value"]),
                "discrepancy_count": int(r["discrepancy_count"]),
            }
            val_rows.append(row_dict)
            con.execute(
                """
                INSERT INTO audit.sql_validation_results
                    (run_id, checked_at_utc, check_id, category, description, status, actual_value, expected_value, discrepancy_count)
                VALUES (?, CURRENT_TIMESTAMP, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    run_id, row_dict["check_id"], row_dict["category"],
                    row_dict["description"], row_dict["status"],
                    row_dict["actual_value"], row_dict["expected_value"],
                    row_dict["discrepancy_count"],
                ],
            )

    scd_stats_df = con.execute(dim_val_sql.read_text(encoding="utf-8")).fetchdf()
    scd_stats = scd_stats_df.iloc[0].to_dict() if not scd_stats_df.empty else {}
    scd_stats = {k: int(v) for k, v in scd_stats.items()}

    pd.DataFrame(val_rows).to_csv(out_validation_dir / "sql_validation_results.csv", index=False)

    fail_n = sum(1 for r in val_rows if r["status"] == "FAIL")
    pass_n = sum(1 for r in val_rows if r["status"] == "PASS")
    return {
        "overall_status": "FAIL" if fail_n > 0 else "PASS",
        "pass_count": pass_n,
        "fail_count": fail_n,
        "checks": val_rows,
        "scd_stats": scd_stats,
    }
