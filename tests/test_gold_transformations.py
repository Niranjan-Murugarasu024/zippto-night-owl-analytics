"""
Automated pytest suite for Stage 3: Gold Data Warehouse Transformations.

Covers synthetic Silver fixtures (in tmp_path) and read-only verification of
real Gold outputs and Silver immutability.
"""

import json
from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.bronze.source_discovery import compute_sha256
from src.gold.build_gold import run_gold_pipeline


REAL_ROOT = Path(r"e:\Accio")


def _wp(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), path)


def _lineage(df: pd.DataFrame, fname: str) -> pd.DataFrame:
    out = df.copy()
    out["_source_file"] = fname
    out["_ingestion_timestamp_utc"] = "2026-12-27T00:00:00Z"
    out["_source_file_hash"] = "hash123"
    out["_ingestion_batch_id"] = "bronze_b1"
    out["_bronze_row_number"] = list(range(len(out)))
    return out


def _create_synthetic_silver(base: Path) -> Path:
    s = base / "data" / "silver"

    orders = _lineage(
        pd.DataFrame([
            # Pre-launch delivered
            ("O_PRE", "C1", "S1", "R1", "Bengaluru", "Bengaluru", "2026-09-20 10:00:00", pd.Timestamp("2026-09-20 10:00:00", tz="Asia/Kolkata"), "app", "DELIVERED", 500.0, 20.0, 25.0, "SAVE15", 15, 12.0, False, True),
            # Post-launch night delivered (03:59 IST -> Night)
            ("O_NIGHT", "C1", "S1", "R1", "Bengaluru", "BLR", "2026-09-28 03:59:00", pd.Timestamp("2026-09-28 03:59:00", tz="Asia/Kolkata"), "app", "DELIVERED", 400.0, 0.0, 0.0, None, 15, 15.0, False, True),
            # Post-launch day boundary (04:00 IST -> Day)
            ("O_DAY", "C1", "S1", "R1", "Bengaluru", "Bengaluru", "2026-09-28 04:00:00", pd.Timestamp("2026-09-28 04:00:00", tz="Asia/Kolkata"), "app", "DELIVERED", 300.0, 0.0, 25.0, None, 15, 18.0, False, True),
            # Cancelled eligible
            ("O_CANC", "C1", "S1", "R1", "Bengaluru", "Bengaluru", "2026-09-29 01:00:00", pd.Timestamp("2026-09-29 01:00:00", tz="Asia/Kolkata"), "app", "CANCELLED", 200.0, 0.0, 0.0, None, 15, None, False, True),
            # Test order (must be excluded from Gold facts)
            ("O_TEST", "test_c", "S1", "R1", "Bengaluru", "Bengaluru", "2026-09-29 02:00:00", pd.Timestamp("2026-09-29 02:00:00", tz="Asia/Kolkata"), "app", "DELIVERED", 100.0, 0.0, 0.0, None, 15, 10.0, True, False),
        ], columns=[
            "order_id", "customer_id", "store_id", "rider_id", "city", "city_raw",
            "created_at_raw", "created_at_ist", "source_system", "status",
            "gmv", "discount", "delivery_fee", "promo_code", "promised_minutes",
            "delivered_minutes", "is_test", "is_analytics_eligible",
        ]),
        "orders.csv",
    )
    _wp(orders, s / "orders" / "orders.parquet")

    # 2 partial refunds for O_NIGHT (1:N refund aggregation test without order row multiplication)
    # + 1 ineligible test refund (must be excluded)
    refunds = _lineage(
        pd.DataFrame([
            ("O_NIGHT-R1", "O_NIGHT", "C1", "S1", "R1", "Bengaluru", "Bengaluru", "2026-09-29 10:00:00", pd.Timestamp("2026-09-29 10:00:00", tz="Asia/Kolkata"), "app", "REFUNDED", -100.0, 100.0, True, False, True),
            ("O_NIGHT-R2", "O_NIGHT", "C1", "S1", "R1", "Bengaluru", "Bengaluru", "2026-09-30 10:00:00", pd.Timestamp("2026-09-30 10:00:00", tz="Asia/Kolkata"), "app", "REFUNDED", -50.0, 50.0, True, False, True),
            ("O_TEST-R", "O_TEST", "test_c", "S1", "R1", "Bengaluru", "Bengaluru", "2026-09-30 10:00:00", pd.Timestamp("2026-09-30 10:00:00", tz="Asia/Kolkata"), "app", "REFUNDED", -10.0, 10.0, True, True, False),
        ], columns=[
            "refund_id", "original_order_id", "customer_id", "store_id", "rider_id",
            "city", "city_raw", "created_at_raw", "refunded_at_ist", "source_system",
            "status", "gmv", "refund_amount", "is_linked_to_base_order",
            "is_test", "is_analytics_eligible",
        ]),
        "orders.csv",
    )
    _wp(refunds, s / "refunds" / "refunds.parquet")

    customers = _lineage(pd.DataFrame([
        {"customer_id": "C1", "city": "Bengaluru", "city_raw": "Bengaluru", "signup_date": pd.Timestamp("2026-01-01").date()},
        {"customer_id": "C2_ZERO", "city": "Bengaluru", "city_raw": "Bengaluru", "signup_date": pd.Timestamp("2026-01-02").date()},
    ]), "customers.csv")
    _wp(customers, s / "customers" / "customers.parquet")

    stores = _lineage(pd.DataFrame([
        {"store_id": "S1", "city": "Bengaluru", "city_raw": "Bengaluru", "night_enabled": True},
        {"store_id": "S2", "city": "Bengaluru", "city_raw": "Bengaluru", "night_enabled": False},
    ]), "stores.csv")
    _wp(stores, s / "stores" / "stores.parquet")

    riders = _lineage(pd.DataFrame([
        {"rider_id": "R1", "city": "Bengaluru", "city_raw": "Bengaluru"},
    ]), "riders.csv")
    _wp(riders, s / "riders" / "riders.parquet")

    exp = _lineage(pd.DataFrame([
        {"customer_id": "C1", "experiment_group": "free_delivery", "assigned_at_raw": "2026-09-28", "assigned_at_ist": pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")},
        {"customer_id": "C2_ZERO", "experiment_group": "control", "assigned_at_raw": "2026-09-28", "assigned_at_ist": pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")},
    ]), "experiment_assignment.csv")
    _wp(exp, s / "experiment_assignment" / "experiment_assignment.parquet")

    rc = _lineage(pd.DataFrame([
        {"hour": h, "rider_cost_per_order": 58.0 if h < 4 else 34.0} for h in range(24)
    ]), "cost_rider_by_hour.csv")
    _wp(rc, s / "cost_rider_by_hour" / "cost_rider_by_hour.parquet")

    cs = _lineage(pd.DataFrame([{
        "gross_margin_on_goods": 0.22,
        "packaging_cost_per_order": 7.0,
        "night_store_cost_per_store_per_night_inr": 2300.0,
        "notes": "Synthetic",
    }]), "cost_sheet.json")
    _wp(cs, s / "cost_sheet" / "cost_sheet.parquet")

    return base


def test_missing_silver_input_fails_cleanly(tmp_path: Path):
    ws = _create_synthetic_silver(tmp_path)
    (ws / "data" / "silver" / "stores" / "stores.parquet").unlink()
    res = run_gold_pipeline(project_root=ws)
    assert res["exit_code"] == 1


def test_gold_pipeline_synthetic_end_to_end(tmp_path: Path):
    ws = _create_synthetic_silver(tmp_path)
    res = run_gold_pipeline(project_root=ws)
    assert res["exit_code"] == 0
    assert res["overall_status"] == "PASS"

    g = ws / "data" / "gold"
    fo = pd.read_parquet(g / "facts" / "FactOrders.parquet")
    fr = pd.read_parquet(g / "facts" / "FactRefunds.parquet")
    fc = pd.read_parquet(g / "facts" / "FactCancelledOrders.parquet")
    feu = pd.read_parquet(g / "facts" / "FactExperimentUsers.parquet")
    feuw = pd.read_parquet(g / "facts" / "FactExperimentUserWeek.parquet")
    fsnc = pd.read_parquet(g / "facts" / "FactStoreNightCosts.parquet")
    dim_time = pd.read_parquet(g / "dimensions" / "DimTime.parquet")

    # Orders filtering & 04:00 boundary
    assert len(fo) == 3
    assert set(fo["order_id"]) == {"O_PRE", "O_NIGHT", "O_DAY"}
    assert bool(fo.loc[fo["order_id"] == "O_NIGHT", "is_night_order"].iloc[0]) is True
    assert bool(fo.loc[fo["order_id"] == "O_DAY", "is_night_order"].iloc[0]) is False
    assert bool(fo.loc[fo["order_id"] == "O_PRE", "is_since_launch"].iloc[0]) is False
    assert len(dim_time) == 24

    # On-time SLA: O_NIGHT 15<=15 True, O_DAY 18<=15 False
    assert bool(fo.loc[fo["order_id"] == "O_NIGHT", "on_time_flag"].iloc[0]) is True
    assert bool(fo.loc[fo["order_id"] == "O_DAY", "on_time_flag"].iloc[0]) is False

    # Cancelled & Test separation
    assert len(fc) == 1
    assert fc["order_id"].iloc[0] == "O_CANC"
    assert "O_TEST" not in set(fo["order_id"])

    # 1:N Refund aggregation without multiplying FactOrders rows
    o_night = fo.loc[fo["order_id"] == "O_NIGHT"].iloc[0]
    assert o_night["refund_amount"] == pytest.approx(150.0)
    assert o_night["refund_transaction_count"] == 2
    assert o_night["net_gmv"] == pytest.approx(250.0)
    assert o_night["net_revenue"] == pytest.approx(0.22 * 250.0)
    assert o_night["rider_cost"] == pytest.approx(58.0)
    assert o_night["packaging_cost"] == pytest.approx(7.0)
    assert o_night["variable_contribution_margin"] == pytest.approx(0.22 * 250.0 - 58.0 - 7.0)

    # FactRefunds excludes test refund and preserves distinct refund vs orig order dates
    assert len(fr) == 2
    assert set(fr["refund_id"]) == {"O_NIGHT-R1", "O_NIGHT-R2"}
    assert (fr["original_order_date_key"] == 20260928).all()
    assert set(fr["refund_date_key"]) == {20260929, 20260930}

    # Experiment users: zero-order C2_ZERO retained, pre-assignment O_PRE excluded from post
    assert len(feu) == 2
    c1 = feu.loc[feu["customer_id"] == "C1"].iloc[0]
    c2 = feu.loc[feu["customer_id"] == "C2_ZERO"].iloc[0]
    assert c1["pre_assignment_orders"] == 1
    assert c1["post_assignment_total_orders"] == 2
    assert c1["post_assignment_night_orders"] == 1
    assert c2["post_assignment_total_orders"] == 0
    assert bool(c2["has_any_post_assignment_order"]) is False

    # User-week grain uniqueness & zero-order user-week preservation
    assert len(feuw) == len(feuw.drop_duplicates(subset=["customer_id", "week_start_date"]))
    assert (feuw.loc[feuw["customer_id"] == "C2_ZERO", "weekly_total_orders"] == 0).all()

    # Store-night fixed costs: 1 night-enabled store (S1) x 3 experiment days (Sep 28..30)
    assert len(fsnc) == 3
    assert (fsnc["store_id"] == "S1").all()
    assert fsnc["fixed_store_night_cost"].sum() == pytest.approx(3 * 2300.0)


def test_deterministic_repeat_run_and_silver_immutability(tmp_path: Path):
    ws = _create_synthetic_silver(tmp_path)
    silver_orders_path = ws / "data" / "silver" / "orders" / "orders.parquet"
    before_hash = compute_sha256(silver_orders_path)

    r1 = run_gold_pipeline(project_root=ws)
    r2 = run_gold_pipeline(project_root=ws)
    after_hash = compute_sha256(silver_orders_path)

    assert before_hash == after_hash
    assert r1["exit_code"] == 0 and r2["exit_code"] == 0
    assert r2["determinism"]["matches_prior_build"] is True


def test_real_gold_outputs_and_reconciliations():
    """Read-only verification of actual E:\\Accio\\data\\gold outputs."""
    qual_path = REAL_ROOT / "data" / "gold" / "audit" / "gold_quality_report.json"
    if not qual_path.is_file():
        pytest.skip("Real Gold outputs not yet generated")

    qual = json.loads(qual_path.read_text(encoding="utf-8"))
    recon = json.loads((REAL_ROOT / "data" / "gold" / "audit" / "gold_reconciliation.json").read_text(encoding="utf-8"))
    fin = json.loads((REAL_ROOT / "data" / "gold" / "audit" / "gold_financial_reconciliation.json").read_text(encoding="utf-8"))
    exp = json.loads((REAL_ROOT / "data" / "gold" / "audit" / "gold_experiment_reconciliation.json").read_text(encoding="utf-8"))

    assert qual["overall_status"] == "PASS"
    assert recon["gold_fact_orders"] == 316981
    assert recon["gold_fact_refunds"] == 10005
    assert recon["gold_fact_cancelled_orders"] == 8661
    assert fin["reconciled_within_tolerance"] is True
    assert exp["gold_experiment_users"] == 42000
    assert exp["user_week_rows"] == 336000


def test_deterministic_surrogate_keys_and_dimensions(tmp_path: Path):
    ws = _create_synthetic_silver(tmp_path)
    run_gold_pipeline(project_root=ws)
    g = ws / "data" / "gold"

    dim_city = pd.read_parquet(g / "dimensions" / "DimCity.parquet")
    dim_date = pd.read_parquet(g / "dimensions" / "DimDate.parquet")
    dim_time = pd.read_parquet(g / "dimensions" / "DimTime.parquet")
    dim_cust = pd.read_parquet(g / "dimensions" / "DimCustomer.parquet")
    dim_store = pd.read_parquet(g / "dimensions" / "DimStore.parquet")
    dim_rider = pd.read_parquet(g / "dimensions" / "DimRider.parquet")
    dim_exp = pd.read_parquet(g / "dimensions" / "DimExperimentGroup.parquet")

    assert list(dim_city["city"]) == ["Bengaluru"]
    assert dim_cust["customer_key"].is_unique and dim_cust["customer_id"].is_unique
    assert dim_store["store_key"].is_unique and dim_store["store_id"].is_unique
    assert dim_rider["rider_key"].is_unique and dim_rider["rider_id"].is_unique
    assert set(dim_exp["experiment_group"]) == {"free_delivery", "control"}

    # Date key & Time key exactness
    assert (dim_date["date_key"] == pd.to_datetime(dim_date["date"]).dt.strftime("%Y%m%d").astype("int64")).all()
    assert list(dim_time["hour"]) == list(range(24))
    assert bool(dim_time.loc[dim_time["hour"] == 3, "is_night"].iloc[0]) is True
    assert bool(dim_time.loc[dim_time["hour"] == 4, "is_night"].iloc[0]) is False


def test_partial_week_and_zero_order_store_night_preservation(tmp_path: Path):
    ws = _create_synthetic_silver(tmp_path)
    # Add an order on 2026-10-02 (5 days into W9 -> partial week in synthetic 5-day window)
    # and verify FactStoreNightCosts preserves nights with 0 orders
    run_gold_pipeline(project_root=ws)
    g = ws / "data" / "gold"

    feuw = pd.read_parquet(g / "facts" / "FactExperimentUserWeek.parquet")
    assert "is_complete_week" in feuw.columns
    # Synthetic data ends 2026-09-30 (3 days in W9 -> is_complete_week == False)
    assert bool((feuw["is_complete_week"] == False).all())

    fsnc = pd.read_parquet(g / "facts" / "FactStoreNightCosts.parquet")
    # S1 had no orders on 2026-09-30, yet 2026-09-30 store-night is preserved
    assert (fsnc["date_key"] == 20260930).sum() == 1


def test_lineage_and_parquet_roundtrip_and_no_fixed_cost_in_orders(tmp_path: Path):
    ws = _create_synthetic_silver(tmp_path)
    run_gold_pipeline(project_root=ws)
    fo = pd.read_parquet(ws / "data" / "gold" / "facts" / "FactOrders.parquet")

    for col in ("_source_file", "_ingestion_timestamp_utc", "_source_file_hash", "_ingestion_batch_id", "_bronze_row_number"):
        assert col in fo.columns
        assert fo[col].notna().all()

    assert "fixed_store_night_cost" not in fo.columns
    assert "Asia/Kolkata" in str(fo["created_at_ist"].dtype)


def test_missing_rider_cost_hour_fails_cleanly(tmp_path: Path):
    ws = _create_synthetic_silver(tmp_path)
    rc_path = ws / "data" / "silver" / "cost_rider_by_hour" / "cost_rider_by_hour.parquet"
    rc = pd.read_parquet(rc_path)
    # Drop hour 3 (used by O_NIGHT at 03:59)
    _wp(rc[rc["hour"] != 3].reset_index(drop=True), rc_path)
    res = run_gold_pipeline(project_root=ws)
    assert res["exit_code"] == 1
