"""
Independent refund transaction forensic audit.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck


def audit_refunds(
    bronze_orders: pd.DataFrame,
    silver_orders: pd.DataFrame,
    silver_refunds: pd.DataFrame,
    ri_quarantine: pd.DataFrame,
) -> Tuple[Dict[str, Any], List[AuditCheck]]:
    """Verify refund uniqueness, linkage, amounts, and cross-transaction consistency."""
    bronze_refunds = bronze_orders[bronze_orders["status"] == "REFUNDED"]
    bronze_refund_rows = int(len(bronze_refunds))
    bronze_unique_refund_ids = int(bronze_refunds["order_id"].nunique())

    clean_count = int(len(silver_refunds))
    clean_unique_ids = int(silver_refunds["refund_id"].nunique())
    dup_refund_ids = clean_count - clean_unique_ids
    all_status_refunded = bool((silver_refunds["status"] == "REFUNDED").all()) if not silver_refunds.empty else True
    all_neg_gmv = bool((silver_refunds["gmv"] < 0).all()) if not silver_refunds.empty else True
    amt_mismatch = int((silver_refunds["refund_amount"] != silver_refunds["gmv"].abs()).sum()) if not silver_refunds.empty else 0

    base_ids = set(silver_orders["order_id"].astype(str))
    unlinked_in_clean = int((~silver_refunds["original_order_id"].astype(str).isin(base_ids)).sum())

    orphan_quarantined = 0
    if not ri_quarantine.empty and "_exception_classification" in ri_quarantine.columns:
        orphan_quarantined = int((ri_quarantine["_exception_classification"] == "ORPHAN_REFUND").sum())

    # Cross-transaction checks against base orders
    merged = silver_refunds.merge(
        silver_orders[["order_id", "customer_id", "store_id", "city", "created_at_ist", "gmv"]],
        left_on="original_order_id",
        right_on="order_id",
        how="left",
        suffixes=("_ref", "_base"),
    )
    cust_mismatch = int((merged["customer_id_ref"] != merged["customer_id_base"]).sum())
    store_mismatch = int((merged["store_id_ref"] != merged["store_id_base"]).sum())
    city_mismatch = int((merged["city_ref"] != merged["city_base"]).sum())
    earlier_ts = int((merged["refunded_at_ist"] < merged["created_at_ist"]).sum())
    partial_refunds = int((merged["refund_amount"] < merged["gmv_base"]).sum())
    full_refunds = int((merged["refund_amount"] == merged["gmv_base"]).sum())
    exceeds_base_gmv = int((merged["refund_amount"] > merged["gmv_base"]).sum())

    multi_refund_orders = int((silver_refunds.groupby("original_order_id").size() > 1).sum()) if not silver_refunds.empty else 0

    critical_issues = (
        dup_refund_ids
        + (0 if all_status_refunded else 1)
        + (0 if all_neg_gmv else 1)
        + amt_mismatch
        + unlinked_in_clean
    )
    cross_issues = cust_mismatch + store_mismatch + city_mismatch + earlier_ts + exceeds_base_gmv

    checks = [
        AuditCheck(
            check_id="REF-001",
            category="Refunds",
            description="Clean Silver refunds are unique, negative GMV, linked to base orders, with refund_amount == abs(gmv)",
            severity="CRITICAL",
            status="PASS" if critical_issues == 0 else "FAIL",
            actual_value=f"clean={clean_count}, unlinked={unlinked_in_clean}, amt_mm={amt_mismatch}, orphans_q={orphan_quarantined}",
            expected_condition="0 duplicate IDs, 0 unlinked refunds in clean table, 0 amount mismatches",
            discrepancy_count=critical_issues,
            evidence="silver.refunds vs silver.orders",
            recommended_action="None" if critical_issues == 0 else "Fix refund linkage or amount calculation",
        ),
        AuditCheck(
            check_id="REF-002",
            category="Refunds",
            description="Refunds match base order customer/store/city, occur at or after order timestamp, and do not exceed base GMV",
            severity="HIGH",
            status="PASS" if cross_issues == 0 else "WARNING",
            actual_value=f"cust_mm={cust_mismatch}, store_mm={store_mismatch}, city_mm={city_mismatch}, earlier_ts={earlier_ts}, exceeds_gmv={exceeds_base_gmv}",
            expected_condition="0 cross-transaction mismatches or temporal inversions",
            discrepancy_count=cross_issues,
            evidence="silver.refunds joined to silver.orders on original_order_id",
            recommended_action="None" if cross_issues == 0 else "Investigate cross-transaction refund discrepancies",
        ),
    ]

    summary = {
        "bronze_refund_rows": bronze_refund_rows,
        "bronze_unique_refund_ids": bronze_unique_refund_ids,
        "silver_clean_refunds": clean_count,
        "silver_unique_refund_ids": clean_unique_ids,
        "orphan_refunds_quarantined": orphan_quarantined,
        "unlinked_in_clean_table": unlinked_in_clean,
        "amount_mismatches": amt_mismatch,
        "multi_refund_base_orders": multi_refund_orders,
        "total_negative_gmv": round(float(silver_refunds["gmv"].sum()), 2),
        "total_positive_refund_amount": round(float(silver_refunds["refund_amount"].sum()), 2),
        "cross_transaction": {
            "customer_mismatch": cust_mismatch,
            "store_mismatch": store_mismatch,
            "city_mismatch": city_mismatch,
            "refund_earlier_than_order": earlier_ts,
            "full_refunds": full_refunds,
            "partial_refunds": partial_refunds,
            "exceeds_base_gmv": exceeds_base_gmv,
        },
    }
    return summary, checks
