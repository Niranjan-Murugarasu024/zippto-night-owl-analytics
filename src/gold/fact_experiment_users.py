"""
FactExperimentUsers builder — grain: 1 row per assigned customer (retaining zero-order users).
"""

from typing import Dict
import pandas as pd

from src.gold.surrogate_keys import assign_surrogate_key


def build_fact_experiment_users(
    silver_exp: pd.DataFrame,
    silver_customers: pd.DataFrame,
    fact_orders: pd.DataFrame,
    key_maps: Dict[str, Dict[str, int]],
) -> pd.DataFrame:
    """Build user-level experiment fact starting from full 42,000-user assignment denominator."""
    users = silver_exp[["customer_id", "experiment_group", "assigned_at_ist"]].copy()
    users["customer_key"] = assign_surrogate_key(users["customer_id"], key_maps["customer"])
    users["experiment_group_key"] = assign_surrogate_key(users["experiment_group"], key_maps["experiment_group"])

    cust_attrs = silver_customers[["customer_id", "city", "signup_date"]].copy()
    cust_attrs["city_key"] = assign_surrogate_key(cust_attrs["city"], key_maps["city"])
    users = users.merge(cust_attrs[["customer_id", "city_key", "signup_date"]], on="customer_id", how="left")

    # Join assigned_at_ist onto FactOrders to strictly separate pre vs post assignment
    ord_exp = fact_orders.merge(
        users[["customer_id", "assigned_at_ist"]],
        on="customer_id",
        how="inner",
    )

    pre = ord_exp.loc[ord_exp["created_at_ist"] < ord_exp["assigned_at_ist"]]
    post = ord_exp.loc[ord_exp["created_at_ist"] >= ord_exp["assigned_at_ist"]]

    pre_agg = (
        pre.groupby("customer_id", as_index=False)
        .agg(
            pre_assignment_orders=("order_id", "count"),
            pre_assignment_night_orders=("is_night_order", "sum"),
            pre_assignment_gmv=("gmv", "sum"),
        )
    )
    pre_agg["pre_assignment_day_orders"] = (
        pre_agg["pre_assignment_orders"] - pre_agg["pre_assignment_night_orders"]
    )

    post_night = post.loc[post["is_night_order"]]
    post_all_agg = (
        post.groupby("customer_id", as_index=False)
        .agg(
            post_assignment_total_orders=("order_id", "count"),
            post_assignment_night_orders=("is_night_order", "sum"),
            post_assignment_total_gmv=("gmv", "sum"),
            post_assignment_total_refunds=("refund_amount", "sum"),
            post_assignment_total_net_revenue=("net_revenue", "sum"),
            post_assignment_total_variable_cm=("variable_contribution_margin", "sum"),
        )
    )
    post_all_agg["post_assignment_day_orders"] = (
        post_all_agg["post_assignment_total_orders"] - post_all_agg["post_assignment_night_orders"]
    )

    post_night_agg = (
        post_night.groupby("customer_id", as_index=False)
        .agg(
            post_assignment_night_gmv=("gmv", "sum"),
            post_assignment_night_net_revenue=("net_revenue", "sum"),
            post_assignment_night_variable_cm=("variable_contribution_margin", "sum"),
        )
    )

    out = (
        users.merge(pre_agg, on="customer_id", how="left")
        .merge(post_all_agg, on="customer_id", how="left")
        .merge(post_night_agg, on="customer_id", how="left")
    )

    int_cols = [
        "pre_assignment_orders",
        "pre_assignment_night_orders",
        "pre_assignment_day_orders",
        "post_assignment_total_orders",
        "post_assignment_night_orders",
        "post_assignment_day_orders",
    ]
    float_cols = [
        "pre_assignment_gmv",
        "post_assignment_total_gmv",
        "post_assignment_night_gmv",
        "post_assignment_total_refunds",
        "post_assignment_total_net_revenue",
        "post_assignment_night_net_revenue",
        "post_assignment_total_variable_cm",
        "post_assignment_night_variable_cm",
    ]
    for c in int_cols:
        out[c] = out[c].fillna(0).astype("int64")
    for c in float_cols:
        out[c] = out[c].fillna(0.0).astype("float64")

    out["pre_assignment_customer_activity"] = (out["pre_assignment_orders"] > 0).astype(bool)
    out["night_customer_converted"] = (out["post_assignment_night_orders"] > 0).astype(bool)
    out["overall_customer_converted"] = (out["post_assignment_total_orders"] > 0).astype(bool)
    out["has_any_post_assignment_order"] = out["overall_customer_converted"]

    cols = [
        "customer_id", "customer_key", "experiment_group_key", "experiment_group",
        "city_key", "assigned_at_ist", "signup_date",
        "pre_assignment_orders", "pre_assignment_night_orders", "pre_assignment_day_orders",
        "pre_assignment_gmv", "pre_assignment_customer_activity",
        "post_assignment_total_orders", "post_assignment_night_orders", "post_assignment_day_orders",
        "post_assignment_total_gmv", "post_assignment_night_gmv", "post_assignment_total_refunds",
        "post_assignment_total_net_revenue", "post_assignment_night_net_revenue",
        "post_assignment_total_variable_cm", "post_assignment_night_variable_cm",
        "night_customer_converted", "overall_customer_converted", "has_any_post_assignment_order",
    ]
    return out[cols].sort_values("customer_id", kind="mergesort").reset_index(drop=True)
