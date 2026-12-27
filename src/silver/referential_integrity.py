"""
Primary-key and referential-integrity validation for Stage 2 Silver.

Distinguishes expected synthetic test-order customer exceptions from genuine
production referential-integrity failures, quarantines unexplained exceptions,
and produces a structured referential-integrity audit.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd


def validate_referential_integrity(
    base_orders: pd.DataFrame,
    refunds: pd.DataFrame,
    customers: pd.DataFrame,
    stores: pd.DataFrame,
    riders: pd.DataFrame,
    experiment_assignment: pd.DataFrame,
    orphan_refunds: pd.DataFrame | None = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Validate all primary keys and foreign-key relationships across Silver tables.

    Returns (quarantine_exceptions_df, audit_dict).
    """
    cust_ids = set(customers["customer_id"].astype(str))
    store_ids = set(stores["store_id"].astype(str))
    rider_ids = set(riders["rider_id"].astype(str))
    base_order_ids = set(base_orders["order_id"].astype(str))

    pk_checks = {
        "base_orders.order_id": {
            "total_rows": int(len(base_orders)),
            "unique_keys": int(base_orders["order_id"].nunique()),
            "is_unique": bool(base_orders["order_id"].nunique() == len(base_orders)),
        },
        "refunds.refund_id": {
            "total_rows": int(len(refunds)),
            "unique_keys": int(refunds["refund_id"].nunique()),
            "is_unique": bool(refunds["refund_id"].nunique() == len(refunds)),
        },
        "customers.customer_id": {
            "total_rows": int(len(customers)),
            "unique_keys": int(customers["customer_id"].nunique()),
            "is_unique": bool(customers["customer_id"].nunique() == len(customers)),
        },
        "stores.store_id": {
            "total_rows": int(len(stores)),
            "unique_keys": int(stores["store_id"].nunique()),
            "is_unique": bool(stores["store_id"].nunique() == len(stores)),
        },
        "riders.rider_id": {
            "total_rows": int(len(riders)),
            "unique_keys": int(riders["rider_id"].nunique()),
            "is_unique": bool(riders["rider_id"].nunique() == len(riders)),
        },
        "experiment_assignment.customer_id": {
            "total_rows": int(len(experiment_assignment)),
            "unique_keys": int(experiment_assignment["customer_id"].nunique()),
            "is_unique": bool(experiment_assignment["customer_id"].nunique() == len(experiment_assignment)),
        },
    }

    exception_frames: List[pd.DataFrame] = []

    # 1. Orders -> Customers (separate test expected exceptions vs production orphans)
    ord_cust_missing = ~base_orders["customer_id"].astype(str).isin(cust_ids)
    ord_cust_test_exc = ord_cust_missing & (base_orders["is_test"] == True)
    ord_cust_prod_exc = ord_cust_missing & (base_orders["is_test"] == False)
    if ord_cust_prod_exc.any():
        ex = base_orders.loc[ord_cust_prod_exc, ["order_id", "customer_id", "_bronze_row_number"]].copy()
        ex["relationship"] = "orders->customers"
        ex["_quarantine_reason"] = "UNMATCHED_PRODUCTION_CUSTOMER_ID"
        exception_frames.append(ex)

    # 2. Orders -> Stores
    ord_store_missing = ~base_orders["store_id"].astype(str).isin(store_ids)
    if ord_store_missing.any():
        ex = base_orders.loc[ord_store_missing, ["order_id", "store_id", "_bronze_row_number"]].copy()
        ex["relationship"] = "orders->stores"
        ex["_quarantine_reason"] = "UNMATCHED_STORE_ID"
        exception_frames.append(ex)

    # 3. Orders -> Riders
    ord_rider_missing = ~base_orders["rider_id"].astype(str).isin(rider_ids)
    if ord_rider_missing.any():
        ex = base_orders.loc[ord_rider_missing, ["order_id", "rider_id", "_bronze_row_number"]].copy()
        ex["relationship"] = "orders->riders"
        ex["_quarantine_reason"] = "UNMATCHED_RIDER_ID"
        exception_frames.append(ex)

    # 4. Refunds -> Base Orders (use pre-isolated orphan_refunds if provided)
    if orphan_refunds is not None and not orphan_refunds.empty:
        exception_frames.append(orphan_refunds.copy())
        orphan_ref_count = int(len(orphan_refunds))
    else:
        ref_ord_missing = ~refunds["original_order_id"].astype(str).isin(base_order_ids)
        orphan_ref_count = int(ref_ord_missing.sum())
        if ref_ord_missing.any():
            ex = refunds.loc[ref_ord_missing].copy()
            ex["relationship"] = "refunds->base_orders"
            ex["_exception_classification"] = "ORPHAN_REFUND"
            ex["_quarantine_reason"] = "ORPHAN_REFUND_NO_BASE_ORDER"
            exception_frames.append(ex)

    # 5. Experiment Assignment -> Customers
    exp_cust_missing = ~experiment_assignment["customer_id"].astype(str).isin(cust_ids)
    if exp_cust_missing.any():
        ex = experiment_assignment.loc[exp_cust_missing, ["customer_id", "_bronze_row_number"]].copy()
        ex["relationship"] = "experiment_assignment->customers"
        ex["_quarantine_reason"] = "UNMATCHED_EXPERIMENT_CUSTOMER_ID"
        exception_frames.append(ex)

    if exception_frames:
        quarantine_df = pd.concat(exception_frames, ignore_index=True)
    else:
        quarantine_df = pd.DataFrame(
            columns=["relationship", "_quarantine_reason", "_bronze_row_number"]
        )

    fk_checks = {
        "orders_to_customers": {
            "total_checked": int(len(base_orders)),
            "matched": int((~ord_cust_missing).sum()),
            "expected_test_exceptions": int(ord_cust_test_exc.sum()),
            "quarantined_unmatched": int(ord_cust_prod_exc.sum()),
        },
        "orders_to_stores": {
            "total_checked": int(len(base_orders)),
            "matched": int((~ord_store_missing).sum()),
            "expected_test_exceptions": 0,
            "quarantined_unmatched": int(ord_store_missing.sum()),
        },
        "orders_to_riders": {
            "total_checked": int(len(base_orders)),
            "matched": int((~ord_rider_missing).sum()),
            "expected_test_exceptions": 0,
            "quarantined_unmatched": int(ord_rider_missing.sum()),
        },
        "refunds_to_base_orders": {
            "total_checked": int(len(refunds)) + orphan_ref_count,
            "matched": int(len(refunds)),
            "expected_test_exceptions": 0,
            "quarantined_unmatched": orphan_ref_count,
        },
        "experiment_assignment_to_customers": {
            "total_checked": int(len(experiment_assignment)),
            "matched": int((~exp_cust_missing).sum()),
            "expected_test_exceptions": 0,
            "quarantined_unmatched": int(exp_cust_missing.sum()),
        },
    }

    audit = {
        "primary_key_checks": pk_checks,
        "foreign_key_checks": fk_checks,
        "total_quarantined_fk_exceptions": int(len(quarantine_df)),
    }

    return quarantine_df, audit
