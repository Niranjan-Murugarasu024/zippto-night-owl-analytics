"""Tests for Stage 5 ITT population construction and zero-order retention."""

import pandas as pd
from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.population import build_and_reconcile_population


def test_unequal_groups_and_zero_order_user_retention():
    cfg = ExperimentConfig(n_bootstrap=200, n_permutations=200)
    feu = pd.DataFrame([
        {"customer_id": "U1", "experiment_group": "free_delivery", "assigned_at_ist": pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata"), "signup_date": pd.Timestamp("2026-01-01").date(), "post_assignment_total_orders": 1, "post_assignment_night_orders": 1, "post_assignment_day_orders": 0, "post_assignment_total_gmv": 400.0, "post_assignment_night_gmv": 400.0, "post_assignment_total_net_revenue": 88.0, "post_assignment_total_variable_cm": 23.0, "post_assignment_night_variable_cm": 23.0, "night_customer_converted": True, "overall_customer_converted": True},
        {"customer_id": "U2", "experiment_group": "free_delivery", "assigned_at_ist": pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata"), "signup_date": pd.Timestamp("2026-01-02").date(), "post_assignment_total_orders": 0, "post_assignment_night_orders": 0, "post_assignment_day_orders": 0, "post_assignment_total_gmv": 0.0, "post_assignment_night_gmv": 0.0, "post_assignment_total_net_revenue": 0.0, "post_assignment_total_variable_cm": 0.0, "post_assignment_night_variable_cm": 0.0, "night_customer_converted": False, "overall_customer_converted": False},
        {"customer_id": "U3", "experiment_group": "control", "assigned_at_ist": pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata"), "signup_date": pd.Timestamp("2026-01-03").date(), "post_assignment_total_orders": 0, "post_assignment_night_orders": 0, "post_assignment_day_orders": 0, "post_assignment_total_gmv": 0.0, "post_assignment_night_gmv": 0.0, "post_assignment_total_net_revenue": 0.0, "post_assignment_total_variable_cm": 0.0, "post_assignment_night_variable_cm": 0.0, "night_customer_converted": False, "overall_customer_converted": False},
    ])
    feuw = pd.DataFrame([
        {"customer_id": "U1", "week_number": 9, "week_start_date": pd.Timestamp("2026-09-28").date(), "is_complete_week": True, "weekly_total_orders": 1, "weekly_night_orders": 1, "weekly_day_orders": 0},
        {"customer_id": "U2", "week_number": 9, "week_start_date": pd.Timestamp("2026-09-28").date(), "is_complete_week": True, "weekly_total_orders": 0, "weekly_night_orders": 0, "weekly_day_orders": 0},
        {"customer_id": "U3", "week_number": 9, "week_start_date": pd.Timestamp("2026-09-28").date(), "is_complete_week": True, "weekly_total_orders": 0, "weekly_night_orders": 0, "weekly_day_orders": 0},
    ])
    fo = pd.DataFrame([
        {"order_id": "O1", "customer_id": "U1", "created_at_ist": pd.Timestamp("2026-09-28 01:00:00", tz="Asia/Kolkata"), "is_night_order": True, "gmv": 400.0, "net_gmv": 400.0, "net_revenue": 88.0, "variable_contribution_margin": 23.0, "is_test": False},
    ])
    dim_cust = pd.DataFrame([
        {"customer_id": "U1", "city": "Bengaluru"},
        {"customer_id": "U2", "city": "Bengaluru"},
        {"customer_id": "U3", "city": "Mumbai"},
    ])
    users_df, _, summary = build_and_reconcile_population(
        {"fact_experiment_users": feu, "fact_experiment_user_week": feuw, "fact_orders": fo, "dim_customer": dim_cust},
        cfg,
    )
    assert len(users_df) == 3
    assert summary["treatment_users"] == 2
    assert summary["control_users"] == 1
    assert summary["zero_post_order_users"] == 2
    assert summary["feu_vs_fo_post_orders_diff"] == 0
