"""
Metadata, reconciliation, and audit report writers for Stage 2 Silver.
"""

import json
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def write_silver_reports(
    silver_dir: Path,
    run_ts_utc: str,
    tables: Dict[str, pd.DataFrame],
    quarantines: Dict[str, pd.DataFrame],
    reconciliation: Dict[str, Any],
    quality_report: Dict[str, Any],
    timestamp_audit: Dict[str, Any],
    city_audit: List[Dict[str, Any]],
    dedup_audit: List[Dict[str, Any]],
    refund_linkage_audit: pd.DataFrame,
    ri_audit: Dict[str, Any],
) -> None:
    """Persist all Silver audit and metadata artifacts."""
    audit_dir = silver_dir / "audit"
    meta_dir = silver_dir / "metadata"
    audit_dir.mkdir(parents=True, exist_ok=True)
    meta_dir.mkdir(parents=True, exist_ok=True)

    write_json(audit_dir / "silver_reconciliation.json", reconciliation)
    write_json(audit_dir / "silver_quality_report.json", quality_report)
    write_json(audit_dir / "timestamp_audit.json", timestamp_audit)
    write_json(audit_dir / "referential_integrity_audit.json", ri_audit)

    pd.DataFrame(city_audit).to_csv(audit_dir / "city_standardization_audit.csv", index=False)
    pd.DataFrame(
        dedup_audit,
        columns=["order_id", "bronze_row_number", "stage", "action", "reason", "source_system", "city_raw"],
    ).to_csv(audit_dir / "deduplication_audit.csv", index=False)
    refund_linkage_audit.to_csv(audit_dir / "refund_linkage_audit.csv", index=False)

    manifest_tables = []
    schema_inventory = {}
    for name, df in tables.items():
        manifest_tables.append(
            {
                "table_name": name,
                "row_count": int(len(df)),
                "column_count": int(len(df.columns)),
                "silver_path": f"data/silver/{name}/{name}.parquet",
            }
        )
        schema_inventory[name] = {
            "row_count": int(len(df)),
            "column_count": int(len(df.columns)),
            "columns": {str(c): str(df[c].dtype) for c in df.columns},
        }

    quarantine_summary = {
        name: int(len(qdf)) for name, qdf in quarantines.items()
    }

    write_json(
        meta_dir / "silver_manifest.json",
        {
            "generated_at_utc": run_ts_utc,
            "overall_quality_status": quality_report["overall_status"],
            "tables": manifest_tables,
            "quarantine_counts": quarantine_summary,
        },
    )
    write_json(
        meta_dir / "silver_schema_inventory.json",
        {
            "generated_at_utc": run_ts_utc,
            "tables": schema_inventory,
        },
    )
