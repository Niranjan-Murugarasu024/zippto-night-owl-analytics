"""
Weekly experiment analysis (W9-W16) and user-clustered treatment*week interaction.
"""

from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd

from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.statistical_tests import (
    clustered_ols_interaction,
    user_bootstrap_ci,
)


def run_weekly_analysis(
    datasets: Dict[str, pd.DataFrame],
    users_df: pd.DataFrame,
    cfg: ExperimentConfig,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    """Analyze weekly outcomes W9-W16 and run user-clustered interaction regression."""
    feuw = datasets["fact_experiment_user_week"].merge(
        users_df[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
    )
    feuw["is_treatment"] = (feuw["experiment_group"] == cfg.treatment_label).astype(int)

    weekly_rows: List[Dict[str, Any]] = []
    for wk, g in feuw.groupby("week_number", sort=True):
        t_g = g.loc[g["experiment_group"] == cfg.treatment_label]
        c_g = g.loc[g["experiment_group"] == cfg.control_label]

        t_night = t_g["weekly_night_orders"].to_numpy(dtype=float)
        c_night = c_g["weekly_night_orders"].to_numpy(dtype=float)
        t_mean = float(np.mean(t_night))
        c_mean = float(np.mean(c_night))
        diff = t_mean - c_mean
        lift = ((t_mean / c_mean) - 1.0) * 100.0 if c_mean > 0 else 0.0

        boot = user_bootstrap_ci(t_night, c_night, n_boot=min(cfg.n_bootstrap, 2000), seed=cfg.random_seed + int(wk))

        weekly_rows.append({
            "week_number": int(wk),
            "week_label": f"W{int(wk)}",
            "week_start_date": str(g["week_start_date"].iloc[0]),
            "is_complete_week": bool(g["is_complete_week"].all()),
            "treat_users": int(len(t_g)),
            "control_users": int(len(c_g)),
            "treat_night_converters": int((t_g["weekly_night_orders"] > 0).sum()),
            "control_night_converters": int((c_g["weekly_night_orders"] > 0).sum()),
            "treat_night_orders": int(t_night.sum()),
            "control_night_orders": int(c_night.sum()),
            "treat_night_orders_per_user": t_mean,
            "control_night_orders_per_user": c_mean,
            "treat_night_conversion": float((t_g["weekly_night_orders"] > 0).mean()),
            "control_night_conversion": float((c_g["weekly_night_orders"] > 0).mean()),
            "treat_day_orders_per_user": float(t_g["weekly_day_orders"].mean()),
            "control_day_orders_per_user": float(c_g["weekly_day_orders"].mean()),
            "treat_total_orders_per_user": float(t_g["weekly_total_orders"].mean()),
            "control_total_orders_per_user": float(c_g["weekly_total_orders"].mean()),
            "abs_diff_night_orders_per_user": diff,
            "rel_lift_pct": lift,
            "boot_ci_low": boot["abs_ci_low"],
            "boot_ci_high": boot["abs_ci_high"],
        })

    inter_rows, joint_test = clustered_ols_interaction(
        feuw, outcome_col="weekly_night_orders"
    )
    return weekly_rows, inter_rows, joint_test
