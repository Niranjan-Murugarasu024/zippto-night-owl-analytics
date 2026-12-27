"""
Reproducible experiment charts for Stage 5 (`outputs/stage5_experiment_analysis/figures/`).
"""

from pathlib import Path
from typing import Any, Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def generate_experiment_charts(
    fig_dir: Path,
    primary_res: Dict[str, Any],
    secondary_rows: List[Dict[str, Any]],
    weekly_rows: List[Dict[str, Any]],
    balance_rows: List[Dict[str, Any]],
) -> List[str]:
    """Generate 7 reproducible PNG charts and return their file paths."""
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths: List[str] = []

    # 1. Primary Metric: Treatment vs Control
    fig, ax = plt.subplots(figsize=(6, 4))
    groups = ["Control", "Free Delivery"]
    vals = [primary_res["control_mean"], primary_res["treatment_mean"]]
    bars = ax.bar(groups, vals, color=["#64748b", "#2563eb"], width=0.5)
    ax.set_ylabel("Night Delivered Orders / Assigned User")
    ax.set_title("Primary Metric: Night Orders per Assigned User (ITT)")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.4f}", ha="center", va="bottom", fontweight="bold")
    p1 = fig_dir / "01_primary_metric_treat_vs_control.png"
    fig.tight_layout()
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    paths.append(str(p1))

    # 2. Primary Metric Confidence Interval
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ate = primary_res["ate_absolute_diff"]
    lo = primary_res["bootstrap_abs_ci_low"]
    hi = primary_res["bootstrap_abs_ci_high"]
    ax.errorbar([ate], [0], xerr=[[ate - lo], [hi - ate]], fmt="o", color="#2563eb", capsize=6, markersize=8)
    ax.axvline(0.0, color="#ef4444", linestyle="--", linewidth=1)
    ax.set_yticks([0])
    ax.set_yticklabels(["Night Orders / User ATE"])
    ax.set_xlabel("Treatment - Control (95% Bootstrap CI)")
    ax.set_title(f"Primary ATE = +{ate:.4f} [+{lo:.4f}, +{hi:.4f}] (+{primary_res['relative_lift_pct']:.2f}%)")
    p2 = fig_dir / "02_primary_metric_confidence_interval.png"
    fig.tight_layout()
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    paths.append(str(p2))

    # 3. Night Conversion Comparison
    sec_df = pd.DataFrame(secondary_rows).set_index("metric_id")
    nc = sec_df.loc["SEC-01"]
    fig, ax = plt.subplots(figsize=(6, 4))
    c_vals = [nc["control_value"] * 100.0, nc["treatment_value"] * 100.0]
    bars = ax.bar(["Control", "Free Delivery"], c_vals, color=["#64748b", "#0ea5e9"], width=0.5)
    ax.set_ylabel("Night Conversion Rate (%)")
    ax.set_title("Night Customer Conversion Rate (Post-Assignment)")
    for b, v in zip(bars, c_vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.3, f"{v:.2f}%", ha="center", va="bottom", fontweight="bold")
    p3 = fig_dir / "03_night_conversion_comparison.png"
    fig.tight_layout()
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    paths.append(str(p3))

    # 4. Revenue & Variable CM per Assigned User Comparison
    fig, ax = plt.subplots(figsize=(7, 4))
    fin_ids = ["SEC-10", "SEC-11", "SEC-12"]
    fin_labels = ["Net Revenue / User", "Total Var CM / User", "Night Var CM / User"]
    x = range(len(fin_ids))
    t_fin = [sec_df.loc[i, "treatment_value"] for i in fin_ids]
    c_fin = [sec_df.loc[i, "control_value"] for i in fin_ids]
    w = 0.35
    ax.bar([i - w / 2 for i in x], c_fin, width=w, label="Control", color="#64748b")
    ax.bar([i + w / 2 for i in x], t_fin, width=w, label="Free Delivery", color="#10b981")
    ax.set_xticks(list(x))
    ax.set_xticklabels(fin_labels)
    ax.set_ylabel("INR per Assigned User")
    ax.set_title("Per-User Financial Comparison (Post-Assignment)")
    ax.legend()
    p4 = fig_dir / "04_revenue_and_cm_comparison.png"
    fig.tight_layout()
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    paths.append(str(p4))

    # 5. Weekly Treatment-Control Lift (with 95% CI)
    wk_df = pd.DataFrame(weekly_rows)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.errorbar(
        wk_df["week_label"],
        wk_df["abs_diff_night_orders_per_user"],
        yerr=[
            wk_df["abs_diff_night_orders_per_user"] - wk_df["boot_ci_low"],
            wk_df["boot_ci_high"] - wk_df["abs_diff_night_orders_per_user"],
        ],
        fmt="-o",
        color="#2563eb",
        capsize=4,
    )
    ax.axhline(0.0, color="#ef4444", linestyle="--", linewidth=1)
    ax.set_ylabel("ATE (Night Orders / User)")
    ax.set_title("Weekly Treatment-Control Difference (W9–W16, 95% Bootstrap CI)")
    p5 = fig_dir / "05_weekly_treatment_lift.png"
    fig.tight_layout()
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    paths.append(str(p5))

    # 6. Weekly Order Activity Trends
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(wk_df["week_label"], wk_df["treat_night_orders_per_user"], "-o", label="Free Delivery (Night)", color="#2563eb")
    ax.plot(wk_df["week_label"], wk_df["control_night_orders_per_user"], "-s", label="Control (Night)", color="#64748b")
    ax.set_ylabel("Night Delivered Orders / User")
    ax.set_title("Weekly Night Order Rate by Experiment Group (W9–W16)")
    ax.legend()
    p6 = fig_dir / "06_weekly_order_trends.png"
    fig.tight_layout()
    fig.savefig(p6, dpi=150)
    plt.close(fig)
    paths.append(str(p6))

    # 7. Baseline Balance SMD Plot
    bal_df = pd.DataFrame(balance_rows)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.barh(bal_df["label"], bal_df["abs_smd"], color="#0ea5e9")
    ax.axvline(0.10, color="#ef4444", linestyle="--", linewidth=1.2, label="|SMD| = 0.10 threshold")
    ax.set_xlabel("Absolute Standardized Mean Difference (|SMD|)")
    ax.set_title("Pre-Assignment Baseline Balance")
    ax.legend()
    p7 = fig_dir / "07_baseline_balance_smd.png"
    fig.tight_layout()
    fig.savefig(p7, dpi=150)
    plt.close(fig)
    paths.append(str(p7))

    return paths
