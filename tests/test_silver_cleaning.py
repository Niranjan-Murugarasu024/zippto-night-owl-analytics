"""
Automated pytest suite for Stage 2: Silver Data Cleaning & Quality Validation.

Uses temporary directories and synthetic Bronze Parquet fixtures for write and
failure tests, plus read-only verification of real Silver outputs.
"""

import json
from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.bronze.source_discovery import compute_sha256
from src.silver.build_silver import run_silver_pipeline
from src.silver.readers import read_bronze_table


REAL_ROOT = Path(r"e:\Accio")


def _write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), path)


def _with_lineage(df: pd.DataFrame, filename: str) -> pd.DataFrame:
    out = df.copy()
    out["_source_file"] = filename
    out["_ingestion_timestamp_utc"] = "2026-12-27T00:00:00Z"
    out["_source_file_hash"] = "abc123"
    out["_ingestion_batch_id"] = "bronze_testbatch"
    return out


def _create_synthetic_bronze(base: Path, orders_df: pd.DataFrame | None = None) -> Path:
    bronze_dir = base / "data" / "bronze"

    if orders_df is None:
        orders_df = pd.DataFrame(
            [
                # Exact duplicate pair (Stage A)
                ("O1", "C1", "S1", "R1", "BLR", "2026-10-01T00:30:00Z", "legacy_pos", "DELIVERED", 500.0, 0.0, 25.0, None, 15, 12.0, False),
                ("O1", "C1", "S1", "R1", "BLR", "2026-10-01T00:30:00Z", "legacy_pos", "DELIVERED", 500.0, 0.0, 25.0, None, 15, 12.0, False),
                # Normalized duplicate pair across UTC & naive IST + city alias (Stage B)
                ("O2", "C1", "S1", "R1", "Bombay", "2026-10-01T01:00:00Z", "legacy_pos", "DELIVERED", 300.0, 10.0, 0.0, "SAVE15", 15, 14.0, False),
                ("O2", "C1", "S1", "R1", "Mumbai", "2026-10-01 06:30:00", "app", "DELIVERED", 300.0, 10.0, 0.0, "SAVE15", 15, 14.0, False),
                # Refund for O1
                ("O1-R", "C1", "S1", "R1", "Bengaluru", "2026-10-01 07:00:00", "app", "REFUNDED", -500.0, 0.0, 0.0, None, 15, None, False),
                # Test order with synthetic customer not in customers table
                ("O_TEST", "test_cust_9", "S1", "R1", "Gurgaon", "2026-10-01 08:00:00", "app", "DELIVERED", 100.0, 0.0, 0.0, None, 15, 10.0, True),
            ],
            columns=[
                "order_id", "customer_id", "store_id", "rider_id", "city",
                "created_at", "source_system", "status", "gmv", "discount",
                "delivery_fee", "promo_code", "promised_minutes", "delivered_minutes", "is_test",
            ],
        )

    _write_parquet(_with_lineage(orders_df, "orders.csv"), bronze_dir / "orders" / "orders.parquet")
    _write_parquet(
        _with_lineage(pd.DataFrame([{"customer_id": "C1", "city": "Bengaluru", "signup_date": "2026-01-01"}]), "customers.csv"),
        bronze_dir / "customers" / "customers.parquet",
    )
    _write_parquet(
        _with_lineage(pd.DataFrame([{"store_id": "S1", "city": "Bengaluru", "night_enabled": True}]), "stores.csv"),
        bronze_dir / "stores" / "stores.parquet",
    )
    _write_parquet(
        _with_lineage(pd.DataFrame([{"rider_id": "R1", "city": "Bengaluru"}]), "riders.csv"),
        bronze_dir / "riders" / "riders.parquet",
    )
    _write_parquet(
        _with_lineage(pd.DataFrame([{"customer_id": "C1", "experiment_group": "free_delivery", "assigned_at": "2026-09-28"}]), "experiment_assignment.csv"),
        bronze_dir / "experiment_assignment" / "experiment_assignment.parquet",
    )
    _write_parquet(
        _with_lineage(pd.DataFrame([{"hour": h, "rider_cost_per_order": 40.0} for h in range(24)]), "cost_rider_by_hour.csv"),
        bronze_dir / "cost_rider_by_hour" / "cost_rider_by_hour.parquet",
    )
    _write_parquet(
        _with_lineage(
            pd.DataFrame([{
                "gross_margin_on_goods": 0.22,
                "packaging_cost_per_order": 7.0,
                "night_store_cost_per_store_per_night_inr": 2300.0,
                "notes": "Synthetic",
            }]),
            "cost_sheet.json",
        ),
        bronze_dir / "cost_sheet" / "cost_sheet.parquet",
    )
    return base


