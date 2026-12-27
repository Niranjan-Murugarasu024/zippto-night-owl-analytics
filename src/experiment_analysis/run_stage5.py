"""
Main Stage 5 Statistical Experiment Analysis Orchestrator & CLI.

Usage:
    python -m src.experiment_analysis.run_stage5 --root E:\\Accio
"""

import argparse
from datetime import datetime, timezone
import logging
from pathlib import Path
import sys
from typing import Any, Dict, Optional

from src.experiment_analysis.baseline_balance import evaluate_baseline_balance
from src.experiment_analysis.config import ExperimentConfig
from src.experiment_analysis.data_access import load_experiment_datasets
from src.experiment_analysis.data_quality import run_experiment_data_quality_checks
from src.experiment_analysis.economic_impact import run_economic_impact_analysis
from src.experiment_analysis.population import build_and_reconcile_population
from src.experiment_analysis.primary_analysis import run_primary_analysis
from src.experiment_analysis.reporting import generate_stage5_reports
from src.experiment_analysis.secondary_analysis import run_secondary_analysis
from src.experiment_analysis.visualizations import generate_experiment_charts
from src.experiment_analysis.weekly_analysis import run_weekly_analysis


DEFAULT_ROOT = Path(r"e:\Accio")


def _configure_logging() -> logging.Logger:
    logger = logging.getLogger("zippto.stage5.experiment")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s", datefmt="%Y-%m-%dT%H:%M:%SZ")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    return logger


def run_stage5_pipeline(
    project_root: Path = DEFAULT_ROOT,
    gold_dir: Optional[Path] = None,
    db_path: Optional[Path] = None,
    out_dir: Optional[Path] = None,
    cfg: Optional[ExperimentConfig] = None,
) -> Dict[str, Any]:
    """Execute the full Stage 5 Experiment Analysis pipeline."""
    logger = _configure_logging()
    cfg = cfg or ExperimentConfig()
    project_root = Path(project_root)
    stage5_out = Path(out_dir) if out_dir is not None else project_root / "outputs" / "stage5_experiment_analysis"
    run_id = datetime.now(timezone.utc).strftime("stage5_%Y%m%dT%H%M%SZ")

    logger.info("Stage 5 Experiment Analysis started | run_id=%s", run_id)
    datasets = load_experiment_datasets(project_root, gold_dir=gold_dir, db_path=db_path)

    users_df, _, reconcile_summary = build_and_reconcile_population(datasets, cfg)
    dq_rows = run_experiment_data_quality_checks(users_df, datasets, reconcile_summary, cfg)
    dq_fails = sum(1 for r in dq_rows if r["status"] == "FAIL")

    balance_rows = evaluate_baseline_balance(users_df, cfg)
    primary_res = run_primary_analysis(users_df, cfg)
    secondary_rows = run_secondary_analysis(users_df, cfg)
    weekly_rows, inter_rows, joint_test = run_weekly_analysis(datasets, users_df, cfg)
    econ_rows, portfolio_ctx = run_economic_impact_analysis(users_df, datasets, cfg)

    chart_paths = generate_experiment_charts(
        stage5_out / "figures",
        primary_res,
        secondary_rows,
        weekly_rows,
        balance_rows,
    )
    generate_stage5_reports(
        stage5_out,
        run_id,
        cfg,
        reconcile_summary,
        dq_rows,
        balance_rows,
        primary_res,
        secondary_rows,
        weekly_rows,
        inter_rows,
        joint_test,
        econ_rows,
        portfolio_ctx,
        chart_paths,
    )

    exit_code = 1 if dq_fails > 0 else 0
    logger.info(
        "Stage 5 completed | dq_fails=%d | primary_ate=+%.4f | lift=+%.2f%% | exit_code=%d",
        dq_fails,
        primary_res["ate_absolute_diff"],
        primary_res["relative_lift_pct"],
        exit_code,
    )
    return {
        "exit_code": exit_code,
        "run_id": run_id,
        "reconcile_summary": reconcile_summary,
        "dq_rows": dq_rows,
        "balance_rows": balance_rows,
        "primary_res": primary_res,
        "secondary_rows": secondary_rows,
        "weekly_rows": weekly_rows,
        "joint_test": joint_test,
        "econ_rows": econ_rows,
        "portfolio_ctx": portfolio_ctx,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Zippto Night Owl — Stage 5 Experiment Analysis")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    res = run_stage5_pipeline(project_root=args.root)
    return int(res["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
