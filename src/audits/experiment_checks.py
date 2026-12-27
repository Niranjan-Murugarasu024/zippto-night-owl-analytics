"""
Experiment-assignment integrity and statistical-readiness audit.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck


APPROVED_GROUPS = {"free_delivery", "control"}


def audit_experiment_readiness(
    silver_dfs: Dict[str, pd.DataFrame],
) -> Tuple[Dict[str, Any], List[AuditCheck]]:
    """Verify experiment assignment integrity and statistical readiness (no causal/lift math)."""
    exp_df = silver_dfs["experiment_assignment"]
    cust_df = silver_dfs["customers"]
    ord_df = silver_dfs["orders"]

    total_assigned = int(len(exp_df))
    unique_assigned = int(exp_df["customer_id"].nunique())
    bad_groups = int((~exp_df["experiment_group"].isin(APPROVED_GROUPS)).sum())
    group_counts = {str(k): int(v) for k, v in exp_df["experiment_group"].value_counts().items()}

    cust_ids = set(cust_df["customer_id"].astype(str))
    exp_ids = set(exp_df["customer_id"].astype(str))
    missing_in_cust = len(exp_ids - cust_ids)
    cust_not_in_exp = len(cust_ids - exp_ids)

    # Production eligible orders
    prod_orders = ord_df[ord_df["is_analytics_eligible"]].copy()
    prod_with_exp = prod_orders.merge(
        exp_df[["customer_id", "experiment_group", "assigned_at_ist"]],
        on="customer_id",
        how="left",
    )
    unassigned_prod_orders = int(prod_with_exp["experiment_group"].isna().sum())

    # Pre vs post assignment and Night (00:00-04:00 IST) vs Day descriptive counts
    pre_assign = int((prod_with_exp["created_at_ist"] < prod_with_exp["assigned_at_ist"]).sum())
    post_assign = int((prod_with_exp["created_at_ist"] >= prod_with_exp["assigned_at_ist"]).sum())

    hours_ist = prod_with_exp["created_at_ist"].dt.hour
    night_orders = int(((hours_ist >= 0) & (hours_ist < 4)).sum())
    day_orders = int(len(prod_with_exp)) - night_orders

    post_cust_ids = set(
        prod_with_exp.loc[prod_with_exp["created_at_ist"] >= prod_with_exp["assigned_at_ist"], "customer_id"].astype(str)
    )
    zero_post_order_users = len(exp_ids - post_cust_ids)
    all_ord_cust_ids = set(prod_orders["customer_id"].astype(str))
    zero_any_order_users = len(exp_ids - all_ord_cust_ids)

    # City-by-group descriptive distribution
    exp_city = exp_df.merge(cust_df[["customer_id", "city"]], on="customer_id", how="left")
    city_by_group = (
        exp_city.groupby(["city", "experiment_group"])
        .size()
        .unstack(fill_value=0)
        .to_dict(orient="index")
    )

    issues = (total_assigned - unique_assigned) + bad_groups + missing_in_cust + cust_not_in_exp + unassigned_prod_orders

    checks = [
        AuditCheck(
            check_id="EXP-001",
            category="Experiment Readiness",
            description="Experiment assignment covers 100% of customers uniquely with valid groups and zero-order users retained",
            severity="CRITICAL",
            status="PASS" if issues == 0 else "FAIL",
            actual_value=f"assigned={total_assigned}, unique={unique_assigned}, bad_groups={bad_groups}, unassigned_prod_orders={unassigned_prod_orders}",
            expected_condition="1:1 customer coverage, approved groups only, 0 unassigned production orders",
            discrepancy_count=issues,
            evidence="silver.experiment_assignment vs silver.customers & silver.orders",
            recommended_action="None" if issues == 0 else "Resolve assignment coverage or group anomalies",
        )
    ]

    summary = {
        "total_assigned_users": total_assigned,
        "unique_assigned_users": unique_assigned,
        "group_counts": group_counts,
        "missing_in_customers": missing_in_cust,
        "customers_not_in_experiment": cust_not_in_exp,
        "unassigned_production_orders": unassigned_prod_orders,
        "pre_assignment_orders": pre_assign,
        "post_assignment_orders": post_assign,
        "night_orders_00_04_ist": night_orders,
        "day_orders_04_24_ist": day_orders,
        "zero_any_order_users": zero_any_order_users,
        "zero_post_assignment_order_users": zero_post_order_users,
        "city_by_group": city_by_group,
    }
    return summary, checks
