"""
FactCancelledOrders builder — grain: 1 row per analytics-eligible, non-test CANCELLED order.
"""

from typing import Dict
import pandas as pd

from src.gold.business_rules import LAUNCH_TS_IST, classify_day_part
from src.gold.fact_orders import LINEAGE_COLS
from src.gold.surrogate_keys import assign_surrogate_key


def build_fact_cancelled_orders(
    silver_orders: pd.DataFrame,
    key_maps: Dict[str, Dict[str, int]],
) -> pd.DataFrame:
    """Build FactCancelledOrders excluding test records and delivered/refund rows."""
    mask = (
        (silver_orders["status"] == "CANCELLED")
        & (silver_orders["is_test"] == False)
        & (silver_orders["is_analytics_eligible"] == True)
    )
    df = silver_orders.loc[mask].copy().reset_index(drop=True)

    df["date_key"] = df["created_at_ist"].dt.strftime("%Y%m%d").astype("int64")
    df["order_hour"] = df["created_at_ist"].dt.hour.astype("int64")
    df["time_key"] = df["order_hour"]
    df["day_part"] = df["order_hour"].map(classify_day_part).astype("string")
    df["is_since_launch"] = (df["created_at_ist"] >= LAUNCH_TS_IST).astype(bool)

    df["city_key"] = assign_surrogate_key(df["city"], key_maps["city"])
    df["customer_key"] = assign_surrogate_key(df["customer_id"], key_maps["customer"])
    df["store_key"] = assign_surrogate_key(df["store_id"], key_maps["store"])
    df["rider_key"] = assign_surrogate_key(df["rider_id"], key_maps["rider"])

    cols = [
        "order_id", "customer_id", "store_id", "rider_id",
        "date_key", "time_key", "city_key", "customer_key", "store_key", "rider_key",
        "created_at_ist", "order_hour", "day_part", "is_since_launch",
        "promised_minutes", "status", "source_system",
        "gmv", "discount", "delivery_fee",
        "is_test", "is_analytics_eligible",
        *[c for c in LINEAGE_COLS if c in df.columns],
    ]
    return df[cols].sort_values("order_id", kind="mergesort").reset_index(drop=True)
