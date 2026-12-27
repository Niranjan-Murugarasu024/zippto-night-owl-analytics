"""
FactOrders builder — grain: 1 row per analytics-eligible, non-test DELIVERED base order.
"""

from typing import Dict
import pandas as pd

from src.gold.business_rules import (
    LAUNCH_TS_IST,
    NIGHT_END_HOUR,
    classify_day_part,
    classify_time_band,
)
from src.gold.financial_calculations import (
    compute_net_gmv,
    compute_net_revenue,
    compute_variable_cm,
)
from src.gold.surrogate_keys import assign_surrogate_key


LINEAGE_COLS = [
    "_source_file",
    "_ingestion_timestamp_utc",
    "_source_file_hash",
    "_ingestion_batch_id",
    "_bronze_row_number",
]


def build_fact_orders(
    silver_orders: pd.DataFrame,
    silver_refunds: pd.DataFrame,
    silver_rider_cost: pd.DataFrame,
    silver_cost_sheet: pd.DataFrame,
    key_maps: Dict[str, Dict[str, int]],
) -> pd.DataFrame:
    """Build FactOrders from Silver delivered orders and pre-aggregated refunds."""
    eligible_mask = (
        (silver_orders["status"] == "DELIVERED")
        & (silver_orders["is_test"] == False)
        & (silver_orders["is_analytics_eligible"] == True)
    )
    df = silver_orders.loc[eligible_mask].copy().reset_index(drop=True)

    # Pre-aggregate eligible linked refunds by original_order_id (prevents grain multiplication)
    ref_elig = silver_refunds.loc[
        (silver_refunds["is_analytics_eligible"] == True)
        & (silver_refunds["is_linked_to_base_order"] == True)
    ]
    ref_agg = (
        ref_elig.groupby("original_order_id", as_index=False)
        .agg(
            refund_amount=("refund_amount", "sum"),
            refund_transaction_count=("refund_id", "count"),
        )
    )

    df = df.merge(ref_agg, left_on="order_id", right_on="original_order_id", how="left")
    if "original_order_id" in df.columns:
        df = df.drop(columns=["original_order_id"])
    df["refund_amount"] = df["refund_amount"].fillna(0.0).astype("float64")
    df["refund_transaction_count"] = df["refund_transaction_count"].fillna(0).astype("int64")

    # Temporal attributes in Asia/Kolkata
    df["order_date"] = df["created_at_ist"].dt.date
    df["date_key"] = df["created_at_ist"].dt.strftime("%Y%m%d").astype("int64")
    df["order_hour"] = df["created_at_ist"].dt.hour.astype("int64")
    df["time_key"] = df["order_hour"]
    df["is_night_order"] = (df["order_hour"] < NIGHT_END_HOUR).astype(bool)
    df["day_part"] = df["order_hour"].map(classify_day_part).astype("string")
    df["time_band"] = df["order_hour"].map(classify_time_band).astype("string")
    df["is_since_launch"] = (df["created_at_ist"] >= LAUNCH_TS_IST).astype(bool)

    # Operational attributes
    df["on_time_flag"] = (
        df["delivered_minutes"].notna() & (df["delivered_minutes"] <= df["promised_minutes"])
    ).astype(bool)

    # Surrogate keys
    df["city_key"] = assign_surrogate_key(df["city"], key_maps["city"])
    df["customer_key"] = assign_surrogate_key(df["customer_id"], key_maps["customer"])
    df["store_key"] = assign_surrogate_key(df["store_id"], key_maps["store"])
    df["rider_key"] = assign_surrogate_key(df["rider_id"], key_maps["rider"])

    # Hourly rider cost lookup (validate unique hour mapping)
    rc = silver_rider_cost[["hour", "rider_cost_per_order"]].rename(
        columns={"hour": "order_hour", "rider_cost_per_order": "rider_cost"}
    )
    if rc["order_hour"].duplicated().any():
        raise ValueError("Duplicate hour rows in Silver cost_rider_by_hour")
    df = df.merge(rc, on="order_hour", how="left", validate="many_to_one")
    if df["rider_cost"].isna().any():
        raise ValueError("Missing rider_cost for one or more order hours")
    df["rider_cost"] = df["rider_cost"].astype("float64")

    # Cost sheet assumptions
    gm_rate = float(silver_cost_sheet["gross_margin_on_goods"].iloc[0])
    pkg_cost = float(silver_cost_sheet["packaging_cost_per_order"].iloc[0])
    df["packaging_cost"] = pd.Series(pkg_cost, index=df.index, dtype="float64")

    # Financial calculations
    df["net_gmv"] = compute_net_gmv(df["gmv"], df["refund_amount"])
    df["net_revenue"] = compute_net_revenue(df["net_gmv"], df["discount"], df["delivery_fee"], gm_rate)
    df["variable_contribution_margin"] = compute_variable_cm(
        df["net_revenue"], df["rider_cost"], df["packaging_cost"]
    )

    cols = [
        "order_id", "customer_id", "store_id", "rider_id",
        "date_key", "time_key", "city_key", "customer_key", "store_key", "rider_key",
        "created_at_ist", "order_date", "order_hour", "day_part", "time_band",
        "is_night_order", "is_since_launch",
        "promised_minutes", "delivered_minutes", "on_time_flag", "status", "source_system",
        "is_test", "is_analytics_eligible",
        "gmv", "refund_amount", "refund_transaction_count", "net_gmv",
        "discount", "delivery_fee", "net_revenue",
        "rider_cost", "packaging_cost", "variable_contribution_margin",
        *[c for c in LINEAGE_COLS if c in df.columns],
    ]
    return df[cols].sort_values("order_id", kind="mergesort").reset_index(drop=True)
