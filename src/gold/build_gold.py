"""
Main Stage 3 Gold Data Warehouse Orchestrator & CLI.

Usage:
    python -m src.gold.build_gold
"""

import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import shutil
import sys
from typing import Any, Dict, Optional
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.gold.date_dimension import build_dim_date
from src.gold.dimensions import build_dimensions
from src.gold.fact_cancelled_orders import build_fact_cancelled_orders
from src.gold.fact_experiment_user_week import build_fact_experiment_user_week
from src.gold.fact_experiment_users import build_fact_experiment_users
from src.gold.fact_orders import build_fact_orders
from src.gold.fact_refunds import build_fact_refunds
from src.gold.fact_store_night_costs import build_fact_store_night_costs
from src.gold.readers import read_all_silver_tables
from src.gold.reporting import write_gold_reports
from src.gold.time_dimension import build_dim_time
from src.gold.validation import validate_gold_outputs


DEFAULT_ROOT = Path(r"e:\Accio")


def _configure_logging(log_file: Optional[Path] = None) -> logging.Logger:
    logger = logging.getLogger("zippto.gold.build")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s", datefmt="%Y-%m-%dT%H:%M:%SZ")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger


def _write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), path, compression="snappy")


def _load_prior_fingerprints(det_path: Path) -> Dict[str, str]:
    if not det_path.is_file():
        return {}
    try:
        payload = json.loads(det_path.read_text(encoding="utf-8"))
        return payload.get("current_fingerprints", {})
    except (OSError, json.JSONDecodeError):
        return {}


def run_gold_pipeline(
    project_root: Path = DEFAULT_ROOT,
    silver_dir: Optional[Path] = None,
    gold_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute Stage 3 Gold build with staged writes and independent validation."""
    project_root = Path(project_root)
    silver_root = Path(silver_dir) if silver_dir is not None else project_root / "data" / "silver"
    gold_root = Path(gold_dir) if gold_dir is not None else project_root / "data" / "gold"
    gold_root.mkdir(parents=True, exist_ok=True)

    logger = _configure_logging(gold_root / "metadata" / "gold_build.log")
    run_ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    logger.info("Gold build started | silver_dir=%s | gold_dir=%s", silver_root, gold_root)

    try:
        silver_tables = read_all_silver_tables(silver_root)
    except Exception as exc:
        logger.exception("Failed to read Silver inputs: %s", exc)
        return {"exit_code": 1, "error": str(exc)}

    prior_fps = _load_prior_fingerprints(gold_root / "audit" / "gold_determinism_validation.json")
    staging_root = gold_root / "_staging"
    if staging_root.exists():
        shutil.rmtree(staging_root)
    staging_root.mkdir(parents=True, exist_ok=True)

    try:
        # 1. Dimensions
        min_d = min(
            silver_tables["orders"]["created_at_ist"].dt.date.min(),
            silver_tables["refunds"]["refunded_at_ist"].dt.date.min(),
        )
        max_d = max(
            silver_tables["orders"]["created_at_ist"].dt.date.max(),
            silver_tables["refunds"]["refunded_at_ist"].dt.date.max(),
        )
        dim_date = build_dim_date(min_d, max_d)
        dim_time = build_dim_time()
        entity_dims, key_maps = build_dimensions(silver_tables)
        dims = {"DimDate": dim_date, "DimTime": dim_time, **entity_dims}

        # 2. Facts
        fact_orders = build_fact_orders(
            silver_tables["orders"],
            silver_tables["refunds"],
            silver_tables["cost_rider_by_hour"],
            silver_tables["cost_sheet"],
            key_maps,
        )
        fact_refunds = build_fact_refunds(
            silver_tables["refunds"],
            silver_tables["orders"],
            key_maps,
        )
        fact_cancelled = build_fact_cancelled_orders(silver_tables["orders"], key_maps)
        fact_exp_users = build_fact_experiment_users(
            silver_tables["experiment_assignment"],
            silver_tables["customers"],
            fact_orders,
            key_maps,
        )
        fact_exp_week = build_fact_experiment_user_week(
            silver_tables["experiment_assignment"],
            fact_orders,
            dim_date,
            key_maps,
        )
        fact_store_nights = build_fact_store_night_costs(
            dims["DimStore"],
            dim_date,
            silver_tables["cost_sheet"],
        )
        facts = {
            "FactOrders": fact_orders,
            "FactRefunds": fact_refunds,
            "FactCancelledOrders": fact_cancelled,
            "FactExperimentUsers": fact_exp_users,
            "FactExperimentUserWeek": fact_exp_week,
            "FactStoreNightCosts": fact_store_nights,
        }

        # 3. Write to staging & run independent validation
        for dname, df in dims.items():
            _write_parquet(df, staging_root / "dimensions" / f"{dname}.parquet")
        for fname, df in facts.items():
            _write_parquet(df, staging_root / "facts" / f"{fname}.parquet")

        validation = validate_gold_outputs(staging_root, silver_tables)
        curr_fps = validation["fingerprints"]
        det_match = (bool(prior_fps) and prior_fps == curr_fps)
        determinism_info = {
            "has_prior_build": bool(prior_fps),
            "matches_prior_build": det_match if prior_fps else None,
            "prior_fingerprints": prior_fps,
            "current_fingerprints": curr_fps,
        }

        if validation["summary"]["FAIL"] > 0:
            shutil.rmtree(staging_root, ignore_errors=True)
            logger.error("Gold validation failed: %s", validation["summary"])
            return {"exit_code": 1, "validation": validation}

        # 4. Promote staged directories to gold_root
        for sub in ("dimensions", "facts"):
            dest = gold_root / sub
            if dest.exists():
                shutil.rmtree(dest)
            shutil.move(str(staging_root / sub), str(dest))
        shutil.rmtree(staging_root, ignore_errors=True)

        # 5. Write audit and metadata reports
        write_gold_reports(gold_root, run_ts_utc, dims, facts, validation, determinism_info)

        logger.info(
            "Gold build completed | status=%s | pass=%d | warn=%d | fail=%d | det_match=%s",
            validation["overall_status"],
            validation["summary"]["PASS"],
            validation["summary"]["WARNING"],
            validation["summary"]["FAIL"],
            determinism_info["matches_prior_build"],
        )
        return {
            "exit_code": 0,
            "overall_status": validation["overall_status"],
            "validation": validation,
            "determinism": determinism_info,
        }

    except Exception as exc:
        shutil.rmtree(staging_root, ignore_errors=True)
        logger.exception("Gold build failed: %s", exc)
        return {"exit_code": 1, "error": str(exc)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Zippto Night Owl — Stage 3 Gold Pipeline")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--silver-dir", type=Path, default=None)
    parser.add_argument("--gold-dir", type=Path, default=None)
    args = parser.parse_args()
    res = run_gold_pipeline(project_root=args.root, silver_dir=args.silver_dir, gold_dir=args.gold_dir)
    return int(res["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
