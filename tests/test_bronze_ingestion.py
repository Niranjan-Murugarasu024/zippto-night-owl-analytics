"""
Automated pytest suite for Stage 1: Bronze Layer Ingestion.

Uses temporary directories and synthetic fixtures for all write/failure tests,
and performs read-only verification against the real Bronze outputs.
"""

import json
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
import pytest

from src.bronze.ingest import run_bronze_ingestion
from src.bronze.source_discovery import (
    EXPECTED_SOURCES,
    ExpectedSource,
    compute_sha256,
    discover_sources,
)

REAL_ROOT = Path(r"e:\Accio")


def _create_synthetic_workspace(base: Path) -> Path:
    """Create a complete synthetic workspace in data/raw/ with messy raw data."""
    raw_dir = base / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Orders with duplicates, UTC Z, naive TS, city variants, negative refund, test order
    orders_csv = (
        "order_id,customer_id,store_id,rider_id,city,created_at,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,delivered_minutes,is_test\n"
        "ORD001,C001,S001,R001,BLR,2026-10-01T01:00:00Z,legacy_pos,DELIVERED,500.0,0.0,25.0,,15,12,False\n"
        "ORD001,C001,S001,R001,Bengaluru,2026-10-01 06:30:00,app,DELIVERED,500.0,0.0,25.0,,15,12,False\n"
        "ORD001-R,C001,S001,R001,BLR,2026-10-01T02:00:00Z,legacy_pos,REFUNDED,-500.0,0.0,0.0,,15,,False\n"
        "ORD_TEST,test_cust_1,S001,R001,Bombay,2026-10-01 10:00:00,app,DELIVERED,100.0,0.0,0.0,,15,10,True\n"
    )
    (raw_dir / "orders.csv").write_text(orders_csv, encoding="utf-8")

    (raw_dir / "customers.csv").write_text(
        "customer_id,city,signup_date\nC001,Bengaluru,2026-01-01\n", encoding="utf-8"
    )
    (raw_dir / "stores.csv").write_text(
        "store_id,city,night_enabled\nS001,Bengaluru,True\n", encoding="utf-8"
    )
    (raw_dir / "riders.csv").write_text(
        "rider_id,city\nR001,Bengaluru\n", encoding="utf-8"
    )
    (raw_dir / "experiment_assignment.csv").write_text(
        "customer_id,experiment_group,assigned_at\nC001,free_delivery,2026-09-28\n",
        encoding="utf-8",
    )
    (raw_dir / "cost_rider_by_hour.csv").write_text(
        "hour,rider_cost_per_order\n0,58.0\n", encoding="utf-8"
    )
    (raw_dir / "cost_sheet.json").write_text(
        json.dumps(
            {
                "gross_margin_on_goods": 0.22,
                "packaging_cost_per_order": 7.0,
                "night_store_cost_per_store_per_night_inr": 2300.0,
                "notes": "Synthetic cost sheet",
            }
        ),
        encoding="utf-8",
    )
    return base


def test_source_discovery_finds_available_files(tmp_path: Path):
    ws = _create_synthetic_workspace(tmp_path)
    discovered = discover_sources(ws)
    assert len(discovered) == len(EXPECTED_SOURCES)
    assert all(s.exists and s.readable and s.status == "DISCOVERED" for s in discovered)
    assert all(s.relative_path.startswith("data/raw/") for s in discovered)


def test_missing_files_reported_accurately(tmp_path: Path):
    ws = _create_synthetic_workspace(tmp_path)
    (ws / "data" / "raw" / "riders.csv").unlink()
    result = run_bronze_ingestion(project_root=ws)

    assert result["exit_code"] == 1
    assert result["overall_status"] == "COMPLETED_WITH_ERRORS"
    riders_manifest = next(m for m in result["manifest"] if m["source_name"] == "riders")
    assert riders_manifest["ingestion_status"] == "MISSING"
    assert riders_manifest["impact"] is not None

    summary = json.loads((ws / "data" / "bronze" / "audit" / "ingestion_summary.json").read_text(encoding="utf-8"))
    assert summary["sources_succeeded"] == 6
    assert summary["sources_failed_or_missing"] == 1


def test_sha256_checksum_is_deterministic(tmp_path: Path):
    sample = tmp_path / "sample.csv"
    sample.write_text("a,b\n1,2\n", encoding="utf-8")
    h1 = compute_sha256(sample)
    h2 = compute_sha256(sample)
    assert h1 == h2
    assert len(h1) == 64


def test_file_metadata_captured_correctly(tmp_path: Path):
    ws = _create_synthetic_workspace(tmp_path)
    result = run_bronze_ingestion(project_root=ws)
    assert result["exit_code"] == 0

    manifest_path = ws / "data" / "bronze" / "metadata" / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["source_count"] == 7

    orders_entry = next(s for s in manifest["sources"] if s["source_name"] == "orders")
    assert orders_entry["file_size_bytes"] == (ws / "data" / "raw" / "orders.csv").stat().st_size
    assert orders_entry["sha256"] == compute_sha256(ws / "data" / "raw" / "orders.csv")
    assert orders_entry["column_count"] == 15
    assert orders_entry["ingestion_status"] == "INGESTED"


