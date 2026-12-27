"""Tests for Stage 5 data quality checks (duplicate assignments, missing users, label mismatch)."""

import pandas as pd
from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.data_quality import run_experiment_data_quality_checks


def test_detects_duplicate_missing_and_unexpected_labels():
    cfg = ExperimentConfig()
    feu = pd.DataFrame([
        {"customer_id": "U1", "experiment_group": "free_delivery", "post_assignment_total_orders": 1, "post_assignment_night_orders": 1, "post_assignment_total_variable_cm": 10.0},
        {"customer_id": "U1", "experiment_group": "bad_group", "post_assignment_total_orders": 0, "post_assignment_night_orders": 0, "post_assignment_total_variable_cm": 0.0},
    ])
    feuw = pd.DataFrame([
        {"customer_id": "U1", "week_start_date": "2026-09-28"},
        {"customer_id": "U1", "week_start_date": "2026-09-28"},
    ])
    fo = pd.DataFrame([{"order_id": "O1", "is_test": False}])
    dim_cust = pd.DataFrame([{"customer_id": "U2"}])  # U1 missing!

    dq = {
        r["check_id"]: r
        for r in run_experiment_data_quality_checks(
            feu,
            {"fact_experiment_users": feu, "fact_experiment_user_week": feuw, "fact_orders": fo, "dim_customer": dim_cust},
            {"unassigned_orders_in_fact_orders": 1, "feu_vs_fo_post_orders_diff": 0, "feu_vs_fo_night_orders_diff": 0, "feu_vs_feuw_orders_diff": 0, "feu_vs_feuw_night_orders_diff": 0},
            cfg,
        )
    }
    assert dq["DQ-01"]["status"] == "FAIL"
    assert dq["DQ-02"]["status"] == "FAIL"
    assert dq["DQ-03"]["status"] == "FAIL"
    assert dq["DQ-05"]["status"] == "FAIL"
    assert dq["DQ-07"]["status"] == "FAIL"
