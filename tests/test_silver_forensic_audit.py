"""
Automated pytest suite for the Independent Silver Forensic Data Audit.

Verifies that `src.audits` detects deliberately introduced defects in synthetic
datasets (in tmp_path) and generates all 15 audit deliverables without
modifying any input files.
"""

import json
from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.audits.city_checks import audit_cities
from src.audits.duplicate_checks import audit_duplicates
from src.audits.experiment_checks import audit_experiment_readiness
from src.audits.financial_checks import audit_financials
from src.audits.integrity_checks import audit_integrity
from src.audits.inventory import build_inventory
from src.audits.lineage_checks import verify_lineage
from src.audits.profiling import profile_silver_tables
from src.audits.reconciliation import build_row_reconciliation
from src.audits.refund_checks import audit_refunds
from src.audits.silver_forensic_audit import run_forensic_audit
from src.audits.timestamp_checks import audit_timestamps


def _wp(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), path)


def _lineage(df: pd.DataFrame, fname: str) -> pd.DataFrame:
    out = df.copy()
    out["_source_file"] = fname
    out["_ingestion_timestamp_utc"] = "2026-12-27T00:00:00Z"
    out["_source_file_hash"] = "hash123"
    out["_ingestion_batch_id"] = "bronze_b1"
    return out


def _make_clean_synthetic_pair(base: Path) -> Path:
    """Create a valid, minimal Bronze + Silver synthetic workspace."""
    b = base / "data" / "bronze"
    s = base / "data" / "silver"

    b_orders = _lineage(
        pd.DataFrame([
            ("O1", "C1", "S1", "R1", "BLR", "2026-10-01T01:00:00Z", "legacy_pos", "DELIVERED", 500.0, 0.0, 25.0, None, 15, 12.0, False),
            ("O1-R", "C1", "S1", "R1", "Bengaluru", "2026-10-01 07:00:00", "app", "REFUNDED", -500.0, 0.0, 0.0, None, 15, None, False),
        ], columns=[
            "order_id", "customer_id", "store_id", "rider_id", "city", "created_at",
            "source_system", "status", "gmv", "discount", "delivery_fee", "promo_code",
            "promised_minutes", "delivered_minutes", "is_test",
        ]),
        "orders.csv",
    )
    _wp(b_orders, b / "orders" / "orders.parquet")

    b_cust = _lineage(pd.DataFrame([
        {"customer_id": "C1", "city": "Bengaluru", "signup_date": "2026-01-01"},
        {"customer_id": "C2", "city": "Bengaluru", "signup_date": "2026-01-02"},
    ]), "customers.csv")
    _wp(b_cust, b / "customers" / "customers.parquet")

    b_stores = _lineage(pd.DataFrame([{"store_id": "S1", "city": "Bengaluru", "night_enabled": True}]), "stores.csv")
    _wp(b_stores, b / "stores" / "stores.parquet")

    b_riders = _lineage(pd.DataFrame([{"rider_id": "R1", "city": "Bengaluru"}]), "riders.csv")
    _wp(b_riders, b / "riders" / "riders.parquet")

    b_exp = _lineage(pd.DataFrame([
        {"customer_id": "C1", "experiment_group": "free_delivery", "assigned_at": "2026-09-28"},
        {"customer_id": "C2", "experiment_group": "control", "assigned_at": "2026-09-28"},
    ]), "experiment_assignment.csv")
    _wp(b_exp, b / "experiment_assignment" / "experiment_assignment.parquet")

    b_rc = _lineage(pd.DataFrame([{"hour": h, "rider_cost_per_order": 40.0} for h in range(24)]), "cost_rider_by_hour.csv")
    _wp(b_rc, b / "cost_rider_by_hour" / "cost_rider_by_hour.parquet")

    b_cs = _lineage(pd.DataFrame([{"gross_margin_on_goods": 0.22, "packaging_cost_per_order": 7.0, "night_store_cost_per_store_per_night_inr": 2300.0, "notes": "ok"}]), "cost_sheet.json")
    _wp(b_cs, b / "cost_sheet" / "cost_sheet.parquet")

    # Silver tables
    s_orders = b_orders.iloc[[0]].copy()
    s_orders["_bronze_row_number"] = [0]
    s_orders["city_raw"] = ["BLR"]
    s_orders["city"] = ["Bengaluru"]
    s_orders["created_at_raw"] = ["2026-10-01T01:00:00Z"]
    s_orders["created_at_ist"] = pd.to_datetime(["2026-10-01T01:00:00Z"], utc=True).tz_convert("Asia/Kolkata")
    s_orders["is_analytics_eligible"] = [True]
    _wp(s_orders, s / "orders" / "orders.parquet")

    s_ref = b_orders.iloc[[1]].rename(columns={"order_id": "refund_id", "created_at_ist": "refunded_at_ist"}).copy()
    s_ref["_bronze_row_number"] = [1]
    s_ref["original_order_id"] = ["O1"]
    s_ref["city_raw"] = ["Bengaluru"]
    s_ref["city"] = ["Bengaluru"]
    s_ref["created_at_raw"] = ["2026-10-01 07:00:00"]
    s_ref["refunded_at_ist"] = pd.to_datetime(["2026-10-01 07:00:00"]).tz_localize("Asia/Kolkata")
    s_ref["refund_amount"] = [500.0]
    s_ref["is_linked_to_base_order"] = [True]
    s_ref["is_analytics_eligible"] = [True]
    _wp(s_ref, s / "refunds" / "refunds.parquet")

    s_cust = b_cust.copy()
    s_cust["_bronze_row_number"] = [0, 1]
    s_cust["city_raw"] = s_cust["city"]
    s_cust["signup_date"] = pd.to_datetime(s_cust["signup_date"]).dt.date
    _wp(s_cust, s / "customers" / "customers.parquet")

    s_stores = b_stores.copy()
    s_stores["_bronze_row_number"] = [0]
    s_stores["city_raw"] = s_stores["city"]
    _wp(s_stores, s / "stores" / "stores.parquet")

    s_riders = b_riders.copy()
    s_riders["_bronze_row_number"] = [0]
    s_riders["city_raw"] = s_riders["city"]
    _wp(s_riders, s / "riders" / "riders.parquet")

    s_exp = b_exp.copy()
    s_exp["_bronze_row_number"] = [0, 1]
    s_exp["assigned_at_raw"] = s_exp["assigned_at"]
    s_exp["assigned_at_ist"] = pd.to_datetime(s_exp["assigned_at"]).dt.tz_localize("Asia/Kolkata")
    _wp(s_exp, s / "experiment_assignment" / "experiment_assignment.parquet")

    s_rc = b_rc.copy()
    s_rc["_bronze_row_number"] = list(range(24))
    _wp(s_rc, s / "cost_rider_by_hour" / "cost_rider_by_hour.parquet")

    s_cs = b_cs.copy()
    s_cs["_bronze_row_number"] = [0]
    _wp(s_cs, s / "cost_sheet" / "cost_sheet.parquet")

    # Empty quarantines & audit
    for q in ("conflicting_order_ids", "invalid_timestamps", "unknown_city_values", "referential_integrity_exceptions"):
        _wp(pd.DataFrame({"_bronze_row_number": pd.Series(dtype="int64")}), s / "quarantine" / f"{q}.parquet")

    (s / "audit").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(columns=["order_id", "bronze_row_number", "stage", "action", "reason", "source_system", "city_raw"]).to_csv(
        s / "audit" / "deduplication_audit.csv", index=False
    )
    return base


