"""
ITT population construction and cross-table reconciliation for Stage 5.
"""

from typing import Any, Dict, Tuple
import pandas as pd

from src.experiment_analysis.config import ExperimentConfig


def build_and_reconcile_population(
    datasets: Dict[str, pd.DataFrame],
    cfg: ExperimentConfig,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """
    Reconcile FactExperimentUsers, FactExperimentUserWeek, and FactOrders
    and enrich user-level table with financial & pre-assignment metrics.
    """
    feu = datasets["fact_experiment_users"].copy()
    feuw = datasets["fact_experiment_user_week"].copy()
    fo = datasets["fact_orders"].copy()
    dim_cust = datasets["dim_customer"].copy()

    # Reconstruct pre-assignment and post-assignment financials directly from FactOrders
    ord_u = fo.merge(
        feu[["customer_id", "experiment_group", "assigned_at_ist"]],
        on="customer_id",
        how="inner",
    )
    pre_ord = ord_u.loc[ord_u["created_at_ist"] < ord_u["assigned_at_ist"]]
    post_ord = ord_u.loc[ord_u["created_at_ist"] >= ord_u["assigned_at_ist"]]
    post_night = post_ord.loc[post_ord["is_night_order"]]
    post_day = post_ord.loc[~post_ord["is_night_order"]]

    pre_fin = pre_ord.groupby("customer_id", as_index=False).agg(
        recalc_pre_orders=("order_id", "count"),
        recalc_pre_night_orders=("is_night_order", "sum"),
        recalc_pre_gmv=("gmv", "sum"),
        recalc_pre_net_revenue=("net_revenue", "sum"),
        recalc_pre_variable_cm=("variable_contribution_margin", "sum"),
    )
    post_fin = post_ord.groupby("customer_id", as_index=False).agg(
        recalc_post_orders=("order_id", "count"),
        recalc_post_night_orders=("is_night_order", "sum"),
        recalc_post_gmv=("gmv", "sum"),
        recalc_post_net_gmv=("net_gmv", "sum"),
        recalc_post_net_revenue=("net_revenue", "sum"),
        recalc_post_variable_cm=("variable_contribution_margin", "sum"),
    )
    post_day_fin = post_day.groupby("customer_id", as_index=False).agg(
        recalc_post_day_variable_cm=("variable_contribution_margin", "sum"),
    )
    post_night_fin = post_night.groupby("customer_id", as_index=False).agg(
        recalc_post_night_variable_cm=("variable_contribution_margin", "sum"),
    )

    users_df = (
        feu.merge(dim_cust[["customer_id", "city"]], on="customer_id", how="left")
        .merge(pre_fin, on="customer_id", how="left")
        .merge(post_fin, on="customer_id", how="left")
        .merge(post_day_fin, on="customer_id", how="left")
        .merge(post_night_fin, on="customer_id", how="left")
    )

    for col in (
        "recalc_pre_orders", "recalc_pre_night_orders",
        "recalc_post_orders", "recalc_post_night_orders",
    ):
        users_df[col] = users_df[col].fillna(0).astype("int64")
    for col in (
        "recalc_pre_gmv", "recalc_pre_net_revenue", "recalc_pre_variable_cm",
        "recalc_post_gmv", "recalc_post_net_gmv", "recalc_post_net_revenue",
        "recalc_post_variable_cm", "recalc_post_day_variable_cm", "recalc_post_night_variable_cm",
    ):
        users_df[col] = users_df[col].fillna(0.0).astype("float64")

    # Tenure at assignment date (2026-09-28)
    assign_date = pd.to_datetime(users_df["assigned_at_ist"]).dt.tz_localize(None).dt.normalize()
    signup_dt = pd.to_datetime(users_df["signup_date"])
    users_df["tenure_days_at_assignment"] = (assign_date - signup_dt).dt.days.astype("int64")

    # Summary metrics
    n_total = int(len(users_df))
    n_treat = int((users_df["experiment_group"] == cfg.treatment_label).sum())
    n_ctrl = int((users_df["experiment_group"] == cfg.control_label).sum())

    reconcile_summary = {
        "total_assigned_users": n_total,
        "unique_assigned_users": int(users_df["customer_id"].nunique()),
        "treatment_users": n_treat,
        "control_users": n_ctrl,
        "zero_post_order_users": int((users_df["post_assignment_total_orders"] == 0).sum()),
        "zero_post_night_order_users": int((users_df["post_assignment_night_orders"] == 0).sum()),
        "feu_vs_fo_post_orders_diff": int((users_df["post_assignment_total_orders"] - users_df["recalc_post_orders"]).abs().sum()),
        "feu_vs_fo_night_orders_diff": int((users_df["post_assignment_night_orders"] - users_df["recalc_post_night_orders"]).abs().sum()),
        "feu_vs_feuw_orders_diff": int(users_df["post_assignment_total_orders"].sum()) - int(feuw["weekly_total_orders"].sum()),
        "feu_vs_feuw_night_orders_diff": int(users_df["post_assignment_night_orders"].sum()) - int(feuw["weekly_night_orders"].sum()),
        "unassigned_orders_in_fact_orders": int((~fo["customer_id"].isin(set(feu["customer_id"]))).sum()),
    }

    return users_df, post_ord, reconcile_summary
