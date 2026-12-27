"""
Deterministic CSV exporter for Q01-Q12 and analytical mart views.
"""

from pathlib import Path
from typing import Dict, List, Tuple
import duckdb
import pandas as pd


QUESTION_VIEWS: List[Tuple[str, str, str]] = [
    ("Q01", "mart.vw_q01_delivered_orders", "Q01_delivered_orders.csv"),
    ("Q02", "mart.vw_q02_city_net_gmv", "Q02_city_net_gmv.csv"),
    ("Q03", "mart.vw_q03_night_order_share", "Q03_night_order_share.csv"),
    ("Q04", "mart.vw_q04_night_day_aov", "Q04_night_day_aov.csv"),
    ("Q05", "mart.vw_q05_on_time_delivery", "Q05_on_time_delivery.csv"),
    ("Q06", "mart.vw_q06_contribution_margin", "Q06_contribution_margin.csv"),
    ("Q07", "mart.vw_q07_city_night_profitability", "Q07_city_night_profitability.csv"),
    ("Q08", "mart.vw_q08_night_repeat_customers", "Q08_night_repeat_customers.csv"),
    ("Q09", "mart.vw_q09_refund_rate", "Q09_refund_rate.csv"),
    ("Q10", "mart.vw_q10_duplicate_orders", "Q10_duplicate_orders.csv"),
    ("Q11", "mart.vw_q11_utc_timestamp_records", "Q11_utc_timestamp_records.csv"),
    ("Q12", "mart.vw_q12_experiment_night_orders", "Q12_experiment_night_orders.csv"),
]

ANALYTICAL_VIEWS: List[Tuple[str, str]] = [
    ("mart.vw_city_performance", "city_performance.csv"),
    ("mart.vw_daypart_performance", "daypart_performance.csv"),
    ("mart.vw_hourly_performance", "hourly_performance.csv"),
    ("mart.vw_weekly_performance", "weekly_performance.csv"),
    ("mart.vw_refund_performance", "refund_performance.csv"),
    ("mart.vw_experiment_descriptives", "experiment_descriptives.csv"),
]


def export_query_results(
    con: duckdb.DuckDBPyConnection,
    out_dir: Path,
) -> Dict[str, pd.DataFrame]:
    """Export Q01-Q12 and reusable analytical views to CSV."""
    qr_dir = out_dir / "query_results"
    exp_dir = out_dir / "exports"
    qr_dir.mkdir(parents=True, exist_ok=True)
    exp_dir.mkdir(parents=True, exist_ok=True)

    results: Dict[str, pd.DataFrame] = {}
    for qid, view_name, filename in QUESTION_VIEWS:
        df = con.execute(f"SELECT * FROM {view_name}").fetchdf()
        df.to_csv(qr_dir / filename, index=False)
        results[qid] = df

    for view_name, filename in ANALYTICAL_VIEWS:
        df = con.execute(f"SELECT * FROM {view_name}").fetchdf()
        df.to_csv(exp_dir / filename, index=False)

    return results
