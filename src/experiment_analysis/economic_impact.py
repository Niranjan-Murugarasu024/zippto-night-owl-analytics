"""
Incremental economic impact evaluation separating variable CM incrementality
from portfolio-level fixed store-night operating costs.
"""

from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd

from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.statistical_tests import user_bootstrap_ci, welch_ttest


def run_economic_impact_analysis(
    users_df: pd.DataFrame,
    datasets: Dict[str, pd.DataFrame],
    cfg: ExperimentConfig,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Estimate per-user and treatment-population incremental economic effects."""
    t_df = users_df.loc[users_df["experiment_group"] == cfg.treatment_label]
    c_df = users_df.loc[users_df["experiment_group"] == cfg.control_label]
    n_treat = int(len(t_df))

    metrics = [
        ("post_assignment_night_orders", "Incremental night delivered orders", "orders"),
        ("post_assignment_total_orders", "Incremental total delivered orders", "orders"),
        ("post_assignment_total_gmv", "Incremental gross GMV (INR)", "INR"),
        ("recalc_post_net_gmv", "Incremental net GMV (INR)", "INR"),
        ("post_assignment_total_net_revenue", "Incremental net revenue (INR)", "INR"),
        ("post_assignment_total_variable_cm", "Incremental total variable CM (INR)", "INR"),
        ("post_assignment_night_variable_cm", "Incremental night variable CM (INR)", "INR"),
    ]

    rows: List[Dict[str, Any]] = []
    for col, label, unit in metrics:
        tv = t_df[col].to_numpy(dtype=float)
        cv = c_df[col].to_numpy(dtype=float)
        w = welch_ttest(tv, cv)
        b = user_bootstrap_ci(tv, cv, n_boot=cfg.n_bootstrap, seed=cfg.random_seed)

        pop_effect = w["ate"] * n_treat
        pop_ci_low = b["abs_ci_low"] * n_treat
        pop_ci_high = b["abs_ci_high"] * n_treat

        rows.append({
            "metric_column": col,
            "metric_label": label,
            "unit": unit,
            "treatment_users": n_treat,
            "per_user_ate": w["ate"],
            "per_user_ci_low": b["abs_ci_low"],
            "per_user_ci_high": b["abs_ci_high"],
            "p_value": w["p_value"],
            "estimated_treatment_population_impact": pop_effect,
            "population_ci_low": pop_ci_low,
            "population_ci_high": pop_ci_high,
        })

    # Portfolio-level fixed night-store operating costs (store-night grain)
    fsnc = datasets["fact_store_night_costs"]
    fixed_night_cost = float(fsnc["fixed_store_night_cost"].sum())
    fo = datasets["fact_orders"]
    since_night_var_cm = float(
        fo.loc[(fo["is_since_launch"] == True) & (fo["is_night_order"] == True), "variable_contribution_margin"].sum()
    )
    portfolio_night_op_cm = since_night_var_cm - fixed_night_cost

    portfolio_context = {
        "treatment_users": n_treat,
        "fixed_night_store_cost_inr": fixed_night_cost,
        "portfolio_since_launch_night_variable_cm_inr": since_night_var_cm,
        "portfolio_since_launch_night_operational_cm_inr": portfolio_night_op_cm,
        "store_night_records": int(len(fsnc)),
    }
    return rows, portfolio_context