def test_bronze_loading_and_missing_input_handling(tmp_path: Path):
    ws = _create_synthetic_bronze(tmp_path)
    df = read_bronze_table(ws / "data" / "bronze", "orders")
    assert "_bronze_row_number" in df.columns

    # Remove riders Bronze table -> Silver must fail cleanly with exit_code=1
    (ws / "data" / "bronze" / "riders" / "riders.parquet").unlink()
    res = run_silver_pipeline(project_root=ws)
    assert res["exit_code"] == 1


def test_city_normalization_and_unknown_city_quarantine(tmp_path: Path):
    orders = pd.DataFrame(
        [
            ("O1", "C1", "S1", "R1", " bengaluru ", "2026-10-01 06:00:00", "app", "DELIVERED", 200.0, 0.0, 0.0, None, 15, 10.0, False),
            ("O2", "C1", "S1", "R1", "Atlantis", "2026-10-01 06:00:00", "app", "DELIVERED", 200.0, 0.0, 0.0, None, 15, 10.0, False),
        ],
        columns=[
            "order_id", "customer_id", "store_id", "rider_id", "city",
            "created_at", "source_system", "status", "gmv", "discount",
            "delivery_fee", "promo_code", "promised_minutes", "delivered_minutes", "is_test",
        ],
    )
    ws = _create_synthetic_bronze(tmp_path, orders)
    res = run_silver_pipeline(project_root=ws)
    assert res["exit_code"] == 0

    silver_orders = pd.read_parquet(ws / "data" / "silver" / "orders" / "orders.parquet")
    assert list(silver_orders["city"]) == ["Bengaluru"]
    assert list(silver_orders["city_raw"]) == [" bengaluru "]

    q_city = pd.read_parquet(ws / "data" / "silver" / "quarantine" / "unknown_city_values.parquet")
    assert len(q_city) == 1
    assert q_city["city_raw"].iloc[0] == "Atlantis"


def test_mixed_timestamps_and_invalid_timestamp_quarantine(tmp_path: Path):
    orders = pd.DataFrame(
        [
            ("O_UTC", "C1", "S1", "R1", "Bengaluru", "2026-10-01T00:00:00Z", "legacy_pos", "DELIVERED", 200.0, 0.0, 0.0, None, 15, 10.0, False),
            ("O_IST", "C1", "S1", "R1", "Bengaluru", "2026-10-01 05:30:00", "app", "DELIVERED", 200.0, 0.0, 0.0, None, 15, 10.0, False),
            ("O_BAD", "C1", "S1", "R1", "Bengaluru", "not-a-timestamp", "app", "DELIVERED", 200.0, 0.0, 0.0, None, 15, 10.0, False),
        ],
        columns=[
            "order_id", "customer_id", "store_id", "rider_id", "city",
            "created_at", "source_system", "status", "gmv", "discount",
            "delivery_fee", "promo_code", "promised_minutes", "delivered_minutes", "is_test",
        ],
    )
    ws = _create_synthetic_bronze(tmp_path, orders)
    res = run_silver_pipeline(project_root=ws)
    assert res["exit_code"] == 0

    silver_orders = pd.read_parquet(ws / "data" / "silver" / "orders" / "orders.parquet")
    assert len(silver_orders) == 2
    assert "Asia/Kolkata" in str(silver_orders["created_at_ist"].dtype)
    # UTC 00:00Z == IST 05:30+05:30
    assert silver_orders["created_at_ist"].nunique() == 1

    q_ts = pd.read_parquet(ws / "data" / "silver" / "quarantine" / "invalid_timestamps.parquet")
    assert len(q_ts) == 1
    assert q_ts["order_id"].iloc[0] == "O_BAD"


