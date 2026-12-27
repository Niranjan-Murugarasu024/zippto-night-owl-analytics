"""
Checksum-verified database migration runner for Stage 4 DuckDB warehouse.
"""

import hashlib
from pathlib import Path
from typing import Any, Dict, List
import duckdb


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply_migrations(
    con: duckdb.DuckDBPyConnection,
    migrations_dir: Path,
) -> List[Dict[str, Any]]:
    """
    Apply numbered SQL migrations in order, verifying checksums of already-applied
    migrations and refusing to silently rerun modified migrations.
    """
    migration_files = sorted(migrations_dir.glob("[0-9][0-9][0-9]_*.sql"))
    existing = {
        row[0]: (row[1], row[2])
        for row in con.execute(
            "SELECT version, checksum, execution_status FROM control.schema_migrations"
        ).fetchall()
    }

    applied_log: List[Dict[str, Any]] = []
    for mpath in migration_files:
        version = mpath.stem.split("_", 1)[0]
        name = mpath.stem
        checksum = file_sha256(mpath)

        if version in existing:
            prev_checksum, prev_status = existing[version]
            if prev_checksum != checksum:
                raise RuntimeError(
                    f"Migration '{name}' (version={version}) was modified after being applied! "
                    f"Expected checksum {prev_checksum}, found {checksum}."
                )
            applied_log.append(
                {"version": version, "migration_name": name, "checksum": checksum, "action": "SKIPPED_APPLIED", "status": prev_status}
            )
            continue

        sql_text = mpath.read_text(encoding="utf-8")
        try:
            con.execute("BEGIN TRANSACTION;")
            con.execute(sql_text)
            con.execute(
                """
                INSERT INTO control.schema_migrations
                    (version, migration_name, checksum, applied_at_utc, execution_status)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP, 'SUCCESS')
                """,
                [version, name, checksum],
            )
            con.execute("COMMIT;")
            applied_log.append(
                {"version": version, "migration_name": name, "checksum": checksum, "action": "APPLIED", "status": "SUCCESS"}
            )
        except Exception:
            try:
                con.execute("ROLLBACK;")
            except Exception:
                pass
            raise

    return applied_log
