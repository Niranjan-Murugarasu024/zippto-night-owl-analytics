"""
Zippto Night Owl — Stage 6 Phase 2: Non-Destructive Power BI Preparation Layer.

Reads exclusively from immutable `data/gold/` and `outputs/stage5_experiment_analysis/`
and writes Power BI-ready Parquet tables to `data/powerbi_prep/`.
"""

import json
from pathlib import Path
from typing import Any, Dict
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


DEFAULT_ROOT = Path(r"e:\Accio")


def _write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), path, compression="snappy")


def build_powerbi_prep_layer(project_root: Path = DEFAULT_ROOT) -> Dict[str, Any]:
    project_root = Path(project_root)
    gold_dir = project_root / "data" / "gold"
    s5_dir = project_root / "outputs" / "stage5_experiment_analysis"
    prep_dir = project_root / "data" / "powerbi_prep"
    prep_dir.mkdir(parents=True, exist_ok=True)

    dim_cust = pd.read_parquet(gold_dir / "dimensions" / "DimCustomer.parquet")
    fact_orders = pd.read_parquet(gold_dir / "facts" / "FactOrders.parquet")
    fact_cancelled = pd.read_parquet(gold_dir / "facts" / "FactCancelledOrders.parquet")
    feu = pd.read_parquet(gold_dir / "facts" / "FactExperimentUsers.parquet")
    feuw = pd.read_parquet(gold_dir / "facts" / "FactExperimentUserWeek.parquet")

    # Enhancement A: Add validated customer_key to FactExperimentUserWeek
    feuw_prep = feuw.merge(
        dim_cust[["customer_id", "customer_key"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )
    if len(feuw_prep) != len(feuw):
        raise RuntimeError(f"Row count changed in FactExperimentUserWeek: {len(feuw_prep)} != {len(feuw)}")
    if feuw_prep["customer_key"].isna().any():
        raise RuntimeError("Unmatched or null customer_key in FactExperimentUserWeek")
    feuw_prep["customer_key"] = feuw_prep["customer_key"].astype("int64")

    # Place customer_key cleanly after customer_id
    cols_wk = ["customer_id", "customer_key"] + [c for c in feuw_prep.columns if c not in ("customer_id", "customer_key")]
    feuw_prep = feuw_prep[cols_wk]
    _write_parquet(feuw_prep, prep_dir / "FactExperimentUserWeek.parquet")

    # Enhancement B: Independently derive both delivered-only and any-order (delivered + cancelled) flags
    ord_post = fact_orders.merge(
        feu[["customer_id", "assigned_at_ist"]],
        on="customer_id",
        how="inner",
    )
    ord_post = ord_post.loc[ord_post["created_at_ist"] >= ord_post["assigned_at_ist"]]
    delivered_custs = set(ord_post["customer_id"].astype(str))

    canc_post = fact_cancelled.merge(
        feu[["customer_id", "assigned_at_ist"]],
        on="customer_id",
        how="inner",
    )
    canc_post = canc_post.loc[canc_post["created_at_ist"] >= canc_post["assigned_at_ist"]]
    cancelled_custs = set(canc_post["customer_id"].astype(str))

    derived_delivered_flag = feu["customer_id"].astype(str).isin(delivered_custs)
    derived_any_order_flag = feu["customer_id"].astype(str).isin(delivered_custs | cancelled_custs)
    count_flag = (feu["post_assignment_total_orders"] > 0).astype(bool)

    if not bool((derived_delivered_flag == count_flag).all()):
        raise RuntimeError(
            "Derived post-assignment delivered order flag disagrees with post_assignment_total_orders > 0"
        )

    feu_prep = feu.copy()
    feu_prep["has_any_post_assignment_delivered_order"] = derived_delivered_flag.astype(bool)
    feu_prep["has_any_post_assignment_order"] = derived_any_order_flag.astype(bool)
    _write_parquet(feu_prep, prep_dir / "FactExperimentUsers.parquet")

    # Stage 5 analytical results tables (4 separate grains, slicer-independent)
    s5_tables = {
        "Stage5PrimaryResult": s5_dir / "primary_metric_result.csv",
        "Stage5SecondaryResults": s5_dir / "secondary_metrics_report.csv",
        "Stage5EconomicResults": s5_dir / "economic_impact_report.csv",
        "Stage5WeeklyResults": s5_dir / "weekly_experiment_results.csv",
    }
    s5_counts: Dict[str, int] = {}
    for tname, csv_path in s5_tables.items():
        df_s5 = pd.read_csv(csv_path)
        _write_parquet(df_s5, prep_dir / f"{tname}.parquet")
        s5_counts[tname] = int(len(df_s5))

    summary = {
        "FactExperimentUserWeek_rows": int(len(feuw_prep)),
        "FactExperimentUserWeek_null_customer_key": int(feuw_prep["customer_key"].isna().sum()),
        "FactExperimentUsers_rows": int(len(feu_prep)),
        "FactExperimentUsers_delivered_active": int(feu_prep["has_any_post_assignment_delivered_order"].sum()),
        "FactExperimentUsers_delivered_zero": int((~feu_prep["has_any_post_assignment_delivered_order"]).sum()),
        "FactExperimentUsers_any_order_active": int(feu_prep["has_any_post_assignment_order"].sum()),
        "FactExperimentUsers_any_order_zero": int((~feu_prep["has_any_post_assignment_order"]).sum()),
        "FactExperimentUsers_cancelled_only": int((feu_prep["has_any_post_assignment_order"] & ~feu_prep["has_any_post_assignment_delivered_order"]).sum()),
        "stage5_tables": s5_counts,
        "status": "PASS",
    }
    (prep_dir / "prep_validation.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = build_powerbi_prep_layer()
    print(json.dumps(res, indent=2))
