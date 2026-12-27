"""Tests for Stage 5 weekly analysis and clustered OLS interaction."""

import pandas as pd
from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.weekly_analysis import run_weekly_analysis


def test_weekly_repeated_user_clustering():
    cfg = ExperimentConfig(n_bootstrap=200, random_seed=42)
    users_df = pd.DataFrame([
        {"customer_id": f"U{i}", "experiment_group": "free_delivery" if i < 10 else "control"}
        for i in range(20)
    ])
    wk_rows = []
    for i in range(20):
        for w in (9, 10):
            wk_rows.append({
                "customer_id": f"U{i}",
                "week_number": w,
                "week_start_date": f"2026-09-{28 if w == 9 else 29}",
                "is_complete_week": True,
                "weekly_total_orders": 1 if (i % 2 == 0 and w == 9) or (i < 6 and w == 10) else 0,
                "weekly_night_orders": 1 if (i % 2 == 0 and w == 9) or (i < 6 and w == 10) else 0,
                "weekly_day_orders": 0,
            })
    weekly_rows, inter_rows, joint = run_weekly_analysis(
        {"fact_experiment_user_week": pd.DataFrame(wk_rows)}, users_df, cfg
    )
    assert len(weekly_rows) == 2
    assert joint["n_observations"] == 40
    assert joint["n_user_clusters"] == 20
    assert any(r["term"] == "treatment_x_week_10" for r in inter_rows)