def test_clean_synthetic_audit_passes_and_generates_15_reports(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    res = run_forensic_audit(ws)
    assert res["verdict"] == "READY FOR GOLD"
    assert res["exit_code"] == 0

    out = ws / "outputs" / "silver_deep_audit"
    expected_files = [
        "00_EXECUTIVE_REPORT.md", "01_TABLE_INVENTORY.md", "02_COLUMN_PROFILING.csv",
        "03_DUPLICATE_FORENSIC_REPORT.md", "04_LINEAGE_VALIDATION.md", "05_TIMESTAMP_VALIDATION.md",
        "06_CITY_STANDARDIZATION.md", "07_REFUND_FORENSIC_REPORT.md", "08_REFERENTIAL_INTEGRITY.md",
        "09_FINANCIAL_DATA_QUALITY.md", "10_EXPERIMENT_DATA_READINESS.md", "11_ROW_RECONCILIATION.csv",
        "12_AUDIT_CHECK_REGISTER.csv", "13_AUDIT_RESULTS.json", "14_SHA256_BEFORE_AFTER.csv",
    ]
    for f in expected_files:
        assert (out / f).is_file(), f"Missing report {f}"

    sha_df = pd.read_csv(out / "14_SHA256_BEFORE_AFTER.csv")
    assert sha_df["unchanged"].all()


def test_missing_table_detected(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    (ws / "data" / "silver" / "riders" / "riders.parquet").unlink()
    res = run_forensic_audit(ws)
    assert res["verdict"] == "NOT READY FOR GOLD"
    assert res["exit_code"] == 1


def test_lineage_invalid_row_number_detected(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, bronze_dfs, silver_dfs, _, _ = build_inventory(ws)
    silver_dfs["orders"]["_bronze_row_number"] = [999]
    _, checks = verify_lineage(bronze_dfs, silver_dfs)
    assert checks[0].status == "FAIL"
    assert checks[0].discrepancy_count > 0


def test_timestamp_wrong_conversion_detected(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, bronze_dfs, silver_dfs, _, _ = build_inventory(ws)
    # Corrupt created_at_ist by shifting +1 hour
    silver_dfs["orders"]["created_at_ist"] = silver_dfs["orders"]["created_at_ist"] + pd.Timedelta(hours=1)
    _, checks = audit_timestamps(
        bronze_dfs["orders"], silver_dfs["orders"], silver_dfs["refunds"],
        silver_dfs["experiment_assignment"], silver_dfs["customers"],
    )
    assert checks[0].status == "FAIL"
    assert checks[0].discrepancy_count >= 1


def test_city_alias_mismatch_detected(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, _, silver_dfs, _, _ = build_inventory(ws)
    silver_dfs["orders"]["city"] = ["Mumbai"]  # raw was BLR -> should be Bengaluru
    _, checks = audit_cities(silver_dfs)
    assert checks[0].status == "FAIL"


def test_orphan_refund_and_amount_mismatch_detected(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, bronze_dfs, silver_dfs, q_dfs, _ = build_inventory(ws)
    silver_dfs["refunds"]["original_order_id"] = ["NON_EXISTENT"]
    silver_dfs["refunds"]["refund_amount"] = [123.0]
    _, checks = audit_refunds(bronze_dfs["orders"], silver_dfs["orders"], silver_dfs["refunds"], q_dfs["referential_integrity_exceptions"])
    assert checks[0].status == "FAIL"
    assert checks[0].discrepancy_count >= 2


def test_pk_and_fk_violations_detected(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, _, silver_dfs, q_dfs, _ = build_inventory(ws)
    silver_dfs["orders"] = pd.concat([silver_dfs["orders"], silver_dfs["orders"]], ignore_index=True)
    silver_dfs["orders"].loc[1, "customer_id"] = "MISSING_PROD_CUST"
    _, checks = audit_integrity(silver_dfs, q_dfs)
    assert any(c.check_id == "INT-001" and c.status == "FAIL" for c in checks)
    assert any(c.check_id == "INT-002" and c.status == "FAIL" for c in checks)


def test_financial_sign_anomaly_detected(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, bronze_dfs, silver_dfs, _, _ = build_inventory(ws)
    silver_dfs["orders"]["gmv"] = [-10.0]
    _, checks = audit_financials(bronze_dfs, silver_dfs)
    assert checks[0].status == "FAIL"


def test_experiment_duplication_and_zero_order_user_retention(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, _, silver_dfs, _, _ = build_inventory(ws)
    summary, checks = audit_experiment_readiness(silver_dfs)
    assert checks[0].status == "PASS"
    assert summary["zero_any_order_users"] == 1  # C2 has 0 orders and is retained

    # Duplicate assignment -> FAIL
    silver_dfs["experiment_assignment"] = pd.concat([silver_dfs["experiment_assignment"], silver_dfs["experiment_assignment"].iloc[[0]]], ignore_index=True)
    _, checks_bad = audit_experiment_readiness(silver_dfs)
    assert checks_bad[0].status == "FAIL"


def test_overlapping_reconciliation_detected(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, bronze_dfs, silver_dfs, q_dfs, _ = build_inventory(ws)
    # Put same _bronze_row_number in both orders and refunds -> overlap
    silver_dfs["refunds"]["_bronze_row_number"] = [0]
    _, recon_summary, checks = build_row_reconciliation(bronze_dfs["orders"], silver_dfs["orders"], silver_dfs["refunds"], q_dfs)
    assert checks[0].status == "FAIL"
    assert recon_summary["overlap_count"] == 1


def test_duplicate_detection_catches_unresolved_duplicate(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, bronze_dfs, silver_dfs, q_dfs, _ = build_inventory(ws)
    silver_dfs["orders"] = pd.concat([silver_dfs["orders"], silver_dfs["orders"]], ignore_index=True)
    _, checks = audit_duplicates(bronze_dfs["orders"], silver_dfs["orders"], silver_dfs["refunds"], q_dfs["conflicting_order_ids"])
    assert checks[0].status == "FAIL"


def test_profiling_detects_delivered_null_duration(tmp_path: Path):
    ws = _make_clean_synthetic_pair(tmp_path)
    _, _, silver_dfs, _, _ = build_inventory(ws)
    silver_dfs["orders"]["delivered_minutes"] = [None]
    _, checks = profile_silver_tables(silver_dfs)
    prof2 = next(c for c in checks if c.check_id == "PROF-002")
    assert prof2.status == "WARNING"
