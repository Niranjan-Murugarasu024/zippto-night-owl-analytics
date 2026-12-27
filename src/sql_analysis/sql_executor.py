"""
Audited SQL script executor with transaction rollback safety and control logging.
"""

from pathlib import Path
from typing import Any, Dict, Optional
import duckdb

from src.sql_analysis.migration_runner import file_sha256


def execute_sql_file(
    con: duckdb.DuckDBPyConnection,
    sql_path: Path,
    run_id: str,
    source_snapshot_id: str = "gold_snapshot",
    replacements: Optional[Dict[str, str]] = None,
    log_execution: bool = True,
) -> Dict[str, Any]:
    """Execute a SQL script and record its execution in control.sql_execution_log."""
    sql_text = sql_path.read_text(encoding="utf-8")
    if replacements:
        for k, v in replacements.items():
            sql_text = sql_text.replace(k, v)
    checksum = file_sha256(sql_path)

    try:
        con.execute(sql_text)
        if log_execution:
            con.execute(
                """
                INSERT INTO control.sql_execution_log
                    (log_id, run_id, executed_at_utc, sql_script, script_checksum, status, source_snapshot_id)
                VALUES
                    (nextval('control.seq_sql_execution_log_id'), ?, CURRENT_TIMESTAMP, ?, ?, 'SUCCESS', ?)
                """,
                [run_id, sql_path.name, checksum, source_snapshot_id],
            )
        return {"script": sql_path.name, "checksum": checksum, "status": "SUCCESS", "error": None}
    except Exception as exc:
        try:
            con.execute("ROLLBACK;")
        except Exception:
            pass
        try:
            con.execute(
                """
                INSERT INTO control.sql_execution_log
                    (log_id, run_id, executed_at_utc, sql_script, script_checksum, status, error_details, source_snapshot_id)
                VALUES
                    (nextval('control.seq_sql_execution_log_id'), ?, CURRENT_TIMESTAMP, ?, ?, 'FAILED', ?, ?)
                """,
                [run_id, sql_path.name, checksum, str(exc), source_snapshot_id],
            )
        except Exception:
            pass
        raise
