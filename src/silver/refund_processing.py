"""
Refund transaction separation and linkage auditing for Stage 2 Silver.

Separates `status == 'REFUNDED'` records from base orders, retains only
validated linked refunds in the clean Silver refund table, and isolates orphan
refunds with full lineage and financial values for quarantine.
"""

from typing import Any, Dict, Tuple
import pandas as pd


def process_refunds(
    resolved_df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """
    Separate base orders from refund transactions and isolate orphan refunds.

    Returns:
        (base_orders_df, linked_refunds_df, orphan_refunds_df, linkage_audit_df, refund_summary)
    """
    is_refund = resolved_df["status"] == "REFUNDED"
    base_orders_df = resolved_df.loc[~is_refund].copy().reset_index(drop=True)
    refunds_raw = resolved_df.loc[is_refund].copy().reset_index(drop=True)

    # Derive refund_id and original_order_id safely
    refunds_all = refunds_raw.rename(
        columns={
            "order_id": "refund_id",
            "created_at_ist": "refunded_at_ist",
        }
    )
    has_r_suffix = refunds_all["refund_id"].astype(str).str.endswith("-R")
    refunds_all["original_order_id"] = refunds_all["refund_id"].astype(str)
    refunds_all.loc[has_r_suffix, "original_order_id"] = (
        refunds_all.loc[has_r_suffix, "refund_id"].astype(str).str.slice(0, -2)
    )
    refunds_all["original_order_id"] = refunds_all["original_order_id"].astype("string")
    refunds_all["refund_amount"] = refunds_all["gmv"].abs().astype("float64")

    # Linkage validation against base orders
    base_order_ids = set(base_orders_df["order_id"].astype(str))
    refunds_all["is_linked_to_base_order"] = (
        refunds_all["original_order_id"].astype(str).isin(base_order_ids)
    )

    linked_mask = refunds_all["is_linked_to_base_order"]
    linked_refunds_df = refunds_all.loc[linked_mask].copy().reset_index(drop=True)

    orphan_refunds_df = refunds_all.loc[~linked_mask].copy().reset_index(drop=True)
    if not orphan_refunds_df.empty:
        orphan_refunds_df["relationship"] = "refunds->base_orders"
        orphan_refunds_df["_exception_classification"] = "ORPHAN_REFUND"
        orphan_refunds_df["_quarantine_reason"] = "ORPHAN_REFUND_NO_BASE_ORDER"

    # Cardinality per original_order_id (across linked refunds)
    cardinality = linked_refunds_df.groupby("original_order_id").size() if not linked_refunds_df.empty else pd.Series(dtype=int)
    multiple_refund_orders = int((cardinality > 1).sum())
    orphan_count = int(len(orphan_refunds_df))
    linked_count = int(len(linked_refunds_df))

    # Audit table covering every refund transaction (linked + quarantined orphan)
    linkage_audit_df = refunds_all[
        [
            "refund_id",
            "original_order_id",
            "status",
            "gmv",
            "refund_amount",
            "is_test",
            "is_linked_to_base_order",
            "_bronze_row_number",
        ]
    ].copy()
    linkage_audit_df["linkage_status"] = linkage_audit_df["is_linked_to_base_order"].map(
        {True: "VALID_LINKED_REFUND", False: "QUARANTINED_ORPHAN_REFUND"}
    )

    refund_summary = {
        "total_refund_transactions": int(len(refunds_all)),
        "refund_ids_with_R_suffix": int(has_r_suffix.sum()),
        "refund_ids_without_R_suffix": int((~has_r_suffix).sum()),
        "linked_refund_count": linked_count,
        "orphan_refund_count": orphan_count,
        "quarantined_orphan_refunds": orphan_count,
        "unique_refund_ids": int(refunds_all["refund_id"].nunique()),
        "base_orders_with_multiple_refunds": multiple_refund_orders,
        "non_negative_gmv_refunds": int((refunds_all["gmv"] >= 0).sum()),
        "test_refund_transactions": int((refunds_all["is_test"] == True).sum()),
        "non_test_refund_transactions": int((refunds_all["is_test"] == False).sum()),
    }

    return base_orders_df, linked_refunds_df, orphan_refunds_df, linkage_audit_df, refund_summary
