"""
Metadata, manifest, schema inventory, and audit artifact writers for Stage 1 Bronze.

Handles deterministic batch ID generation, idempotency checks against prior
manifests, and JSON/CSV metadata persistence.
"""

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd


def compute_batch_id(source_hashes: Dict[str, Optional[str]]) -> str:
    """
    Compute a deterministic batch identifier from discovered source SHA-256 hashes.

    Unchanged source files always yield the exact same batch ID.
    """
    canonical = json.dumps(source_hashes, sort_keys=True)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return f"bronze_{digest}"


def load_existing_manifest(manifest_path: Path) -> Dict[str, Dict[str, Any]]:
    """Load prior source_manifest.json keyed by source name if it exists."""
    if not manifest_path.is_file():
        return {}
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        sources = payload.get("sources", [])
        return {entry["source_name"]: entry for entry in sources if "source_name" in entry}
    except (OSError, json.JSONDecodeError):
        return {}


def load_existing_ingestion_log(log_path: Path) -> List[Dict[str, Any]]:
    """Load existing ingestion_log.json batch history if present."""
    if not log_path.is_file():
        return []
    try:
        payload = json.loads(log_path.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            return payload
        return payload.get("batches", [])
    except (OSError, json.JSONDecodeError):
        return []


def write_json(path: Path, data: Any) -> None:
    """Write formatted JSON to disk with UTF-8 encoding."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def write_manifest_files(
    metadata_dir: Path,
    batch_id: str,
    run_timestamp_utc: str,
    manifest_entries: List[Dict[str, Any]],
) -> None:
    """Persist source_manifest.json and source_manifest.csv."""
    write_json(
        metadata_dir / "source_manifest.json",
        {
            "batch_id": batch_id,
            "generated_at_utc": run_timestamp_utc,
            "source_count": len(manifest_entries),
            "sources": manifest_entries,
        },
    )
    flat_rows = []
    for entry in manifest_entries:
        flat_rows.append(
            {
                "source_name": entry["source_name"],
                "filename": entry["filename"],
                "relative_path": entry["relative_path"],
                "file_format": entry["file_format"],
                "file_size_bytes": entry["file_size_bytes"],
                "sha256": entry["sha256"],
                "ingestion_timestamp_utc": entry["ingestion_timestamp_utc"],
                "source_row_count": entry["source_row_count"],
                "bronze_row_count": entry["bronze_row_count"],
                "column_count": entry["column_count"],
                "column_names": "; ".join(entry.get("column_names") or []),
                "missing_value_count": entry["missing_value_count"],
                "duplicate_row_count": entry["duplicate_row_count"],
                "source_system": entry["source_system"],
                "min_timestamp": entry["min_timestamp"],
                "max_timestamp": entry["max_timestamp"],
                "ingestion_status": entry["ingestion_status"],
                "bronze_path": entry["bronze_path"],
                "batch_id": entry["batch_id"],
            }
        )
    pd.DataFrame(flat_rows).to_csv(metadata_dir / "source_manifest.csv", index=False)


def update_ingestion_log(
    log_path: Path,
    batch_record: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Append a new logical batch to ingestion_log.json only if this batch_id
    and status has not already been recorded, ensuring idempotent log history.
    """
    existing = load_existing_ingestion_log(log_path)
    already_logged = any(
        b.get("batch_id") == batch_record["batch_id"]
        and b.get("overall_status") == batch_record["overall_status"]
        and b.get("source_hashes") == batch_record["source_hashes"]
        for b in existing
    )
    if not already_logged:
        existing.append(batch_record)
    write_json(log_path, {"batches": existing})
    return existing
