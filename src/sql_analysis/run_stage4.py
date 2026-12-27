"""
Main Stage 4 DuckDB SQL Analytics Pipeline Orchestrator & CLI.

Usage:
    python -m src.sql_analysis.run_stage4 --root E:\\Accio
"""

import argparse
from datetime import datetime, timezone
import logging
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

from src.sql_analysis.connection import get_duckdb_connection, validate_duckdb_engine
from src.sql_analysis.migration_runner import apply_migrations
from src.sql_analysis.reporting import generate_stage4_reports
from src.sql_analysis.result_exporter import export_query_results
from src.sql_analysis.source_registration import load_lineage_metrics, register_gold_source_views
from src.sql_analysis.sql_executor import execute_sql_file
from src.sql_analysis.validation import run_sql_validations


DEFAULT_ROOT = Path(r"e:\Accio")


def _configure_logging() -> logging.Logger:
    logger = logging.getLogger("zippto.stage4.sql")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s", datefmt="%Y-%m-%dT%H:%M:%SZ")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    return logger


def run_stage4_pipeline(
    project_root: Path = DEFAULT_ROOT,
    gold_dir: Optional[Path] = None,
    silver_audit_dir: Optional[Path] = None,
    db_path: Optional[Path] = None,
    out_dir: Optional[Path] = None,
    override_lineage_metrics: Optional[Dict[str, int]] = None,
    snapshot_id: str = "gold_canonical_v1",
) -> Dict[str, Any]:
    """Execute the full Stage 4 DuckDB SQL pipeline idempotently."""
    logger = _configure_logging()
    project_root = Path(project_root)
    sql_root = project_root / "sql" / "stage4"
    gold_root = Path(gold_dir) if gold_dir is not None else project_root / "data" / "gold"
    silver_aud = Path(silver_audit_dir) if silver_audit_dir is not None else project_root / "data" / "silver" / "audit"
    warehouse_db = Path(db_path) if db_path is not None else project_root / "data" / "warehouse" / "zippto_analytics.duckdb"
    stage4_out = Path(out_dir) if out_dir is not None else project_root / "outputs" / "stage4_sql"

    run_id = datetime.now(timezone.utc).strftime("stage4_%Y%m%dT%H%M%SZ")
    duckdb_ver = validate_duckdb_engine()
    logger.info("Stage 4 SQL started | run_id=%s | duckdb=%s | db=%s", run_id, duckdb_ver, warehouse_db)

    con = get_duckdb_connection(warehouse_db)
    exec_logs: List[Dict[str, Any]] = []

    try:
        # 1. Bootstrap schemas, control tables, and audit tables
        for boot_file in (
            "001_create_schemas.sql",
            "002_create_control_tables.sql",
            "003_create_audit_tables.sql",
        ):
            exec_logs.append(
                execute_sql_file(
                    con,
                    sql_root / "00_bootstrap" / boot_file,
                    run_id,
                    snapshot_id,
                    log_execution=(boot_file == "003_create_audit_tables.sql"),
                )
            )

        # 2. Apply numbered, checksum-verified migrations
        migrations = apply_migrations(con, sql_root / "05_migrations")

        # 3. Register Gold Parquet source views & verified lineage metrics
        register_gold_source_views(con, sql_root / "00_bootstrap" / "004_create_source_views.sql", gold_root)
        load_lineage_metrics(con, silver_aud, override_metrics=override_lineage_metrics)

        # 4. Load SCD Type 1 (Customer) and SCD Type 2 (Store) via MERGE INTO
        for dim_sql in ("001_scd1_customer.sql", "002_scd2_store.sql"):
            exec_logs.append(
                execute_sql_file(
                    con,
                    sql_root / "01_dimensions" / dim_sql,
                    run_id,
                    snapshot_id,
                    replacements={"{SNAPSHOT_ID}": snapshot_id},
                )
            )

        # 5. Create/replace Business Question views (Q01-Q12) & Analytical views
        for bq_sql in sorted((sql_root / "02_business_questions").glob("Q*.sql")):
            exec_logs.append(execute_sql_file(con, bq_sql, run_id, snapshot_id))

        for av_sql in sorted((sql_root / "03_analytical_views").glob("[0-9][0-9][0-9]_*.sql")):
            exec_logs.append(execute_sql_file(con, av_sql, run_id, snapshot_id))

        # 6. Export query results & run SQL validations
        q_results = export_query_results(con, stage4_out)
        validation_res = run_sql_validations(
            con,
            sql_root / "04_validation",
            sql_root / "01_dimensions" / "003_dimension_validation.sql",
            run_id,
            stage4_out / "validation",
        )

        # 7. Generate reports
        generate_stage4_reports(
            stage4_out,
            run_id,
            duckdb_ver,
            warehouse_db,
            migrations,
            exec_logs,
            q_results,
            validation_res,
        )

        exit_code = 1 if validation_res["fail_count"] > 0 else 0
        logger.info(
            "Stage 4 SQL completed | status=%s | pass=%d | fail=%d | exit_code=%d",
            validation_res["overall_status"],
            validation_res["pass_count"],
            validation_res["fail_count"],
            exit_code,
        )
        return {
            "exit_code": exit_code,
            "run_id": run_id,
            "duckdb_version": duckdb_ver,
            "validation": validation_res,
            "q_results": q_results,
        }
    finally:
        con.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Zippto Night Owl — Stage 4 DuckDB SQL Pipeline")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    res = run_stage4_pipeline(project_root=args.root)
    return int(res["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
