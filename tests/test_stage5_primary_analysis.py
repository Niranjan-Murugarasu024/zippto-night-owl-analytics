"""Tests for Stage 5 primary analysis & baseline leakage prevention."""

import numpy as np
import pandas as pd
from src.experiment_analysis.baseline_balance import evaluate_baseline_balance
from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.primary_analysis import run_primary_analysis


def test_known_treatment_effect_and_no_effect_primary():
    cfg = ExperimentConfig(n_bootstrap=500, n_permutations=500, random_seed=7)
    rng = np.random.default_rng(7)
    df_sig = pd.DataFrame({
        "experiment_group": ["free_delivery"] * 200 + ["control"] * 200,
        "post_assignment_night_orders": np.concatenate([rng.poisson(1.5, 200), rng.poisson(0.5, 200)]),
    })
    res_sig = run_primary_analysis(df_sig, cfg)
    assert res_sig["statistically_significant_0_05"] is True
    assert res_sig["ate_absolute_diff"] > 0.5

    df_null = pd.DataFrame({
        "experiment_group": ["free_delivery"] * 200 + ["control"] * 200,
        "post_assignment_night_orders": np.tile([0, 1, 0, 2], 100),
    })
    res_null = run_primary_analysis(df_null, cfg)
    assert res_null["ate_absolute_diff"] == 0.0
    assert res_null["statistically_significant_0_05"] is False


def test_baseline_balance_uses_only_pre_assignment_columns():
    cfg = ExperimentConfig()
    df = pd.DataFrame({
        "experiment_group": ["free_delivery", "free_delivery", "control", "control"],
        "recalc_pre_orders": [1, 2, 1, 2],
        "recalc_pre_night_orders": [0, 0, 0, 0],
        "pre_assignment_day_orders": [1, 2, 1, 2],
        "recalc_pre_gmv": [500.0, 1000.0, 500.0, 1000.0],
        "recalc_pre_net_revenue": [110.0, 220.0, 110.0, 220.0],
        "recalc_pre_variable_cm": [70.0, 140.0, 70.0, 140.0],
        "tenure_days_at_assignment": [100, 200, 100, 200],
        "city": ["Bengaluru", "Mumbai", "Bengaluru", "Mumbai"],
        "post_assignment_night_orders": [10, 10, 0, 0],  # huge post diff must NOT affect baseline
    })
    bal = evaluate_baseline_balance(df, cfg)
    assert all(r["abs_smd"] == 0.0 for r in bal)