def test_deduplication_and_conflicting_order_quarantine(tmp_path: Path):
    orders = pd.DataFrame(
        [
            # Exact dup
            ("O1", "C1", "S1", "R1", "Bengaluru", "2026-10-01 06:00:00", "app", "DELIVERED", 200.0, 0.0, 0.0, None, 15, 10.0, False),
            ("O1", "C1", "S1", "R1", "Bengaluru", "2026-10-01 06:00:00", "app", "DELIVERED", 200.0, 0.0, 0.0, None, 15, 10.0, False),
            # Conflicting GMV on same order_id -> both rows quarantined
            ("O_CONF", "C1", "S1", "R1", "Bengaluru", "2026-10-01 07:00:00", "app", "DELIVERED", 200.0, 0.0, 0.0, None, 15, 10.0, False),
            ("O_CONF", "C1", "S1", "R1", "Bengaluru", "2026-10-01 07:00:00", "app", "DELIVERED", 999.0, 0.0, 0.0, None, 15, 10.0, False),
        ],
        columns=[
            "order_id", "customer_id", "store_id", "rider_id", "city",
            "created_at", "source_system", "status", "gmv", "discount",
            "delivery_fee", "promo_code", "promised_minutes", "delivered_minutes", "is_test",
        ],
    )
    ws = _create_synthetic_bronze(tmp_path, orders)
    res = run_silver_pipeline(project_root=ws)
    assert res["exit_code"] == 0

    silver_orders = pd.read_parquet(ws / "data" / "silver" / "orders" / "orders.parquet")
    assert list(silver_orders["order_id"]) == ["O1"]

    q_conf = pd.read_parquet(ws / "data" / "silver" / "quarantine" / "conflicting_order_ids.parquet")
    assert len(q_conf) == 2
    assert set(q_conf["order_id"]) == {"O_CONF"}
    assert "gmv" in q_conf["_conflicting_columns"].iloc[0]


