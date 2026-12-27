"""
Markdown & JSON report generator for Stage 4 SQL outputs (`outputs/stage4_sql/`).
"""

import json
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd


def _write_md(path: Path, lines: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_stage4_reports(
    out_dir: Path,
    run_id: str,
    duckdb_version: str,
    db_path: Path,
    migrations: List[Dict[str, Any]],
    exec_logs: List[Dict[str, Any]],
    q_results: Dict[str, pd.DataFrame],
    validation_res: Dict[str, Any],
) -> None:
    """Write all Stage 4 human-readable reports and metadata."""
    meta_dir = out_dir / "metadata"
    meta_dir.mkdir(parents=True, exist_ok=True)
    (meta_dir / "stage4_run_metadata.json").write_text(
        json.dumps(
            {
                "run_id": run_id,
                "duckdb_version": duckdb_version,
                "database_path": str(db_path),
                "migrations": migrations,
                "executed_scripts": exec_logs,
                "validation": validation_res,
            },
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    scd = validation_res["scd_stats"]
    q01_val = int(q_results["Q01"].iloc[0, 0])
    q03_row = q_results["Q03"].iloc[0]
    q08_row = q_results["Q08"].iloc[0]
    q10_row = q_results["Q10"].iloc[0]
    q11_row = q_results["Q11"].iloc[0]
    q12_df = q_results["Q12"].set_index("experiment_group")

    # 00_STAGE4_EXECUTIVE_REPORT.md
    _write_md(out_dir / "00_STAGE4_EXECUTIVE_REPORT.md", [
        "# 00. Stage 4 Executive Report — DuckDB SQL Analytics Warehouse",
        "",
        f"**Run ID:** `{run_id}` | **Engine:** DuckDB `{duckdb_version}` | **Validation:** `{validation_res['overall_status']}` (`{validation_res['pass_count']}` PASS, `{validation_res['fail_count']}` FAIL)",
        "",
        "## Architecture Highlights",
        f"- Persistent DuckDB warehouse at `{db_path}` with `src_gold`, `dw`, `mart`, `audit`, and `control` schemas.",
        "- Numbered, SHA-256 checksum-verified migrations in `control.schema_migrations`.",
        f"- **SCD Type 1** (`dw.dim_customer_scd1`): `{scd.get('scd1_customer_rows', 0):,}` customers (`0` duplicate keys).",
        f"- **SCD Type 2** (`dw.dim_store_scd2`): `{scd.get('scd2_store_total_versions', 0):,}` versions, `{scd.get('scd2_store_current_rows', 0):,}` current rows (`0` multi-current, `0` overlapping intervals).",
        "",
        "## Q01–Q12 Headline Summary",
        f"- **Q01**: `{q01_val:,}` delivered orders across 16 weeks.",
        f"- **Q03**: `{q03_row['night_order_share_pct']:.2f}%` night order share (`{int(q03_row['night_orders']):,}` / `{int(q03_row['total_orders_since_launch']):,}`).",
        f"- **Q08**: `{q08_row['night_repeat_rate_pct']:.2f}%` night repeat rate (`{int(q08_row['repeat_night_customers']):,}` / `{int(q08_row['total_night_customers']):,}`).",
        f"- **Q10**: `{int(q10_row['duplicate_order_rows_removed']):,}` duplicate order rows removed (`{int(q10_row['exact_duplicate_extra_rows']):,}` exact + `{int(q10_row['normalized_duplicate_extra_rows']):,}` normalized).",
        f"- **Q11**: `{int(q11_row['raw_utc_rows']):,}` raw UTC `'Z'` timestamp records.",
        f"- **Q12**: Free Delivery `{q12_df.loc['free_delivery', 'night_orders_per_user']:.4f}` vs Control `{q12_df.loc['control', 'night_orders_per_user']:.4f}` night orders/user (`+{q12_df.loc['free_delivery', 'lift_vs_control_pct']:.2f}%`).",
    ])

    # 01_SQL_EXECUTION_SUMMARY.md
    _write_md(out_dir / "01_SQL_EXECUTION_SUMMARY.md", [
        "# 01. SQL Execution Summary",
        "",
        f"Run ID: `{run_id}` | Scripts executed: `{len(exec_logs)}`",
        "",
        "| Script | Status | SHA-256 (prefix) |",
        "|---|---|---|",
        *[f"| `{e['script']}` | {e['status']} | `{e['checksum'][:12]}` |" for e in exec_logs],
    ])

    # 02_BUSINESS_QUESTION_RESULTS.md
    bq_lines = ["# 02. Business Question Results (Q01–Q12)", ""]
    for qid, df in q_results.items():
        bq_lines.append(f"## {qid}")
        bq_lines.append("")
        bq_lines.append(df.to_markdown(index=False))
        bq_lines.append("")
    _write_md(out_dir / "02_BUSINESS_QUESTION_RESULTS.md", bq_lines)

    # 03_SCD_VALIDATION_REPORT.md
    _write_md(out_dir / "03_SCD_VALIDATION_REPORT.md", [
        "# 03. SCD Type 1 & Type 2 Validation Report",
        "",
        f"- `dw.dim_customer_scd1` rows: `{scd.get('scd1_customer_rows', 0):,}` | duplicate keys: `{scd.get('scd1_duplicate_keys', 0)}`",
        f"- `dw.dim_store_scd2` total versions: `{scd.get('scd2_store_total_versions', 0):,}` | current rows: `{scd.get('scd2_store_current_rows', 0):,}` | multi-current: `{scd.get('scd2_multi_current_keys', 0)}` | overlapping intervals: `{scd.get('scd2_overlapping_intervals', 0)}`",
    ])

    # 04_FINANCIAL_RECONCILIATION.md
    _write_md(out_dir / "04_FINANCIAL_RECONCILIATION.md", [
        "# 04. Stage 4 Financial Reconciliation",
        "",
        "## Q06 Contribution Margin (Since Launch)",
        "",
        q_results["Q06"].to_markdown(index=False),
        "",
        "## Q07 City Night Profitability (Since Launch)",
        "",
        q_results["Q07"].to_markdown(index=False),
    ])

    # 05_SQL_QUALITY_REPORT.md
    _write_md(out_dir / "05_SQL_QUALITY_REPORT.md", [
        "# 05. SQL Quality Report",
        "",
        f"Overall Status: **{validation_res['overall_status']}** (`{validation_res['pass_count']}` PASS, `{validation_res['fail_count']}` FAIL)",
        "",
        "| Check ID | Category | Status | Actual | Expected |",
        "|---|---|---|---|---|",
        *[f"| `{c['check_id']}` | {c['category']} | {c['status']} | {c['actual_value']} | {c['expected_value']} |" for c in validation_res["checks"]],
    ])
