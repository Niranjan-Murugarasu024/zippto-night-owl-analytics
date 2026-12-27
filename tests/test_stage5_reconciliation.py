"""Read-only reconciliation test against real Stage 5 outputs."""

from pathlib import Path
import pandas as pd
import pytest


REAL_OUT = Path(r"e:\Accio\outputs\stage5_experiment_analysis")


def test_real_stage5_reconciliation_and_outputs():
    if not (REAL_OUT / "primary_metric_result.csv").is_file():
        pytest.skip("Stage 5 outputs not yet generated")

    dq = pd.read_csv(REAL_OUT / "experiment_data_quality_report.csv")
    assert (dq["status"] == "PASS").all()

    pop = pd.read_csv(REAL_OUT / "experiment_population_summary.csv").iloc[0]
    assert int(pop["total_assigned_users"]) == 42000
    assert int(pop["treatment_users"]) == 21098
    assert int(pop["control_users"]) == 20902

    prim = pd.read_csv(REAL_OUT / "primary_metric_result.csv").iloc[0]
    assert int(prim["treatment_night_orders"]) == 15754
    assert int(prim["control_night_orders"]) == 13589
    assert prim["ate_absolute_diff"] == pytest.approx(0.096577, abs=1e-5)

    wk = pd.read_csv(REAL_OUT / "weekly_experiment_results.csv")
    assert len(wk) == 8
    assert int(wk["treat_night_orders"].sum()) == 15754
    assert int(wk["control_night_orders"].sum()) == 13589
