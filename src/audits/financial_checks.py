"""
Financial-field and cost-table integrity audit.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck


def audit_financials(
    bronze_dfs: Dict[str, pd.DataFrame],
    silver_dfs: Dict[str, pd.DataFrame],
) -> Tuple[Dict[str, Any], List[AuditCheck]]:
    """Verify GMV, discount, delivery_fee, refund_amount, and cost tables."""
    ord_df = silver_dfs["orders"]
    ref_df = silver_dfs["refunds"]
    rc_df = silver_dfs["cost_rider_by_hour"]
    cs_df = silver_dfs["cost_sheet"]

    neg_base_gmv = int((ord_df["gmv"] <= 0).sum())
    neg_discount = int((ord_df["discount"] < 0).sum())
    neg_deliv_fee = int((ord_df["delivery_fee"] < 0).sum())
    non_neg_ref_gmv = int((ref_df["gmv"] >= 0).sum()) if not ref_df.empty else 0

    hours_ok = sorted(rc_df["hour"].tolist()) == list(range(24))
    rc_neg = int((rc_df["rider_cost_per_order"] < 0).sum())

    # Compare cost_sheet Bronze vs Silver
    b_cs = bronze_dfs["cost_sheet"]
    cs_changed = any(
        str(cs_df[c].iloc[0]) != str(b_cs[c].iloc[0])
        for c in ("gross_margin_on_goods", "packaging_cost_per_order", "night_store_cost_per_store_per_night_inr", "notes")
    )

    fin_issues = neg_base_gmv + neg_discount + neg_deliv_fee + non_neg_ref_gmv
    cost_issues = (0 if hours_ok else 1) + rc_neg + (1 if cs_changed else 0)

    checks = [
        AuditCheck(
            check_id="FIN-001",
            category="Financial Integrity",
            description="Base orders have positive GMV and non-negative discount/delivery_fee; refunds have negative GMV",
            severity="CRITICAL",
            status="PASS" if fin_issues == 0 else "FAIL",
            actual_value=f"neg_base_gmv={neg_base_gmv}, neg_disc={neg_discount}, neg_fee={neg_deliv_fee}, nonneg_ref_gmv={non_neg_ref_gmv}",
            expected_condition="All 4 anomaly counts == 0",
            discrepancy_count=fin_issues,
            evidence="silver.orders & silver.refunds [gmv, discount, delivery_fee]",
            recommended_action="None" if fin_issues == 0 else "Investigate unexpected financial signs",
        ),
        AuditCheck(
            check_id="FIN-002",
            category="Financial Integrity",
            description="Hourly rider cost covers hours 0..23 non-negatively and cost_sheet matches Bronze verbatim",
            severity="HIGH",
            status="PASS" if cost_issues == 0 else "FAIL",
            actual_value=f"hours_ok={hours_ok}, rc_neg={rc_neg}, cs_changed={cs_changed}",
            expected_condition="hours_ok=True, rc_neg=0, cs_changed=False",
            discrepancy_count=cost_issues,
            evidence="silver.cost_rider_by_hour & silver.cost_sheet",
            recommended_action="None" if cost_issues == 0 else "Verify cost table integrity against Bronze",
        ),
    ]

    summary = {
        "orders_gmv_sum": round(float(ord_df["gmv"].sum()), 2),
        "orders_discount_sum": round(float(ord_df["discount"].sum()), 2),
        "orders_delivery_fee_sum": round(float(ord_df["delivery_fee"].sum()), 2),
        "refunds_gmv_sum": round(float(ref_df["gmv"].sum()), 2),
        "refunds_amount_sum": round(float(ref_df["refund_amount"].sum()), 2),
        "neg_base_gmv": neg_base_gmv,
        "neg_discount": neg_discount,
        "neg_deliv_fee": neg_deliv_fee,
        "non_neg_ref_gmv": non_neg_ref_gmv,
        "rider_cost_hours_complete": hours_ok,
        "cost_sheet_values": {
            "gross_margin_on_goods": float(cs_df["gross_margin_on_goods"].iloc[0]),
            "packaging_cost_per_order": float(cs_df["packaging_cost_per_order"].iloc[0]),
            "night_store_cost_per_store_per_night_inr": float(cs_df["night_store_cost_per_store_per_night_inr"].iloc[0]),
        },
    }
    return summary, checks
