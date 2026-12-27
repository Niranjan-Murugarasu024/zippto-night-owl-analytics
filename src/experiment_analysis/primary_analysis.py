"""
Confirmatory primary hypothesis analysis: post-assignment night delivered orders per user.
"""

from typing import Any, Dict
import numpy as np

from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.statistical_tests import (
    user_bootstrap_ci,
    user_permutation_test,
    welch_ttest,
)


def run_primary_analysis(
    users_df,
    cfg: ExperimentConfig,
) -> Dict[str, Any]:
    """Evaluate primary ITT hypothesis using Welch t-test, 10k bootstrap, and 10k permutation."""
    t_vals = users_df.loc[
        users_df["experiment_group"] == cfg.treatment_label,
        "post_assignment_night_orders",
    ].to_numpy(dtype=float)
    c_vals = users_df.loc[
        users_df["experiment_group"] == cfg.control_label,
        "post_assignment_night_orders",
    ].to_numpy(dtype=float)

    welch = welch_ttest(t_vals, c_vals)
    boot = user_bootstrap_ci(t_vals, c_vals, n_boot=cfg.n_bootstrap, seed=cfg.random_seed)
    perm_p = user_permutation_test(t_vals, c_vals, n_perm=cfg.n_permutations, seed=cfg.random_seed)

    return {
        "metric_id": "PRIMARY_NIGHT_ORDERS_PER_USER",
        "metric_name": "Post-assignment night delivered orders per assigned user",
        "treatment_users": int(len(t_vals)),
        "control_users": int(len(c_vals)),
        "treatment_night_orders": int(t_vals.sum()),
        "control_night_orders": int(c_vals.sum()),
        "treatment_mean": welch["treat_mean"],
        "control_mean": welch["control_mean"],
        "ate_absolute_diff": welch["ate"],
        "relative_lift_pct": welch["rel_lift_pct"],
        "welch_t_stat": welch["t_stat"],
        "welch_p_value": welch["p_value"],
        "welch_ci_low": welch["ci_low"],
        "welch_ci_high": welch["ci_high"],
        "bootstrap_replications": cfg.n_bootstrap,
        "bootstrap_seed": cfg.random_seed,
        "bootstrap_abs_ci_low": boot["abs_ci_low"],
        "bootstrap_abs_ci_high": boot["abs_ci_high"],
        "bootstrap_rel_ci_low": boot["rel_ci_low"],
        "bootstrap_rel_ci_high": boot["rel_ci_high"],
        "permutation_replications": cfg.n_permutations,
        "permutation_p_value": perm_p,
        "statistically_significant_0_05": bool(welch["p_value"] < cfg.alpha and perm_p < cfg.alpha),
    }
