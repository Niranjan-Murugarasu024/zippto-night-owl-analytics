"""
Secondary metrics evaluation with Holm-Bonferroni multiplicity correction.
"""

from typing import Any, Dict, List
import numpy as np
import pandas as pd

from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.statistical_tests import (
    holm_bonferroni,
    two_proportion_ztest,
    user_bootstrap_ci,
    user_clustered_ratio_bootstrap,
    welch_ttest,
)


def run_secondary_analysis(
    users_df: pd.DataFrame,
    cfg: ExperimentConfig,
) -> List[Dict[str, Any]]:
    """Evaluate all 17 secondary metrics across behaviour, financials, and order ratios."""
    t_df = users_df.loc[users_df["experiment_group"] == cfg.treatment_label]
    c_df = users_df.loc[users_df["experiment_group"] == cfg.control_label]
    n_t, n_c = len(t_df), len(c_df)

    rows: List[Dict[str, Any]] = []

    def _add_prop(mid: str, cat: str, label: str, t_mask: pd.Series, c_mask: pd.Series) -> None:
        x1, x2 = int(t_mask.sum()), int(c_mask.sum())
        res = two_proportion_ztest(x1, n_t, x2, n_c)
        rows.append({
            "metric_id": mid, "category": cat, "metric": label, "metric_type": "proportion",
            "treatment_value": res["treat_rate"], "control_value": res["control_rate"],
            "absolute_diff": res["ate"], "relative_diff_pct": res["rel_lift_pct"],
            "ci_low": res["ci_low"], "ci_high": res["ci_high"],
            "raw_p_value": res["p_value"],
        })

    def _add_mean(mid: str, cat: str, label: str, col: str) -> None:
        tv = t_df[col].to_numpy(dtype=float)
        cv = c_df[col].to_numpy(dtype=float)
        w = welch_ttest(tv, cv)
        b = user_bootstrap_ci(tv, cv, n_boot=cfg.n_bootstrap, seed=cfg.random_seed)
        rows.append({
            "metric_id": mid, "category": cat, "metric": label, "metric_type": "user_mean",
            "treatment_value": w["treat_mean"], "control_value": w["control_mean"],
            "absolute_diff": w["ate"], "relative_diff_pct": w["rel_lift_pct"],
            "ci_low": b["abs_ci_low"], "ci_high": b["abs_ci_high"],
            "raw_p_value": w["p_value"],
        })

    def _add_ratio(mid: str, cat: str, label: str, num_col: str, den_col: str) -> None:
        r = user_clustered_ratio_bootstrap(
            t_df[num_col].to_numpy(dtype=float),
            t_df[den_col].to_numpy(dtype=float),
            c_df[num_col].to_numpy(dtype=float),
            c_df[den_col].to_numpy(dtype=float),
            n_boot=cfg.n_bootstrap,
            seed=cfg.random_seed,
        )
        rows.append({
            "metric_id": mid, "category": cat, "metric": label, "metric_type": "clustered_ratio",
            "treatment_value": r["treat_ratio"], "control_value": r["control_ratio"],
            "absolute_diff": r["ate"], "relative_diff_pct": r["rel_lift_pct"],
            "ci_low": r["ci_low"], "ci_high": r["ci_high"],
            "raw_p_value": r["p_value"],
        })

    # Customer behaviour (1-7)
    _add_prop("SEC-01", "Customer Behaviour", "Night conversion rate", t_df["night_customer_converted"], c_df["night_customer_converted"])
    _add_prop("SEC-02", "Customer Behaviour", "Overall delivered conversion rate", t_df["overall_customer_converted"], c_df["overall_customer_converted"])
    _add_mean("SEC-03", "Customer Behaviour", "Night orders per assigned user", "post_assignment_night_orders")
    _add_mean("SEC-04", "Customer Behaviour", "Day orders per assigned user", "post_assignment_day_orders")
    _add_mean("SEC-05", "Customer Behaviour", "Overall delivered orders per assigned user", "post_assignment_total_orders")
    _add_prop("SEC-06", "Customer Behaviour", "Share of users with >= 2 night orders", t_df["post_assignment_night_orders"] >= 2, c_df["post_assignment_night_orders"] >= 2)
    _add_ratio("SEC-07", "Customer Behaviour", "Night orders share of all delivered orders", "post_assignment_night_orders", "post_assignment_total_orders")

    # Financial per-user metrics (8-13)
    _add_mean("SEC-08", "Financial Per User", "Gross GMV per assigned user (INR)", "post_assignment_total_gmv")
    _add_mean("SEC-09", "Financial Per User", "Net GMV per assigned user (INR)", "recalc_post_net_gmv")
    _add_mean("SEC-10", "Financial Per User", "Net revenue per assigned user (INR)", "post_assignment_total_net_revenue")
    _add_mean("SEC-11", "Financial Per User", "Total variable CM per assigned user (INR)", "post_assignment_total_variable_cm")
    _add_mean("SEC-12", "Financial Per User", "Night variable CM per assigned user (INR)", "post_assignment_night_variable_cm")
    _add_mean("SEC-13", "Financial Per User", "Day variable CM per assigned user (INR)", "recalc_post_day_variable_cm")

    # Order-level ratio metrics (14-17)
    _add_ratio("SEC-14", "Order-Level Ratio", "Night AOV (INR)", "post_assignment_night_gmv", "post_assignment_night_orders")
    _add_ratio("SEC-15", "Order-Level Ratio", "Overall AOV (INR)", "post_assignment_total_gmv", "post_assignment_total_orders")
    _add_ratio("SEC-16", "Order-Level Ratio", "Night variable CM per order (INR)", "post_assignment_night_variable_cm", "post_assignment_night_orders")
    _add_ratio("SEC-17", "Order-Level Ratio", "Overall variable CM per order (INR)", "post_assignment_total_variable_cm", "post_assignment_total_orders")

    # Holm-Bonferroni correction across the 17 secondary tests
    adj_p = holm_bonferroni([r["raw_p_value"] for r in rows])
    for r, ap in zip(rows, adj_p):
        r["holm_adjusted_p_value"] = ap
        r["significant_holm_0_05"] = bool(ap < cfg.alpha)

    return rows
