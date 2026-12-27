"""
FactRefunds builder — grain: 1 row per validated, analytics-eligible linked refund.
"""

from typing import Dict
import pandas as pd

from src.gold.fact_orders import LINEAGE_COLS
from src.gold.surrogate_keys import assign_surrogate_key


def build_fact_refunds(
    silver_refunds: pd.DataFrame,
    silver_orders: pd.DataFrame,
    key_maps: Dict[str, Dict[str, int]],
) -> pd.DataFrame:
    """Build FactRefunds preserving both refund date and original base-order date."""
    elig = silver_refunds.loc[
        (silver_refunds["is_analytics_eligible"] == True)
        & (silver_refunds["is_linked_to_base_order"] == True)
    ].copy().reset_index(drop=True)

    base_dates = silver_orders[["order_id", "created_at_ist"]].copy()
    base_dates["original_order_date_key"] = base_dates["created_at_ist"].dt.strftime("%Y%m%d").astype("int64")
    base_dates = base_dates[["order_id", "original_order_date_key"]]

    df = elig.merge(
        base_dates,
        left_on="original_order_id",
        right_on="order_id",
        how="left",
        validate="many_to_one",
    )
    if df["original_order_date_key"].isna().any():
        raise ValueError("Unlinked refund encountered while building FactRefunds")

    df["refund_date_key"] = df["refunded_at_ist"].dt.strftime("%Y%m%d").astype("int64")
    df["refund_time_key"] = df["refunded_at_ist"].dt.hour.astype("int64")
    df["customer_key"] = assign_surrogate_key(df["customer_id"], key_maps["customer"])
    df["store_key"] = assign_surrogate_key(df["store_id"], key_maps["store"])
    df["city_key"] = assign_surrogate_key(df["city"], key_maps["city"])

    cols = [
        "refund_id",
        "original_order_id",
        "refunded_at_ist",
        "refund_date_key",
        "refund_time_key",
        "original_order_date_key",
        "customer_key",
        "store_key",
        "city_key",
        "refund_amount",
        "gmv",
        "is_analytics_eligible",
        *[c for c in LINEAGE_COLS if c in df.columns],
    ]
    return df[cols].sort_values("refund_id", kind="mergesort").reset_index(drop=True)
