"""
Audit and metadata report writers for Stage 3 Gold.
"""

import json
from pathlib import Path
from typing import Any, Dict
import pandas as pd


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def write_gold_reports(
    gold_root: Path,
    run_ts_utc: str,
    dims: Dict[str, pd.DataFrame],
    facts: Dict[str, pd.DataFrame],
    validation: Dict[str, Any],
    determinism_info: Dict[str, Any],
) -> None:
    """Write all 8 Gold audit JSONs and 2 metadata JSONs."""
    audit_dir = gold_root / "audit"
    meta_dir = gold_root / "metadata"
    audit_dir.mkdir(parents=True, exist_ok=True)
    meta_dir.mkdir(parents=True, exist_ok=True)

    _write_json(audit_dir / "gold_quality_report.json", {
        "generated_at_utc": run_ts_utc,
        "overall_status": validation["overall_status"],
        "summary": validation["summary"],
        "checks": validation["checks"],
    })
    _write_json(audit_dir / "gold_reconciliation.json", validation["row_reconciliation"])
    _write_json(audit_dir / "gold_financial_reconciliation.json", validation["financial_reconciliation"])
    _write_json(audit_dir / "gold_experiment_reconciliation.json", validation["experiment_reconciliation"])
    _write_json(audit_dir / "gold_dimension_validation.json", validation["dimension_validation"])
    _write_json(audit_dir / "gold_fact_grain_validation.json", validation["fact_grain_validation"])
    _write_json(audit_dir / "gold_relationship_validation.json", validation["relationship_validation"])
    _write_json(audit_dir / "gold_determinism_validation.json", determinism_info)

    schema_inv: Dict[str, Any] = {}
    manifest_tables = []
    for folder, group in (("dimensions", dims), ("facts", facts)):
        for name, df in group.items():
            manifest_tables.append({
                "table_name": name,
                "table_type": folder[:-1],
                "row_count": int(len(df)),
                "column_count": int(len(df.columns)),
                "gold_path": f"data/gold/{folder}/{name}.parquet",
                "fingerprint": validation["fingerprints"].get(name),
            })
            schema_inv[name] = {
                "row_count": int(len(df)),
                "column_count": int(len(df.columns)),
                "columns": {str(c): str(df[c].dtype) for c in df.columns},
            }

    _write_json(meta_dir / "gold_manifest.json", {
        "generated_at_utc": run_ts_utc,
        "overall_quality_status": validation["overall_status"],
        "tables": manifest_tables,
    })
    _write_json(meta_dir / "gold_schema_inventory.json", {
        "generated_at_utc": run_ts_utc,
        "tables": schema_inv,
    })
