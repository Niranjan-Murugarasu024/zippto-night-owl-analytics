"""
Independent primary-key, foreign-key, order-transaction, and dimension audit.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck


def audit_integrity(
    silver_dfs: Dict[str, pd.DataFrame],
    quarantine_dfs: Dict[str, pd.DataFrame],
) -> Tuple[Dict[str, Any], List[AuditCheck]]:
    """Independently verify PKs, FKs, base-order status/test rules, and dimensions."""
    ord_df = silver_dfs["orders"]
    ref_df = silver_dfs["refunds"]
    cust_df = silver_dfs["customers"]
    store_df = silver_dfs["stores"]
    rider_df = silver_dfs["riders"]
    exp_df = silver_dfs["experiment_assignment"]

    pk_checks = {}
    pk_failures = 0
    for tname, col in [
        ("orders", "order_id"),
        ("refunds", "refund_id"),
        ("customers", "customer_id"),
        ("stores", "store_id"),
        ("riders", "rider_id"),
        ("experiment_assignment", "customer_id"),
    ]:
        df = silver_dfs[tname]
        nulls = int(df[col].isna().sum())
        uniq = int(df[col].nunique(dropna=True))
        dups = int(len(df)) - uniq
        ok = (nulls == 0) and (dups == 0)
        if not ok:
            pk_failures += 1
        pk_checks[f"{tname}.{col}"] = {
            "rows": int(len(df)),
            "unique": uniq,
            "duplicates": dups,
            "nulls": nulls,
            "ok": ok,
        }

    cust_ids = set(cust_df["customer_id"].astype(str))
    store_ids = set(store_df["store_id"].astype(str))
    rider_ids = set(rider_df["rider_id"].astype(str))
    base_ids = set(ord_df["order_id"].astype(str))

    ord_cust_miss = ~ord_df["customer_id"].astype(str).isin(cust_ids)
    ord_cust_test_exc = int((ord_cust_miss & (ord_df["is_test"] == True)).sum())
    ord_cust_prod_exc = int((ord_cust_miss & (ord_df["is_test"] == False)).sum())
    ord_store_exc = int((~ord_df["store_id"].astype(str).isin(store_ids)).sum())
    ord_rider_exc = int((~ord_df["rider_id"].astype(str).isin(rider_ids)).sum())
    ref_base_exc = int((~ref_df["original_order_id"].astype(str).isin(base_ids)).sum())
    exp_cust_exc = int((~exp_df["customer_id"].astype(str).isin(cust_ids)).sum())

    prod_fk_failures = ord_cust_prod_exc + ord_store_exc + ord_rider_exc + ref_base_exc + exp_cust_exc

    # Order status & test eligibility checks
    status_counts = {str(k): int(v) for k, v in ord_df["status"].value_counts(dropna=False).items()}
    refund_in_orders = int((ord_df["status"] == "REFUNDED").sum())
    bad_elig = int((ord_df["is_analytics_eligible"] != ~ord_df["is_test"]).sum())
    test_count = int((ord_df["is_test"] == True).sum())

    # Store night_enabled summary
    night_stores = int((store_df["night_enabled"] == True).sum())
    stores_by_city = {str(k): int(v) for k, v in store_df["city"].value_counts().items()}
    riders_by_city = {str(k): int(v) for k, v in rider_df["city"].value_counts().items()}

    checks = [
        AuditCheck(
            check_id="INT-001",
            category="Referential Integrity",
            description="All 6 Silver primary keys are non-null and 100% unique",
            severity="CRITICAL",
            status="PASS" if pk_failures == 0 else "FAIL",
            actual_value=f"{6 - pk_failures}/6 PKs valid",
            expected_condition="6/6 PKs non-null and unique",
            discrepancy_count=pk_failures,
            evidence="Silver tables PK inspection",
            recommended_action="None" if pk_failures == 0 else "Resolve duplicate/null primary keys",
        ),
        AuditCheck(
            check_id="INT-002",
            category="Referential Integrity",
            description="Zero unexplained production foreign-key violations across orders, refunds, and experiment assignments",
            severity="CRITICAL",
            status="PASS" if prod_fk_failures == 0 else "FAIL",
            actual_value=f"prod_fk_failures={prod_fk_failures}, expected_test_cust_exc={ord_cust_test_exc}",
            expected_condition="0 unexplained production FK violations",
            discrepancy_count=prod_fk_failures,
            evidence="orders->customers/stores/riders, refunds->orders, experiment->customers",
            recommended_action="None" if prod_fk_failures == 0 else "Investigate unmatched production foreign keys",
        ),
        AuditCheck(
            check_id="INT-003",
            category="Order Integrity",
            description="Base orders exclude REFUNDED status and flag test records with is_analytics_eligible == ~is_test",
            severity="HIGH",
            status="PASS" if (refund_in_orders == 0 and bad_elig == 0) else "FAIL",
            actual_value=f"refund_in_orders={refund_in_orders}, bad_elig={bad_elig}, test_rows={test_count}",
            expected_condition="refund_in_orders=0 and bad_elig=0",
            discrepancy_count=refund_in_orders + bad_elig,
            evidence="silver.orders[status, is_test, is_analytics_eligible]",
            recommended_action="None" if (refund_in_orders == 0 and bad_elig == 0) else "Fix status separation or eligibility flag",
        ),
    ]

    summary = {
        "primary_keys": pk_checks,
        "foreign_keys": {
            "orders_to_customers_matched": int((~ord_cust_miss).sum()),
            "orders_to_customers_expected_test_exceptions": ord_cust_test_exc,
            "orders_to_customers_prod_unmatched": ord_cust_prod_exc,
            "orders_to_stores_unmatched": ord_store_exc,
            "orders_to_riders_unmatched": ord_rider_exc,
            "refunds_to_base_orders_unmatched": ref_base_exc,
            "experiment_to_customers_unmatched": exp_cust_exc,
        },
        "orders_status_counts": status_counts,
        "orders_test_count": test_count,
        "stores_night_enabled_count": night_stores,
        "stores_by_city": stores_by_city,
        "riders_by_city": riders_by_city,
        "quarantine_counts": {k: int(len(v)) for k, v in quarantine_dfs.items()},
    }
    return summary, checks
