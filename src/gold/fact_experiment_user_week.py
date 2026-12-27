"""
FactExperimentUserWeek builder — grain: 1 row per assigned user per experiment week (W9–W16).
"""

from typing import Dict
import pandas as pd

from src.gold.surrogate_keys import assign_surrogate_key


def build_fact_experiment_user_week(
    silver_exp: pd.DataFrame,
    fact_orders: pd.DataFrame,
    dim_date: pd.DataFrame,
    key_maps: Dict[str, Dict[str, int]],
) -> pd.DataFrame:
    """Build complete user-week panel retaining zero-order user-weeks."""
    exp_dates = dim_date.loc[dim_date["is_experiment_period"]].copy()
    weeks_df = (
        exp_dates.groupby(["week_number", "week_start_date"], as_index=False)
        .agg(days_in_week=("date_key", "count"))
    )
    weeks_df["is_complete_week"] = (weeks_df["days_in_week"] == 7).astype(bool)

    users = silver_exp[["customer_id", "experiment_group", "assigned_at_ist"]].copy()
    users["experiment_group_key"] = assign_surrogate_key(users["experiment_group"], key_maps["experiment_group"])

    # Cross-join full assignment denominator x applicable experiment weeks
    panel = users[["customer_id", "experiment_group_key"]].assign(_k=1).merge(
        weeks_df[["week_start_date", "week_number", "is_complete_week"]].assign(_k=1),
        on="_k",
    ).drop(columns=["_k"])

    # Filter post-assignment orders within experiment dates
    ord_exp = fact_orders.merge(
        users[["customer_id", "assigned_at_ist"]],
        on="customer_id",
        how="inner",
    ).merge(
        exp_dates[["date_key", "week_number"]],
        on="date_key",
        how="inner",
    )
    post = ord_exp.loc[ord_exp["created_at_ist"] >= ord_exp["assigned_at_ist"]].copy()
    post["night_variable_cm_part"] = post["variable_contribution_margin"].where(post["is_night_order"], 0.0)

    wk_agg = (
        post.groupby(["customer_id", "week_number"], as_index=False)
        .agg(
            weekly_total_orders=("order_id", "count"),
            weekly_night_orders=("is_night_order", "sum"),
            weekly_gmv=("gmv", "sum"),
            weekly_net_revenue=("net_revenue", "sum"),
            weekly_variable_cm=("variable_contribution_margin", "sum"),
            weekly_night_variable_cm=("night_variable_cm_part", "sum"),
        )
    )
    wk_agg["weekly_day_orders"] = wk_agg["weekly_total_orders"] - wk_agg["weekly_night_orders"]

    out = panel.merge(wk_agg, on=["customer_id", "week_number"], how="left")

    for c in ("weekly_total_orders", "weekly_night_orders", "weekly_day_orders"):
        out[c] = out[c].fillna(0).astype("int64")
    for c in ("weekly_gmv", "weekly_net_revenue", "weekly_variable_cm", "weekly_night_variable_cm"):
        out[c] = out[c].fillna(0.0).astype("float64")

    out["weekly_night_customer_converted"] = (out["weekly_night_orders"] > 0).astype(bool)

    cols = [
        "customer_id", "experiment_group_key",
        "week_start_date", "week_number", "is_complete_week",
        "weekly_total_orders", "weekly_night_orders", "weekly_day_orders",
        "weekly_gmv", "weekly_net_revenue", "weekly_variable_cm",
        "weekly_night_variable_cm", "weekly_night_customer_converted",
    ]
    return out[cols].sort_values(["customer_id", "week_number"], kind="mergesort").reset_index(drop=True)
