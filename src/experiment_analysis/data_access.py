"""
Read-only data access for Stage 5 Experiment Analysis.

Reads canonical Gold Parquet tables (preserving exact Asia/Kolkata timezone
metadata) and optionally cross-checks row counts against Stage 4 DuckDB.
Never modifies upstream data.
"""

from pathlib import Path
from typing import Dict
import duckdb
import pandas as pd


def load_experiment_datasets(
    project_root: Path,
    gold_dir: Path | None = None,
    db_path: Path | None = None,
) -> Dict[str, pd.DataFrame]:
    """Load Gold experiment, order, customer, date, and store-night-cost tables."""
    project_root = Path(project_root)
    g_root = Path(gold_dir) if gold_dir is not None else project_root / "data" / "gold"
    wh_db = Path(db_path) if db_path is not None else project_root / "data" / "warehouse" / "zippto_analytics.duckdb"

    tables = {
        "fact_experiment_users": pd.read_parquet(g_root / "facts" / "FactExperimentUsers.parquet"),
        "fact_experiment_user_week": pd.read_parquet(g_root / "facts" / "FactExperimentUserWeek.parquet"),
        "fact_orders": pd.read_parquet(g_root / "facts" / "FactOrders.parquet"),
        "dim_customer": pd.read_parquet(g_root / "dimensions" / "DimCustomer.parquet"),
        "dim_date": pd.read_parquet(g_root / "dimensions" / "DimDate.parquet"),
        "dim_experiment_group": pd.read_parquet(g_root / "dimensions" / "DimExperimentGroup.parquet"),
        "fact_store_night_costs": pd.read_parquet(g_root / "facts" / "FactStoreNightCosts.parquet"),
    }

    if gold_dir is None and wh_db.is_file():
        con = duckdb.connect(str(wh_db), read_only=True)
        try:
            db_feu = con.execute("SELECT COUNT(*) FROM src_gold.fact_experiment_users").fetchone()[0]
            if int(db_feu) != len(tables["fact_experiment_users"]):
                raise RuntimeError(
                    f"DuckDB src_gold.fact_experiment_users ({db_feu}) != Parquet ({len(tables['fact_experiment_users'])})"
                )
        finally:
            con.close()

    return tables
