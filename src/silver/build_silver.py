"""
Main Stage 2 Silver Cleaning & Quality Validation Pipeline.

Executable via:
    python -m src.silver.build_silver
"""

import argparse
from datetime import datetime, timezone
import logging
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.silver.deduplication import deduplicate_orders
from src.silver.normalization import normalize_cities, standardize_orders_types
from src.silver.quality_checks import run_silver_quality_checks
from src.silver.readers import read_all_bronze_tables
from src.silver.referential_integrity import validate_referential_integrity
from src.silver.refund_processing import process_refunds
from src.silver.reporting import write_silver_reports
from src.silver.timestamp_processing import TARGET_TZ, normalize_timestamps_to_ist


DEFAULT_ROOT = Path(r"e:\Accio")


def _configure_logging(log_file: Optional[Path] = None) -> logging.Logger:
    logger = logging.getLogger("zippto.silver.build")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%SZ",
    )
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(formatter)
    logger.addHandler(sh)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(formatter)
        logger.addHandler(fh)

    return logger


def _write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, path, compression="snappy")


def run_silver_pipeline(
    project_root: Path = DEFAULT_ROOT,
    bronze_dir: Optional[Path] = None,
    silver_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute Stage 2 Silver cleaning, validation, and reconciliation."""
    project_root = Path(project_root)
    bronze_root = Path(bronze_dir) if bronze_dir is not None else project_root / "data" / "bronze"
    silver_root = Path(silver_dir) if silver_dir is not None else project_root / "data" / "silver"
    silver_root.mkdir(parents=True, exist_ok=True)

    logger = _configure_logging(silver_root / "metadata" / "silver_build.log")
    run_ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    logger.info("Silver build started | bronze_dir=%s | silver_dir=%s", bronze_root, silver_root)

    try:
        bronze_tables = read_all_bronze_tables(bronze_root)
    except Exception as exc:
        logger.exception("Failed to read Bronze inputs: %s", exc)
        return {"exit_code": 1, "error": str(exc)}

    bronze_counts = {name: int(len(df)) for name, df in bronze_tables.items()}
    logger.info("Loaded Bronze tables | counts=%s", bronze_counts)

    city_audit_all: List[Dict[str, Any]] = []
    unknown_city_frames: List[pd.DataFrame] = []

    # 1. Clean Dimension & Cost Tables
    # Customers
    cust_df, cust_bad_city, cust_city_audit = normalize_cities(bronze_tables["customers"], "customers")
    city_audit_all.extend(cust_city_audit)
    if not cust_bad_city.empty:
        unknown_city_frames.append(cust_bad_city)
    cust_df["customer_id"] = cust_df["customer_id"].astype("string")
    cust_df["signup_date"] = pd.to_datetime(cust_df["signup_date"], errors="raise").dt.date

    # Stores
    stores_df, stores_bad_city, stores_city_audit = normalize_cities(bronze_tables["stores"], "stores")
    city_audit_all.extend(stores_city_audit)
    if not stores_bad_city.empty:
        unknown_city_frames.append(stores_bad_city)
    stores_df["store_id"] = stores_df["store_id"].astype("string")
    stores_df["night_enabled"] = stores_df["night_enabled"].astype(bool)

    # Riders
    riders_df, riders_bad_city, riders_city_audit = normalize_cities(bronze_tables["riders"], "riders")
    city_audit_all.extend(riders_city_audit)
    if not riders_bad_city.empty:
        unknown_city_frames.append(riders_bad_city)
    riders_df["rider_id"] = riders_df["rider_id"].astype("string")

    # Experiment assignment
    exp_df = bronze_tables["experiment_assignment"].copy()
    exp_df["customer_id"] = exp_df["customer_id"].astype("string")
    exp_df["experiment_group"] = exp_df["experiment_group"].astype("string").str.strip().str.lower()
    exp_df["assigned_at_raw"] = exp_df["assigned_at"].astype("string")
    exp_df["assigned_at_ist"] = pd.to_datetime(exp_df["assigned_at"], errors="raise").dt.tz_localize(TARGET_TZ)

    # Cost rider by hour
    rider_cost_df = bronze_tables["cost_rider_by_hour"].copy()
    rider_cost_df["hour"] = pd.to_numeric(rider_cost_df["hour"], errors="raise").astype("int64")
    rider_cost_df["rider_cost_per_order"] = pd.to_numeric(
        rider_cost_df["rider_cost_per_order"], errors="raise"
    ).astype("float64")

    # Cost sheet
    cost_sheet_df = bronze_tables["cost_sheet"].copy()
    for col in ("gross_margin_on_goods", "packaging_cost_per_order", "night_store_cost_per_store_per_night_inr"):
        cost_sheet_df[col] = pd.to_numeric(cost_sheet_df[col], errors="raise").astype("float64")
    cost_sheet_df["notes"] = cost_sheet_df["notes"].astype("string")

    # 2. Clean Orders: Types -> Cities -> Timestamps -> 3-Stage Deduplication -> Refunds
    orders_typed = standardize_orders_types(bronze_tables["orders"])
    orders_city_ok, orders_bad_city, orders_city_audit = normalize_cities(orders_typed, "orders")
    city_audit_all.extend(orders_city_audit)
    if not orders_bad_city.empty:
        unknown_city_frames.append(orders_bad_city)

    orders_ts_ok, orders_bad_ts, timestamp_audit = normalize_timestamps_to_ist(orders_city_ok)

    resolved_orders, conflicting_orders_q, dedup_audit, dedup_summary = deduplicate_orders(orders_ts_ok)

    # Add explicit analytics eligibility flag (test records preserved, excluded from Gold analytics)
    resolved_orders["is_analytics_eligible"] = ~resolved_orders["is_test"]

    base_orders_df, refunds_df, orphan_refunds_df, refund_linkage_audit, refund_summary = process_refunds(resolved_orders)

    # 3. Referential Integrity Validation
    ri_quarantine_df, ri_audit = validate_referential_integrity(
        base_orders=base_orders_df,
        refunds=refunds_df,
        customers=cust_df,
        stores=stores_df,
        riders=riders_df,
        experiment_assignment=exp_df,
        orphan_refunds=orphan_refunds_df,
    )

    unknown_city_q = (
        pd.concat(unknown_city_frames, ignore_index=True)
        if unknown_city_frames
        else pd.DataFrame(columns=["city_raw", "_quarantine_reason", "_source_table", "_bronze_row_number"])
    )

    # 4. Write Silver & Quarantine Parquet Tables
    silver_tables = {
        "orders": base_orders_df,
        "refunds": refunds_df,
        "customers": cust_df,
        "stores": stores_df,
        "riders": riders_df,
        "experiment_assignment": exp_df,
        "cost_rider_by_hour": rider_cost_df,
        "cost_sheet": cost_sheet_df,
    }
    for name, df in silver_tables.items():
        _write_parquet(df, silver_root / name / f"{name}.parquet")

    quarantines = {
        "conflicting_order_ids": conflicting_orders_q,
        "invalid_timestamps": orders_bad_ts,
        "unknown_city_values": unknown_city_q,
        "referential_integrity_exceptions": ri_quarantine_df,
    }
    for qname, qdf in quarantines.items():
        _write_parquet(qdf, silver_root / "quarantine" / f"{qname}.parquet")

    # 5. Build Reconciliation Summary
    bronze_order_rows = bronze_counts["orders"]
    accounted_total = (
        len(orders_bad_city)
        + len(orders_bad_ts)
        + dedup_summary["stage_a_exact_duplicates_removed"]
        + dedup_summary["stage_b_normalized_duplicates_removed"]
        + len(conflicting_orders_q)
        + len(base_orders_df)
        + len(refunds_df)
        + len(orphan_refunds_df)
    )
    non_test_resolved = resolved_orders.loc[~resolved_orders["is_test"]]
    test_resolved = resolved_orders.loc[resolved_orders["is_test"]]

    reconciliation = {
        "bronze_counts": bronze_counts,
        "silver_counts": {k: int(len(v)) for k, v in silver_tables.items()},
        "quarantine_counts": {k: int(len(v)) for k, v in quarantines.items()},
        "orders_reconciliation": {
            "bronze_order_rows": bronze_order_rows,
            "unknown_city_quarantined": int(len(orders_bad_city)),
            "invalid_timestamp_quarantined": int(len(orders_bad_ts)),
            "stage_a_exact_duplicates_removed": dedup_summary["stage_a_exact_duplicates_removed"],
            "stage_b_normalized_duplicates_removed": dedup_summary["stage_b_normalized_duplicates_removed"],
            "stage_c_conflicting_rows_quarantined": int(len(conflicting_orders_q)),
            "stage_c_conflicting_order_ids": dedup_summary["stage_c_conflicting_order_ids"],
            "silver_base_orders_rows": int(len(base_orders_df)),
            "silver_refund_rows": int(len(refunds_df)),
            "orphan_refunds_quarantined": int(len(orphan_refunds_df)),
            "accounted_total": int(accounted_total),
            "balance_check_passed": bool(accounted_total == bronze_order_rows),
        },
        "test_and_status_reconciliation": {
            "raw_test_rows_in_bronze": int((bronze_tables["orders"]["is_test"] == True).sum()),
            "deduplicated_test_records": int(len(test_resolved)),
            "test_by_status": {str(k): int(v) for k, v in test_resolved["status"].value_counts().items()},
            "deduplicated_non_test_records": int(len(non_test_resolved)),
            "non_test_by_status": {str(k): int(v) for k, v in non_test_resolved["status"].value_counts().items()},
        },
    }

    # 6. Quality Contracts & Reports
    quality_report = run_silver_quality_checks(
        silver_dir=silver_root,
        tables=silver_tables,
        reconciliation=reconciliation,
        timestamp_audit=timestamp_audit,
        ri_audit=ri_audit,
        refund_summary=refund_summary,
    )

    write_silver_reports(
        silver_dir=silver_root,
        run_ts_utc=run_ts_utc,
        tables=silver_tables,
        quarantines=quarantines,
        reconciliation=reconciliation,
        quality_report=quality_report,
        timestamp_audit=timestamp_audit,
        city_audit=city_audit_all,
        dedup_audit=dedup_audit,
        refund_linkage_audit=refund_linkage_audit,
        ri_audit=ri_audit,
    )

    exit_code = 1 if quality_report["summary"]["FAIL"] > 0 else 0
    logger.info(
        "Silver build completed | status=%s | pass=%d | warn=%d | fail=%d | exit_code=%d",
        quality_report["overall_status"],
        quality_report["summary"]["PASS"],
        quality_report["summary"]["WARNING"],
        quality_report["summary"]["FAIL"],
        exit_code,
    )

    return {
        "exit_code": exit_code,
        "overall_status": quality_report["overall_status"],
        "reconciliation": reconciliation,
        "quality_report": quality_report,
        "timestamp_audit": timestamp_audit,
        "refund_summary": refund_summary,
        "ri_audit": ri_audit,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Zippto Night Owl — Stage 2 Silver Pipeline")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--bronze-dir", type=Path, default=None)
    parser.add_argument("--silver-dir", type=Path, default=None)
    args = parser.parse_args()
    res = run_silver_pipeline(
        project_root=args.root,
        bronze_dir=args.bronze_dir,
        silver_dir=args.silver_dir,
    )
    return int(res["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
