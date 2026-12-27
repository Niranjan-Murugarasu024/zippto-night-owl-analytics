"""
Robustness & data quality checks for Stage 5 Experiment Analysis.
"""

from typing import Any, Dict, List
import pandas as pd

from src.experiment_analysis.config import ExperimentConfig


def run_experiment_data_quality_checks(
    users_df: pd.DataFrame,
    datasets: Dict[str, pd.DataFrame],
    reconcile_summary: Dict[str, Any],
    cfg: ExperimentConfig,
) -> List[Dict[str, Any]]:
    """Run all 11 experiment data quality & robustness checks."""
    feu = datasets["fact_experiment_users"]
    feuw = datasets["fact_experiment_user_week"]
    fo = datasets["fact_orders"]
    dim_cust = datasets["dim_customer"]

    approved_groups = {cfg.treatment_label, cfg.control_label}
    dup_users = int(feu["customer_id"].duplicated().sum())
    missing_in_cust = int((~feu["customer_id"].isin(set(dim_cust["customer_id"]))).sum())
    unexpected_groups = int((~feu["experiment_group"].isin(approved_groups)).sum())
    null_outcomes = int(
        feu[["post_assignment_total_orders", "post_assignment_night_orders", "post_assignment_total_variable_cm"]]
        .isna()
        .sum()
        .sum()
    )
    dup_user_weeks = int(feuw.duplicated(subset=["customer_id", "week_start_date"]).sum())
    test_orders_in_fo = int((fo["is_test"] == True).sum()) if "is_test" in fo.columns else 0

    checks = [
        ("DQ-01", "Duplicate assignment records", dup_users, "0 duplicate customer_id rows in FactExperimentUsers"),
        ("DQ-02", "Missing assigned users in DimCustomer", missing_in_cust, "0 missing customer_id values"),
        ("DQ-03", "Unexpected experiment group labels", unexpected_groups, "Only free_delivery and control"),
        ("DQ-04", "Null outcome metrics in FactExperimentUsers", null_outcomes, "0 null outcomes (zero-order users = 0)"),
        ("DQ-05", "Duplicate customer-week rows", dup_user_weeks, "0 duplicate (customer_id, week_start_date) rows"),
        ("DQ-06", "Test orders in FactOrders", test_orders_in_fo, "0 test orders in analytical outcomes"),
        ("DQ-07", "Unassigned orders in FactOrders", reconcile_summary["unassigned_orders_in_fact_orders"], "0 unassigned orders"),
        ("DQ-08", "FactExperimentUsers vs FactOrders post-order diff", reconcile_summary["feu_vs_fo_post_orders_diff"], "0 order count diff"),
        ("DQ-09", "FactExperimentUsers vs FactOrders night-order diff", reconcile_summary["feu_vs_fo_night_orders_diff"], "0 night order diff"),
        ("DQ-10", "FactExperimentUsers vs FactExperimentUserWeek order diff", abs(reconcile_summary["feu_vs_feuw_orders_diff"]), "0 weekly order diff"),
        ("DQ-11", "FactExperimentUsers vs FactExperimentUserWeek night diff", abs(reconcile_summary["feu_vs_feuw_night_orders_diff"]), "0 weekly night diff"),
    ]

    return [
        {
            "check_id": cid,
            "description": desc,
            "discrepancy_count": int(val),
            "expected_condition": exp,
            "status": "PASS" if int(val) == 0 else "FAIL",
        }
        for cid, desc, val, exp in checks
    ]
