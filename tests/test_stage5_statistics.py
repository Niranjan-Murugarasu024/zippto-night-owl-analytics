"""Tests for Stage 5 statistical primitives: determinism, CIs, ratios, and Holm correction."""

import numpy as np
from src.experiment_analysis.statistical_tests import (
    holm_bonferroni,
    user_bootstrap_ci,
    user_clustered_ratio_bootstrap,
    user_permutation_test,
)


def test_bootstrap_and_permutation_determinism():
    t = np.array([0, 1, 2, 0, 3, 1, 0, 2] * 25, dtype=float)
    c = np.array([0, 0, 1, 0, 1, 0, 0, 1] * 25, dtype=float)

    b1 = user_bootstrap_ci(t, c, n_boot=500, seed=42)
    b2 = user_bootstrap_ci(t, c, n_boot=500, seed=42)
    assert b1 == b2
    assert b1["abs_ci_low"] < b1["abs_ci_high"]

    p1 = user_permutation_test(t, c, n_perm=500, seed=42)
    p2 = user_permutation_test(t, c, n_perm=500, seed=42)
    assert p1 == p2
    assert p1 > 0.0


def test_clustered_ratio_bootstrap_and_holm_correction():
    res = user_clustered_ratio_bootstrap(
        np.array([500.0, 0.0, 1000.0, 500.0] * 10),
        np.array([1.0, 0.0, 2.0, 1.0] * 10),
        np.array([400.0, 0.0, 800.0, 400.0] * 10),
        np.array([1.0, 0.0, 2.0, 1.0] * 10),
        n_boot=300,
        seed=42,
    )
    assert res["treat_ratio"] == 500.0
    assert res["control_ratio"] == 400.0
    assert res["ate"] == 100.0

    adj = holm_bonferroni([0.001, 0.04, 0.20])
    assert adj[0] == 0.003
    assert adj[1] == 0.08
    assert adj[2] == 0.20


def test_clustered_ols_independent_two_cluster_reference():
    import pandas as pd
    from src.experiment_analysis.statistical_tests import clustered_ols_interaction

    # Construct 20 clusters x 2 weeks with non-zero within-cluster correlation
    rows = []
    for u in range(20):
        treat = 1 if u < 10 else 0
        u_eff = (u % 5) * 0.5
        for w in (9, 10):
            y = 1.0 + u_eff + (0.4 if treat else 0.0) + (0.2 if w == 10 else 0.0) + (-0.3 if (treat and w == 10) else 0.0)
            rows.append({"customer_id": f"U{u}", "is_treatment": treat, "week_number": w, "weekly_night_orders": y})
    df = pd.DataFrame(rows)
    res_rows, joint = clustered_ols_interaction(df, outcome_col="weekly_night_orders")
    est = {r["term"]: r["estimate"] for r in res_rows}
    assert abs(est["treatment"] - 0.4) < 1e-10
    assert abs(est["week_10"] - 0.2) < 1e-10
    assert abs(est["treatment_x_week_10"] - (-0.3)) < 1e-10
    assert joint["df"] == 1
    assert joint["joint_interaction_wald_chi2"] > 0
