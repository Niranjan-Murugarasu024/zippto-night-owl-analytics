"""
Main Bronze Layer Ingestion Pipeline for Zippto Night Owl (Stage 1).

Executable via:
    python -m src.bronze.ingest
"""

import argparse
from datetime import datetime, timezone
import logging
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.bronze.metadata import (
    compute_batch_id,
    load_existing_manifest,
    update_ingestion_log,
    write_json,
    write_manifest_files,
)
from src.bronze.profiling import profile_dataframe
from src.bronze.schema_inspection import (
    add_bronze_metadata_columns,
    inspect_schema,
    load_raw_dataframe,
)
from src.bronze.source_discovery import ExpectedSource, discover_sources


DEFAULT_ROOT = Path(r"e:\Accio")


def _configure_logging(log_file: Optional[Path] = None) -> logging.Logger:
    logger = logging.getLogger("zippto.bronze.ingest")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%SZ",
    )

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_bronze_ingestion(
    project_root: Path = DEFAULT_ROOT,
    bronze_dir: Optional[Path] = None,
    expected_sources: Optional[List[ExpectedSource]] = None,
) -> Dict[str, Any]:
    """
    Execute Stage 1 Bronze ingestion end-to-end.

    Returns a summary dictionary including `exit_code` (0 on success, 1 on any
    missing or failed source).
    """
    project_root = Path(project_root)
    data_dir = project_root / "data"
    bronze_root = Path(bronze_dir) if bronze_dir is not None else data_dir / "bronze"
    metadata_dir = bronze_root / "metadata"
    audit_dir = bronze_root / "audit"

    # Ensure medallion directories exist (silver/gold reserved for Stages 2 & 3)
    metadata_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "silver").mkdir(parents=True, exist_ok=True)
    (data_dir / "gold").mkdir(parents=True, exist_ok=True)

    logger = _configure_logging(metadata_dir / "bronze_ingestion.log")
    run_ts_utc = _utc_now_iso()
    logger.info("Bronze ingestion started | project_root=%s | bronze_dir=%s", project_root, bronze_root)

    # 1. Discover sources & compute SHA-256
    discovered = discover_sources(project_root, expected_sources=expected_sources)
    source_hashes = {s.name: s.sha256 for s in discovered}
    batch_id = compute_batch_id(source_hashes)
    prior_manifest = load_existing_manifest(metadata_dir / "source_manifest.json")

    manifest_entries: List[Dict[str, Any]] = []
    schema_inventory: Dict[str, Any] = {}
    profiling_results: Dict[str, Any] = {}
    quality_contracts: List[Dict[str, Any]] = []
    inventory_rows: List[Dict[str, Any]] = []

    has_failures = False

    for src in discovered:
        if not src.exists or not src.readable:
            has_failures = True
            logger.error(
                "Source unavailable | source=%s | status=%s | impact=%s",
                src.name,
                src.status,
                src.impact,
            )
            manifest_entries.append(
                {
                    "source_name": src.name,
                    "filename": src.filename,
                    "relative_path": src.relative_path,
                    "file_format": src.file_format,
                    "file_size_bytes": src.file_size_bytes,
                    "sha256": src.sha256,
                    "ingestion_timestamp_utc": run_ts_utc,
                    "source_row_count": None,
                    "bronze_row_count": None,
                    "column_count": None,
                    "column_names": [],
                    "data_types": {},
                    "missing_value_count": None,
                    "duplicate_row_count": None,
                    "source_system": src.source_system_hint,
                    "min_timestamp": None,
                    "max_timestamp": None,
                    "ingestion_status": src.status,
                    "impact": src.impact,
                    "bronze_path": None,
                    "batch_id": batch_id,
                }
            )
            quality_contracts.append(
                {
                    "source_name": src.name,
                    "file_readable": False,
                    "schema_discovered": False,
                    "critical_columns_exist": False,
                    "records_preserved": False,
                    "source_row_count": None,
                    "bronze_row_count": None,
                    "row_count_match": False,
                    "checksum_recorded": src.sha256 is not None,
                    "ingestion_completed": False,
                    "status": src.status,
                    "notes": src.impact,
                }
            )
            inventory_rows.append(
                {
                    "source_name": src.name,
                    "filename": src.filename,
                    "category": src.category,
                    "relative_path": src.relative_path,
                    "file_format": src.file_format,
                    "file_size_bytes": src.file_size_bytes,
                    "sha256": src.sha256,
                    "source_row_count": None,
                    "bronze_row_count": None,
                    "column_count": None,
                    "ingestion_status": src.status,
                    "impact": src.impact,
                }
            )
            continue

        logger.info(
            "Source discovered | source=%s | path=%s | size=%s | sha256=%s",
            src.name,
            src.relative_path,
            src.file_size_bytes,
            src.sha256,
        )

        target_dir = bronze_root / src.name
        target_dir.mkdir(parents=True, exist_ok=True)
        bronze_parquet_path = target_dir / f"{src.name}.parquet"

        try:
            raw_path = Path(src.absolute_path)  # type: ignore[arg-type]
            df_raw = load_raw_dataframe(raw_path, src.file_format)
            source_row_count = int(len(df_raw))
            logger.info("Rows read | source=%s | rows=%d", src.name, source_row_count)

            schema_info = inspect_schema(df_raw, src.critical_columns)
            logger.info(
                "Source validation completed | source=%s | cols=%d | critical_ok=%s",
                src.name,
                schema_info["column_count"],
                schema_info["critical_columns_present"],
            )

            profile = profile_dataframe(
                df_raw,
                source_name=src.name,
                business_key_candidates=src.business_key_candidates,
                timestamp_columns=src.timestamp_columns,
            )
            profiling_results[src.name] = profile

            # Idempotency check: skip rewriting Parquet if checksum and existing Bronze file match
            prev_entry = prior_manifest.get(src.name)
            unchanged = (
                prev_entry is not None
                and prev_entry.get("sha256") == src.sha256
                and bronze_parquet_path.is_file()
                and pq.read_metadata(bronze_parquet_path).num_rows == source_row_count
            )

            if unchanged:
                bronze_row_count = int(pq.read_metadata(bronze_parquet_path).num_rows)
                ingestion_ts = prev_entry.get("ingestion_timestamp_utc", run_ts_utc)
                ingestion_status = "SKIPPED_UNCHANGED"
                logger.info(
                    "Idempotent skip | source=%s | rows=%d | bronze_path=%s",
                    src.name,
                    bronze_row_count,
                    bronze_parquet_path,
                )
            else:
                ingestion_ts = run_ts_utc
                bronze_df, meta_cols = add_bronze_metadata_columns(
                    df_raw,
                    source_file=src.relative_path or src.filename,
                    ingestion_timestamp_utc=ingestion_ts,
                    source_file_hash=src.sha256 or "",
                    ingestion_batch_id=batch_id,
                )
                arrow_table = pa.Table.from_pandas(bronze_df, preserve_index=False)
                pq.write_table(arrow_table, bronze_parquet_path, compression="snappy")
                bronze_row_count = int(pq.read_metadata(bronze_parquet_path).num_rows)
                ingestion_status = "INGESTED"
                logger.info(
                    "Rows written | source=%s | rows=%d | bronze_path=%s | meta_cols=%s",
                    src.name,
                    bronze_row_count,
                    bronze_parquet_path,
                    meta_cols,
                )

            row_match = source_row_count == bronze_row_count
            if not row_match:
                has_failures = True
                logger.error(
                    "Row count mismatch | source=%s | source_rows=%d | bronze_rows=%d",
                    src.name,
                    source_row_count,
                    bronze_row_count,
                )

            bronze_rel_path = bronze_parquet_path.relative_to(project_root).as_posix()

            schema_inventory[src.name] = {
                "filename": src.filename,
                "relative_path": src.relative_path,
                "file_format": src.file_format,
                "sha256": src.sha256,
                **schema_info,
            }

            manifest_entries.append(
                {
                    "source_name": src.name,
                    "filename": src.filename,
                    "relative_path": src.relative_path,
                    "file_format": src.file_format,
                    "file_size_bytes": src.file_size_bytes,
                    "sha256": src.sha256,
                    "ingestion_timestamp_utc": ingestion_ts,
                    "source_row_count": source_row_count,
                    "bronze_row_count": bronze_row_count,
                    "column_count": schema_info["column_count"],
                    "column_names": schema_info["column_names"],
                    "data_types": schema_info["dtypes"],
                    "missing_value_count": profile["total_missing_values"],
                    "duplicate_row_count": profile["duplicate_full_rows"],
                    "source_system": src.source_system_hint,
                    "min_timestamp": profile["min_timestamp"],
                    "max_timestamp": profile["max_timestamp"],
                    "ingestion_status": ingestion_status,
                    "impact": None,
                    "bronze_path": bronze_rel_path,
                    "batch_id": batch_id,
                }
            )

            quality_contracts.append(
                {
                    "source_name": src.name,
                    "file_readable": True,
                    "schema_discovered": True,
                    "critical_columns_exist": schema_info["critical_columns_present"],
                    "missing_critical_columns": schema_info["missing_critical_columns"],
                    "records_preserved": row_match,
                    "source_row_count": source_row_count,
                    "bronze_row_count": bronze_row_count,
                    "row_count_match": row_match,
                    "checksum_recorded": bool(src.sha256),
                    "ingestion_completed": row_match,
                    "status": ingestion_status,
                    "notes": "All source rows preserved without modification.",
                }
            )

            inventory_rows.append(
                {
                    "source_name": src.name,
                    "filename": src.filename,
                    "category": src.category,
                    "relative_path": src.relative_path,
                    "file_format": src.file_format,
                    "file_size_bytes": src.file_size_bytes,
                    "sha256": src.sha256,
                    "source_row_count": source_row_count,
                    "bronze_row_count": bronze_row_count,
                    "column_count": schema_info["column_count"],
                    "ingestion_status": ingestion_status,
                    "impact": None,
                }
            )

        except Exception as exc:
            has_failures = True
            logger.exception("Ingestion failed for source=%s: %s", src.name, exc)
            manifest_entries.append(
                {
                    "source_name": src.name,
                    "filename": src.filename,
                    "relative_path": src.relative_path,
                    "file_format": src.file_format,
                    "file_size_bytes": src.file_size_bytes,
                    "sha256": src.sha256,
                    "ingestion_timestamp_utc": run_ts_utc,
                    "source_row_count": None,
                    "bronze_row_count": None,
                    "column_count": None,
                    "column_names": [],
                    "data_types": {},
                    "missing_value_count": None,
                    "duplicate_row_count": None,
                    "source_system": src.source_system_hint,
                    "min_timestamp": None,
                    "max_timestamp": None,
                    "ingestion_status": "FAILED",
                    "impact": str(exc),
                    "bronze_path": None,
                    "batch_id": batch_id,
                }
            )
            quality_contracts.append(
                {
                    "source_name": src.name,
                    "file_readable": False,
                    "schema_discovered": False,
                    "critical_columns_exist": False,
                    "records_preserved": False,
                    "source_row_count": None,
                    "bronze_row_count": None,
                    "row_count_match": False,
                    "checksum_recorded": bool(src.sha256),
                    "ingestion_completed": False,
                    "status": "FAILED",
                    "notes": str(exc),
                }
            )
            inventory_rows.append(
                {
                    "source_name": src.name,
                    "filename": src.filename,
                    "category": src.category,
                    "relative_path": src.relative_path,
                    "file_format": src.file_format,
                    "file_size_bytes": src.file_size_bytes,
                    "sha256": src.sha256,
                    "source_row_count": None,
                    "bronze_row_count": None,
                    "column_count": None,
                    "ingestion_status": "FAILED",
                    "impact": str(exc),
                }
            )

    overall_status = "COMPLETED_WITH_ERRORS" if has_failures else "SUCCESS"
    exit_code = 1 if has_failures else 0

    # Write metadata and audit artifacts
    write_manifest_files(metadata_dir, batch_id, run_ts_utc, manifest_entries)
    write_json(
        metadata_dir / "schema_inventory.json",
        {
            "batch_id": batch_id,
            "generated_at_utc": run_ts_utc,
            "sources": schema_inventory,
        },
    )
    update_ingestion_log(
        metadata_dir / "ingestion_log.json",
        {
            "batch_id": batch_id,
            "run_timestamp_utc": run_ts_utc,
            "overall_status": overall_status,
            "source_hashes": source_hashes,
            "sources_summary": [
                {
                    "source_name": m["source_name"],
                    "ingestion_status": m["ingestion_status"],
                    "source_row_count": m["source_row_count"],
                    "bronze_row_count": m["bronze_row_count"],
                }
                for m in manifest_entries
            ],
        },
    )

    ingestion_summary = {
        "batch_id": batch_id,
        "generated_at_utc": run_ts_utc,
        "overall_status": overall_status,
        "exit_code": exit_code,
        "total_expected_sources": len(discovered),
        "sources_succeeded": sum(1 for c in quality_contracts if c["ingestion_completed"]),
        "sources_failed_or_missing": sum(1 for c in quality_contracts if not c["ingestion_completed"]),
        "quality_contracts": quality_contracts,
    }
    write_json(audit_dir / "ingestion_summary.json", ingestion_summary)
    write_json(audit_dir / "bronze_profiling.json", profiling_results)
    pd.DataFrame(inventory_rows).to_csv(audit_dir / "source_inventory.csv", index=False)

    logger.info(
        "Ingestion completed | batch_id=%s | status=%s | succeeded=%d/%d | exit_code=%d",
        batch_id,
        overall_status,
        ingestion_summary["sources_succeeded"],
        ingestion_summary["total_expected_sources"],
        exit_code,
    )

    return {
        "batch_id": batch_id,
        "overall_status": overall_status,
        "exit_code": exit_code,
        "manifest": manifest_entries,
        "quality_contracts": quality_contracts,
        "profiling": profiling_results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Zippto Night Owl — Stage 1 Bronze Layer Ingestion"
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_ROOT,
        help="Project root directory (default: e:\\Accio)",
    )
    parser.add_argument(
        "--bronze-dir",
        type=Path,
        default=None,
        help="Optional override for Bronze output directory (default: <root>/data/bronze)",
    )
    args = parser.parse_args()
    result = run_bronze_ingestion(project_root=args.root, bronze_dir=args.bronze_dir)
    return int(result["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
