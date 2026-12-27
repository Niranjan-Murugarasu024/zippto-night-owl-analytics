"""Tests for Stage 5 incremental economic impact arithmetic."""

import pandas as pd
from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.economic_impact import run_economic_impact_analysis


def test_economic_impact_and_fixed_cost_separation():
    cfg = ExperimentConfig(n_bootstrap=200, random_seed=42)
    users_df = pd.DataFrame([
        {"experiment_group": "free_delivery", "post_assignment_night_orders": 2, "post_assignment_total_orders": 2, "post_assignment_total_gmv": 800.0, "recalc_post_net_gmv": 800.0, "post_assignment_total_net_revenue": 176.0, "post_assignment_total_variable_cm": 46.0, "post_assignment_night_variable_cm": 46.0},
        {"experiment_group": "free_delivery", "post_assignment_night_orders": 2, "post_assignment_total_orders": 2, "post_assignment_total_gmv": 800.0, "recalc_post_net_gmv": 800.0, "post_assignment_total_net_revenue": 176.0, "post_assignment_total_variable_cm": 46.0, "post_assignment_night_variable_cm": 46.0},
        {"experiment_group": "control", "post_assignment_night_orders": 1, "post_assignment_total_orders": 1, "post_assignment_total_gmv": 400.0, "recalc_post_net_gmv": 400.0, "post_assignment_total_net_revenue": 113.0, "post_assignment_total_variable_cm": 48.0, "post_assignment_night_variable_cm": 48.0},
        {"experiment_group": "control", "post_assignment_night_orders": 1, "post_assignment_total_orders": 1, "post_assignment_total_gmv": 400.0, "recalc_post_net_gmv": 400.0, "post_assignment_total_net_revenue": 113.0, "post_assignment_total_variable_cm": 48.0, "post_assignment_night_variable_cm": 48.0},
    ])
    fsnc = pd.DataFrame([{"fixed_store_night_cost": 2300.0}])
    fo = pd.DataFrame([
        {"is_since_launch": True, "is_night_order": True, "variable_contribution_margin": 46.0},
        {"is_since_launch": True, "is_night_order": True, "variable_contribution_margin": 48.0},
    ])
    econ_rows, ctx = run_economic_impact_analysis(users_df, {"fact_store_night_costs": fsnc, "fact_orders": fo}, cfg)
    cm_row = next(r for r in econ_rows if r["metric_column"] == "post_assignment_total_variable_cm")
    assert cm_row["per_user_ate"] == -2.0
    assert cm_row["estimated_treatment_population_impact"] == -4.0
    assert ctx["fixed_night_store_cost_inr"] == 2300.0
    assert ctx["portfolio_since_launch_night_operational_cm_inr"] == (46.0 + 48.0) - 2300.0