def test_source_row_counts_match_bronze_and_preserve_raw_mess(tmp_path: Path):
    ws = _create_synthetic_workspace(tmp_path)
    result = run_bronze_ingestion(project_root=ws)
    assert result["exit_code"] == 0

    orders_bronze = pd.read_parquet(ws / "data" / "bronze" / "orders" / "orders.parquet")
    assert len(orders_bronze) == 4
    # Verify duplicates, negative refunds, city variants, UTC Z, and test orders are preserved
    assert (orders_bronze["order_id"] == "ORD001").sum() == 2
    assert (orders_bronze["gmv"] < 0).sum() == 1
    assert "BLR" in set(orders_bronze["city"])
    assert "Bombay" in set(orders_bronze["city"])
    assert orders_bronze["created_at"].str.endswith("Z").sum() == 2
    assert (orders_bronze["is_test"] == True).sum() == 1


def test_column_names_preserved_and_metadata_added(tmp_path: Path):
    ws = _create_synthetic_workspace(tmp_path)
    run_bronze_ingestion(project_root=ws)

    raw_cols = list(pd.read_csv(ws / "data" / "raw" / "orders.csv").columns)
    bronze_table = pq.read_table(ws / "data" / "bronze" / "orders" / "orders.parquet")
    bronze_cols = bronze_table.column_names

    for col in raw_cols:
        assert col in bronze_cols
    for meta_col in ("_source_file", "_ingestion_timestamp_utc", "_source_file_hash", "_ingestion_batch_id"):
        assert meta_col in bronze_cols


def test_repeated_ingestion_is_idempotent(tmp_path: Path):
    ws = _create_synthetic_workspace(tmp_path)
    r1 = run_bronze_ingestion(project_root=ws)
    r2 = run_bronze_ingestion(project_root=ws)

    assert r1["batch_id"] == r2["batch_id"]
    assert all(m["ingestion_status"] == "INGESTED" for m in r1["manifest"])
    assert all(m["ingestion_status"] == "SKIPPED_UNCHANGED" for m in r2["manifest"])

    log_data = json.loads((ws / "data" / "bronze" / "metadata" / "ingestion_log.json").read_text(encoding="utf-8"))
    # First run was INGESTED, second run was SKIPPED_UNCHANGED; running a 3rd time must not add another batch
    r3 = run_bronze_ingestion(project_root=ws)
    assert r3["batch_id"] == r2["batch_id"]
    log_data_3 = json.loads((ws / "data" / "bronze" / "metadata" / "ingestion_log.json").read_text(encoding="utf-8"))
    assert len(log_data_3["batches"]) == len(log_data["batches"])


def test_original_raw_files_remain_unchanged(tmp_path: Path):
    ws = _create_synthetic_workspace(tmp_path)
    before_hashes = {
        p.name: compute_sha256(p) for p in (ws / "data" / "raw").iterdir() if p.is_file()
    }
    run_bronze_ingestion(project_root=ws)
    after_hashes = {
        p.name: compute_sha256(p) for p in (ws / "data" / "raw").iterdir() if p.is_file()
    }
    assert before_hashes == after_hashes


def test_ingestion_failures_are_logged(tmp_path: Path):
    ws = _create_synthetic_workspace(tmp_path)
    # Corrupt cost_sheet.json so JSON parsing fails
    (ws / "data" / "raw" / "cost_sheet.json").write_text("{invalid json", encoding="utf-8")
    result = run_bronze_ingestion(project_root=ws)

    assert result["exit_code"] == 1
    cs_manifest = next(m for m in result["manifest"] if m["source_name"] == "cost_sheet")
    assert cs_manifest["ingestion_status"] == "FAILED"

    log_text = (ws / "data" / "bronze" / "metadata" / "bronze_ingestion.log").read_text(encoding="utf-8")
    assert "Ingestion failed for source=cost_sheet" in log_text


def test_real_bronze_outputs_readable_and_reconciled():
    """Read-only verification of the actual E:\\Accio\\data\\bronze outputs."""
    summary_path = REAL_ROOT / "data" / "bronze" / "audit" / "ingestion_summary.json"
    if not summary_path.is_file():
        pytest.skip("Real Bronze outputs not yet generated")

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["overall_status"] == "SUCCESS"
    assert summary["sources_succeeded"] == 7

    for contract in summary["quality_contracts"]:
        name = contract["source_name"]
        assert contract["row_count_match"] is True
        assert contract["critical_columns_exist"] is True
        parquet_path = REAL_ROOT / "data" / "bronze" / name / f"{name}.parquet"
        assert parquet_path.is_file()
        meta = pq.read_metadata(parquet_path)
        assert meta.num_rows == contract["source_row_count"]