def test_refund_processing_orphan_and_test_classification(tmp_path: Path):
    orders = pd.DataFrame(
        [
            ("O1", "C1", "S1", "R1", "Bengaluru", "2026-10-01 06:00:00", "app", "DELIVERED", 500.0, 0.0, 0.0, None, 15, 10.0, False),
            ("O1-R", "C1", "S1", "R1", "Bengaluru", "2026-10-01 07:00:00", "app", "REFUNDED", -500.0, 0.0, 0.0, None, 15, None, False),
            ("ORPHAN-R", "C1", "S1", "R1", "Bengaluru", "2026-10-01 08:00:00", "app", "REFUNDED", -150.0, 0.0, 0.0, None, 15, None, False),
            ("O_TEST", "test_cust_1", "S1", "R1", "Bengaluru", "2026-10-01 09:00:00", "app", "DELIVERED", 100.0, 0.0, 0.0, None, 15, 10.0, True),
        ],
        columns=[
            "order_id", "customer_id", "store_id", "rider_id", "city",
            "created_at", "source_system", "status", "gmv", "discount",
            "delivery_fee", "promo_code", "promised_minutes", "delivered_minutes", "is_test",
        ],
    )
    ws = _create_synthetic_bronze(tmp_path, orders)
    res = run_silver_pipeline(project_root=ws)
    assert res["exit_code"] == 0
    assert res["refund_summary"]["total_refund_transactions"] == 2
    assert res["refund_summary"]["linked_refund_count"] == 1
    assert res["refund_summary"]["orphan_refund_count"] == 1
    assert res["refund_summary"]["quarantined_orphan_refunds"] == 1

    # Clean Silver refunds must contain ONLY the validated linked refund
    refunds = pd.read_parquet(ws / "data" / "silver" / "refunds" / "refunds.parquet")
    assert len(refunds) == 1
    assert refunds["refund_id"].iloc[0] == "O1-R"
    assert refunds["original_order_id"].iloc[0] == "O1"
    assert bool(refunds["is_linked_to_base_order"].iloc[0]) is True
    assert "ORPHAN-R" not in set(refunds["refund_id"])
    assert (refunds["refund_amount"] > 0).all()
    assert (refunds["gmv"] < 0).all()

    # Orphan refund must be preserved in quarantine/referential_integrity_exceptions.parquet
    ri_q = pd.read_parquet(ws / "data" / "silver" / "quarantine" / "referential_integrity_exceptions.parquet")
    assert len(ri_q) == 1
    orphan_row = ri_q.iloc[0]
    assert orphan_row["refund_id"] == "ORPHAN-R"
    assert orphan_row["original_order_id"] == "ORPHAN"
    assert orphan_row["_exception_classification"] == "ORPHAN_REFUND"
    assert float(orphan_row["gmv"]) == -150.0
    assert float(orphan_row["refund_amount"]) == 150.0
    assert "_bronze_row_number" in ri_q.columns
    assert "_source_file" in ri_q.columns
    assert "_source_file_hash" in ri_q.columns
    assert "_ingestion_batch_id" in ri_q.columns

    # Reconciliation must account for both refund records (1 clean + 1 quarantined)
    ord_recon = res["reconciliation"]["orders_reconciliation"]
    assert ord_recon["silver_refund_rows"] == 1
    assert ord_recon["orphan_refunds_quarantined"] == 1
    assert ord_recon["balance_check_passed"] is True

    # Refund linkage audit must account for both refund transactions
    linkage_audit = pd.read_csv(ws / "data" / "silver" / "audit" / "refund_linkage_audit.csv")
    assert len(linkage_audit) == 2
    assert set(linkage_audit["linkage_status"]) == {"VALID_LINKED_REFUND", "QUARANTINED_ORPHAN_REFUND"}

    base_orders = pd.read_parquet(ws / "data" / "silver" / "orders" / "orders.parquet")
    assert len(base_orders) == 2
    test_row = base_orders[base_orders["order_id"] == "O_TEST"].iloc[0]
    assert bool(test_row["is_test"]) is True
    assert bool(test_row["is_analytics_eligible"]) is False

    # Test customer exception is classified separately, while orphan refund is quarantined in RI
    assert res["ri_audit"]["foreign_key_checks"]["orders_to_customers"]["expected_test_exceptions"] == 1
    assert res["ri_audit"]["foreign_key_checks"]["refunds_to_base_orders"]["quarantined_unmatched"] == 1


def test_repeat_run_idempotency_and_bronze_immutability(tmp_path: Path):
    ws = _create_synthetic_bronze(tmp_path)
    bronze_orders_path = ws / "data" / "bronze" / "orders" / "orders.parquet"
    before_hash = compute_sha256(bronze_orders_path)

    r1 = run_silver_pipeline(project_root=ws)
    df1 = pd.read_parquet(ws / "data" / "silver" / "orders" / "orders.parquet")

    r2 = run_silver_pipeline(project_root=ws)
    df2 = pd.read_parquet(ws / "data" / "silver" / "orders" / "orders.parquet")

    after_hash = compute_sha256(bronze_orders_path)
    assert before_hash == after_hash
    assert r1["reconciliation"] == r2["reconciliation"]
    pd.testing.assert_frame_equal(df1, df2)


def test_real_silver_reconciliation_and_quality_pass():
    """Read-only verification against the actual E:\\Accio\\data\\silver outputs."""
    recon_path = REAL_ROOT / "data" / "silver" / "audit" / "silver_reconciliation.json"
    qual_path = REAL_ROOT / "data" / "silver" / "audit" / "silver_quality_report.json"
    if not recon_path.is_file():
        pytest.skip("Real Silver outputs not yet generated")

    recon = json.loads(recon_path.read_text(encoding="utf-8"))
    qual = json.loads(qual_path.read_text(encoding="utf-8"))

    assert qual["overall_status"] == "PASS"
    assert qual["summary"]["FAIL"] == 0
    assert recon["orders_reconciliation"]["balance_check_passed"] is True
    assert recon["orders_reconciliation"]["bronze_order_rows"] == 340249
    assert recon["test_and_status_reconciliation"]["non_test_by_status"] == {
        "DELIVERED": 316981,
        "REFUNDED": 10005,
        "CANCELLED": 8661,
    }
