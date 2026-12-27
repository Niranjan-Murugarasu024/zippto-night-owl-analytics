"""
Gold Parquet source view registration & verified Bronze/Silver lineage metrics loader.
"""

import hashlib
import json
from pathlib import Path
from typing import Dict, Tuple
import duckdb


REQUIRED_LINEAGE_METRICS = (
    "bronze_order_rows",
    "stage_a_exact_duplicates_removed",
    "stage_b_normalized_duplicates_removed",
    "stage_c_conflicting_rows_quarantined",
    "raw_utc_z_rows",
    "raw_naive_ist_rows",
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def register_gold_source_views(
    con: duckdb.DuckDBPyConnection,
    bootstrap_sql_path: Path,
    gold_dir: Path,
) -> None:
    """Resolve Gold directory path safely and create/replace src_gold views."""
    gold_posix = Path(gold_dir).resolve().as_posix()
    sql_template = bootstrap_sql_path.read_text(encoding="utf-8")
    sql_rendered = sql_template.replace("{GOLD_DIR}", gold_posix)
    con.execute(sql_rendered)


def load_lineage_metrics(
    con: duckdb.DuckDBPyConnection,
    silver_audit_dir: Path,
    override_metrics: Dict[str, int] | None = None,
) -> str:
    """
    Idempotently upsert verified Bronze/Silver deduplication and UTC metrics
    into audit.bronze_silver_lineage_metrics bound to a single audit_run_id,
    source filename, and SHA-256 checksum.
    """
    entries: Dict[str, Tuple[int, str, str]] = {}

    if override_metrics is not None:
        missing = [k for k in REQUIRED_LINEAGE_METRICS if k not in override_metrics]
        if missing:
            raise ValueError(f"Missing required lineage metrics: {missing}")
        audit_run_id = "synthetic_audit_" + hashlib.sha256(
            json.dumps(override_metrics, sort_keys=True).encode("utf-8")
        ).hexdigest()[:12]
        for k in REQUIRED_LINEAGE_METRICS:
            entries[k] = (int(override_metrics[k]), "synthetic_test_audit.json", "synthetic_checksum")
    else:
        recon_path = silver_audit_dir / "silver_reconciliation.json"
        ts_path = silver_audit_dir / "timestamp_audit.json"
        if not recon_path.is_file() or not ts_path.is_file():
            raise FileNotFoundError(
                f"Missing Silver audit files required for Q10/Q11 in {silver_audit_dir}"
            )
        recon_sha = _sha256_file(recon_path)
        ts_sha = _sha256_file(ts_path)
        recon = json.loads(recon_path.read_text(encoding="utf-8"))["orders_reconciliation"]
        ts = json.loads(ts_path.read_text(encoding="utf-8"))

        audit_run_id = "silver_audit_" + hashlib.sha256(f"{recon_sha}:{ts_sha}".encode("utf-8")).hexdigest()[:12]
        entries = {
            "bronze_order_rows": (int(recon["bronze_order_rows"]), "silver_reconciliation.json", recon_sha),
            "stage_a_exact_duplicates_removed": (int(recon["stage_a_exact_duplicates_removed"]), "silver_reconciliation.json", recon_sha),
            "stage_b_normalized_duplicates_removed": (int(recon["stage_b_normalized_duplicates_removed"]), "silver_reconciliation.json", recon_sha),
            "stage_c_conflicting_rows_quarantined": (int(recon["stage_c_conflicting_rows_quarantined"]), "silver_reconciliation.json", recon_sha),
            "raw_utc_z_rows": (int(ts["utc_z_rows"]), "timestamp_audit.json", ts_sha),
            "raw_naive_ist_rows": (int(ts["naive_ist_localized_rows"]), "timestamp_audit.json", ts_sha),
        }

    for k, (val, fname, csum) in entries.items():
        con.execute(
            """
            MERGE INTO audit.bronze_silver_lineage_metrics AS tgt
            USING (
                SELECT ? AS audit_run_id, ? AS metric_key, ? AS metric_value,
                       'SUCCESS' AS audit_status, ? AS source_filename, ? AS source_checksum,
                       CURRENT_TIMESTAMP AS recorded_at_utc
            ) AS src
            ON tgt.audit_run_id = src.audit_run_id AND tgt.metric_key = src.metric_key
            WHEN MATCHED THEN UPDATE SET
                metric_value = src.metric_value,
                audit_status = src.audit_status,
                source_filename = src.source_filename,
                source_checksum = src.source_checksum,
                recorded_at_utc = src.recorded_at_utc
            WHEN NOT MATCHED THEN INSERT (
                audit_run_id, metric_key, metric_value, audit_status,
                source_filename, source_checksum, recorded_at_utc
            )
            VALUES (
                src.audit_run_id, src.metric_key, src.metric_value, src.audit_status,
                src.source_filename, src.source_checksum, src.recorded_at_utc
            )
            """,
            [audit_run_id, k, val, fname, csum],
        )
    return audit_run_id
