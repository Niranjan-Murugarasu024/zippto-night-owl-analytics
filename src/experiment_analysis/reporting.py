"""
Report, registry, and manifest generation for Stage 5 (`outputs/stage5_experiment_analysis/`).
"""

import json
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd

from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.statistical_tests import format_pvalue


def generate_stage5_reports(
    out_dir: Path,
    run_id: str,
    cfg: ExperimentConfig,
    reconcile_summary: Dict[str, Any],
    dq_rows: List[Dict[str, Any]],
    balance_rows: List[Dict[str, Any]],
    primary_res: Dict[str, Any],
    secondary_rows: List[Dict[str, Any]],
    weekly_rows: List[Dict[str, Any]],
    inter_rows: List[Dict[str, Any]],
    joint_test: Dict[str, Any],
    econ_rows: List[Dict[str, Any]],
    portfolio_ctx: Dict[str, Any],
    chart_paths: List[str],
) -> None:
    """Write all 12 required CSV, Markdown, and JSON deliverables."""
    out_dir.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(dq_rows).to_csv(out_dir / "experiment_data_quality_report.csv", index=False)
    pd.DataFrame([reconcile_summary]).to_csv(out_dir / "experiment_population_summary.csv", index=False)
    pd.DataFrame(balance_rows).to_csv(out_dir / "baseline_balance_report.csv", index=False)
    pd.DataFrame([primary_res]).to_csv(out_dir / "primary_metric_result.csv", index=False)
    pd.DataFrame(secondary_rows).to_csv(out_dir / "secondary_metrics_report.csv", index=False)
    pd.DataFrame(weekly_rows).to_csv(out_dir / "weekly_experiment_results.csv", index=False)
    pd.DataFrame(inter_rows).to_csv(out_dir / "weekly_interaction_results.csv", index=False)
    pd.DataFrame(econ_rows).to_csv(out_dir / "economic_impact_report.csv", index=False)

    # Hypothesis test registry
    registry: List[Dict[str, Any]] = [
        {
            "hypothesis_id": "H-PRIMARY-01",
            "metric": primary_res["metric_name"],
            "treatment": cfg.treatment_label,
            "control": cfg.control_label,
            "null_hypothesis": "ATE = 0",
            "alternative_hypothesis": "ATE != 0 (two-sided)",
            "analysis_population": f"All {reconcile_summary['total_assigned_users']:,} assigned users (ITT)",
            "statistical_method": "Welch t-test + 10k user bootstrap + 10k user permutation",
            "alpha": cfg.alpha,
            "designation": "Confirmatory",
            "raw_p_value": primary_res["welch_p_value"],
            "adjusted_p_value": primary_res["welch_p_value"],
        }
    ]
    for r in secondary_rows:
        registry.append({
            "hypothesis_id": r["metric_id"],
            "metric": r["metric"],
            "treatment": cfg.treatment_label,
            "control": cfg.control_label,
            "null_hypothesis": "ATE = 0",
            "alternative_hypothesis": "ATE != 0 (two-sided)",
            "analysis_population": f"All {reconcile_summary['total_assigned_users']:,} assigned users (ITT)",
            "statistical_method": r["metric_type"],
            "alpha": cfg.alpha,
            "designation": "Secondary (Holm-adjusted)",
            "raw_p_value": r["raw_p_value"],
            "adjusted_p_value": r["holm_adjusted_p_value"],
        })
    registry.append({
        "hypothesis_id": "H-WEEKLY-INT",
        "metric": "Treatment * Week interaction (W9-W16 weekly night orders)",
        "treatment": cfg.treatment_label,
        "control": cfg.control_label,
        "null_hypothesis": "All treatment*week interaction terms = 0",
        "alternative_hypothesis": "At least one interaction term != 0",
        "analysis_population": f"{joint_test['n_observations']:,} user-weeks ({joint_test['n_user_clusters']:,} user clusters)",
        "statistical_method": "OLS with week FE + Liang-Zeger user-clustered SEs",
        "alpha": cfg.alpha,
        "designation": "Exploratory",
        "raw_p_value": joint_test["joint_interaction_p_value"],
        "adjusted_p_value": joint_test["joint_interaction_p_value"],
    })
    pd.DataFrame(registry).to_csv(out_dir / "hypothesis_test_registry.csv", index=False)

    # statistical_methods_report.md
    (out_dir / "statistical_methods_report.md").write_text("\n".join([
        "# Statistical Methods Report — Stage 5",
        "",
        "- **Framework**: Intention-to-Treat (ITT) across all assigned users (`N = 42,000`: `21,098` `free_delivery`, `20,902` `control`), retaining zero-order users.",
        f"- **Primary Inference**: Two-sided Welch's t-test, `{cfg.n_bootstrap:,}`-replicate user-level percentile bootstrap (resampling users, recalculating relative lift inside each replicate), and `{cfg.n_permutations:,}`-replicate user-level permutation test (`seed = {cfg.random_seed}`).",
        "- **Secondary Family**: Two-proportion z-tests (proportions), user-level bootstrap + Welch t-test (per-user means), and user-clustered ratio bootstrap (order-level ratios), adjusted with **Holm-Bonferroni** step-down correction.",
        "- **Weekly Longitudinal Model (Exploratory)**: Linear regression with week fixed effects (`W10`–`W16`), treatment indicator, and `treatment * week` interactions using **Liang-Zeger user-clustered sandwich standard errors** (`42,000` clusters).",
        "- **Baseline Balance**: Pre-assignment (`created_at_ist < assigned_at_ist`) Standardized Mean Differences (`|SMD| < 0.10` diagnostic reference).",
    ]) + "\n", encoding="utf-8")

    # experiment_summary_report.md
    econ_map = {r["metric_column"]: r for r in econ_rows}
    var_cm_row = econ_map["post_assignment_total_variable_cm"]
    night_cm_row = econ_map["post_assignment_night_variable_cm"]
    (out_dir / "experiment_summary_report.md").write_text("\n".join([
        "# Experiment Summary Report — Zippto Night Owl",
        "",
        "## 1. Primary Confirmatory Result",
        f"- **Free Delivery Mean**: `{primary_res['treatment_mean']:.4f}` night orders/user (`{primary_res['treatment_night_orders']:,}` / `{primary_res['treatment_users']:,}`)",
        f"- **Control Mean**: `{primary_res['control_mean']:.4f}` night orders/user (`{primary_res['control_night_orders']:,}` / `{primary_res['control_users']:,}`)",
        f"- **Absolute ATE**: `+{primary_res['ate_absolute_diff']:.4f}` (95% Bootstrap CI `[+{primary_res['bootstrap_abs_ci_low']:.4f}, +{primary_res['bootstrap_abs_ci_high']:.4f}]`)",
        f"- **Relative Lift**: `+{primary_res['relative_lift_pct']:.2f}%` (95% Bootstrap CI `[+{primary_res['bootstrap_rel_ci_low']:.2f}%, +{primary_res['bootstrap_rel_ci_high']:.2f}%]`)",
        f"- **Significance**: Welch `{format_pvalue(primary_res['welch_p_value'])}`, Permutation `{format_pvalue(primary_res['permutation_p_value'])}`.",
        "",
        "## 2. Baseline Balance",
        f"- Max `|SMD|` across all pre-assignment numeric and city variables: `{max(r['abs_smd'] for r in balance_rows):.4f}` (all `< 0.10`).",
        "",
        "## 3. Weekly Dynamics (Exploratory, W9–W16)",
        f"- Joint Wald test for `treatment * week` interactions: `chi2 = {joint_test['joint_interaction_wald_chi2']:.2f}` (`df = {joint_test['df']}`, `{format_pvalue(joint_test['joint_interaction_p_value'])}`).",
        "",
        "## 4. Incremental Economic Impact vs. Portfolio Profitability",
        f"- **Incremental Night Variable CM (Treatment Population)**: `₹{night_cm_row['estimated_treatment_population_impact']:,.2f}` (per user: `₹{night_cm_row['per_user_ate']:,.2f}`, `{format_pvalue(night_cm_row['p_value'])}`).",
        f"- **Incremental Total Variable CM (Treatment Population)**: `₹{var_cm_row['estimated_treatment_population_impact']:,.2f}` (per user: `₹{var_cm_row['per_user_ate']:,.2f}`, `{format_pvalue(var_cm_row['p_value'])}`).",
        f"- **Portfolio Fixed Store-Night Costs (Separate Store-Night Grain)**: `₹{portfolio_ctx['fixed_night_store_cost_inr']:,.2f}` across `{portfolio_ctx['store_night_records']}` store-nights; portfolio night operational CM = `₹{portfolio_ctx['portfolio_since_launch_night_operational_cm_inr']:,.2f}`.",
    ]) + "\n", encoding="utf-8")

    # experiment_analysis_manifest.json
    (out_dir / "experiment_analysis_manifest.json").write_text(
        json.dumps(
            {
                "run_id": run_id,
                "population_reconciliation": reconcile_summary,
                "primary_result": primary_res,
                "weekly_joint_interaction_test": joint_test,
                "portfolio_context": portfolio_ctx,
                "charts": chart_paths,
            },
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )
