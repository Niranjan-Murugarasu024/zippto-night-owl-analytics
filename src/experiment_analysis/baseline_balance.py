"""
Pre-assignment baseline balance evaluation (SMD & categorical balance).

Uses strictly pre-assignment attributes (created_at_ist < assigned_at_ist,
signup_date, and customer city) to prevent post-assignment leakage.
"""

from typing import Any, Dict, List
import numpy as np
import pandas as pd

from src.experiment_analysis.config import ExperimentConfig


def compute_smd(treat: np.ndarray, ctrl: np.ndarray) -> float:
    """Standardized Mean Difference: (mean_T - mean_C) / sqrt((var_T + var_C) / 2)."""
    var_t = float(np.var(treat, ddof=1)) if len(treat) > 1 else 0.0
    var_c = float(np.var(ctrl, ddof=1)) if len(ctrl) > 1 else 0.0
    pooled_sd = float(np.sqrt((var_t + var_c) / 2.0))
    if pooled_sd == 0.0:
        return 0.0
    return float((np.mean(treat) - np.mean(ctrl)) / pooled_sd)


def evaluate_baseline_balance(
    users_df: pd.DataFrame,
    cfg: ExperimentConfig,
) -> List[Dict[str, Any]]:
    """Compute baseline balance SMDs across pre-assignment numeric and city variables."""
    t_df = users_df.loc[users_df["experiment_group"] == cfg.treatment_label]
    c_df = users_df.loc[users_df["experiment_group"] == cfg.control_label]

    numeric_vars = [
        ("recalc_pre_orders", "Pre-assignment delivered orders"),
        ("recalc_pre_night_orders", "Pre-assignment night orders"),
        ("pre_assignment_day_orders", "Pre-assignment day orders"),
        ("recalc_pre_gmv", "Pre-assignment gross GMV (INR)"),
        ("recalc_pre_net_revenue", "Pre-assignment net revenue (INR)"),
        ("recalc_pre_variable_cm", "Pre-assignment variable CM (INR)"),
        ("tenure_days_at_assignment", "Customer tenure at assignment (days)"),
    ]

    rows: List[Dict[str, Any]] = []
    for col, label in numeric_vars:
        t_vals = t_df[col].to_numpy(dtype=float)
        c_vals = c_df[col].to_numpy(dtype=float)
        smd = compute_smd(t_vals, c_vals)
        miss_rate = float(users_df[col].isna().mean())
        rows.append(
            {
                "variable": col,
                "label": label,
                "type": "numeric",
                "treatment_mean_or_share": round(float(np.mean(t_vals)), 4),
                "control_mean_or_share": round(float(np.mean(c_vals)), 4),
                "smd": round(smd, 6),
                "abs_smd": round(abs(smd), 6),
                "missing_rate": round(miss_rate, 6),
                "balanced_below_0_10": abs(smd) < cfg.smd_diagnostic_threshold,
            }
        )

    # Categorical city balance (binary indicator SMD per city)
    for city in sorted(users_df["city"].dropna().astype(str).unique()):
        t_ind = (t_df["city"].astype(str) == city).to_numpy(dtype=float)
        c_ind = (c_df["city"].astype(str) == city).to_numpy(dtype=float)
        smd = compute_smd(t_ind, c_ind)
        rows.append(
            {
                "variable": f"city_{city}",
                "label": f"City share: {city}",
                "type": "categorical_indicator",
                "treatment_mean_or_share": round(float(np.mean(t_ind)), 4),
                "control_mean_or_share": round(float(np.mean(c_ind)), 4),
                "smd": round(smd, 6),
                "abs_smd": round(abs(smd), 6),
                "missing_rate": round(float(users_df["city"].isna().mean()), 6),
                "balanced_below_0_10": abs(smd) < cfg.smd_diagnostic_threshold,
            }
        )

    return rows
