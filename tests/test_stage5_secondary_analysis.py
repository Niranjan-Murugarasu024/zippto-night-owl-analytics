"""Tests for Stage 5 secondary metrics denominators and Holm adjustment."""

import pandas as pd
from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.secondary_analysis import run_secondary_analysis


def test_secondary_metrics_denominators_and_holm():
    cfg = ExperimentConfig(n_bootstrap=200, random_seed=42)
    df = pd.DataFrame([
        {"experiment_group": "free_delivery", "night_customer_converted": True, "overall_customer_converted": True, "post_assignment_night_orders": 2, "post_assignment_day_orders": 1, "post_assignment_total_orders": 3, "post_assignment_total_gmv": 1500.0, "post_assignment_night_gmv": 900.0, "recalc_post_net_gmv": 1500.0, "post_assignment_total_net_revenue": 330.0, "post_assignment_total_variable_cm": 100.0, "post_assignment_night_variable_cm": 40.0, "recalc_post_day_variable_cm": 60.0},
        {"experiment_group": "free_delivery", "night_customer_converted": False, "overall_customer_converted": False, "post_assignment_night_orders": 0, "post_assignment_day_orders": 0, "post_assignment_total_orders": 0, "post_assignment_total_gmv": 0.0, "post_assignment_night_gmv": 0.0, "recalc_post_net_gmv": 0.0, "post_assignment_total_net_revenue": 0.0, "post_assignment_total_variable_cm": 0.0, "post_assignment_night_variable_cm": 0.0, "recalc_post_day_variable_cm": 0.0},
        {"experiment_group": "control", "night_customer_converted": False, "overall_customer_converted": True, "post_assignment_night_orders": 0, "post_assignment_day_orders": 1, "post_assignment_total_orders": 1, "post_assignment_total_gmv": 500.0, "post_assignment_night_gmv": 0.0, "recalc_post_net_gmv": 500.0, "post_assignment_total_net_revenue": 135.0, "post_assignment_total_variable_cm": 94.0, "post_assignment_night_variable_cm": 0.0, "recalc_post_day_variable_cm": 94.0},
        {"experiment_group": "control", "night_customer_converted": False, "overall_customer_converted": False, "post_assignment_night_orders": 0, "post_assignment_day_orders": 0, "post_assignment_total_orders": 0, "post_assignment_total_gmv": 0.0, "post_assignment_night_gmv": 0.0, "recalc_post_net_gmv": 0.0, "post_assignment_total_net_revenue": 0.0, "post_assignment_total_variable_cm": 0.0, "post_assignment_night_variable_cm": 0.0, "recalc_post_day_variable_cm": 0.0},
    ])
    rows = run_secondary_analysis(df, cfg)
    assert len(rows) == 17
    sec03 = next(r for r in rows if r["metric_id"] == "SEC-03")
    assert sec03["treatment_value"] == 1.0  # 2 / 2 assigned users
    assert sec03["control_value"] == 0.0
    assert all(r["holm_adjusted_p_value"] >= r["raw_p_value"] - 1e-12 for r in rows)
