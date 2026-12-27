"""
Phase 2.7: Reproducible Data Cleaning & Standardization Pipeline
Reads raw files from e:\Accio (read-only), applies audited cleaning rules,
and writes cleaned datasets to data/processed/ and audit metrics to outputs/cleaning_audit.json.
"""

import json
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"e:\Accio")
PROC_DIR = ROOT / "data" / "processed"
OUT_DIR = ROOT / "outputs"
PROC_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

CITY_MAP = {
    "Bengaluru": "Bengaluru",
    "bengaluru ": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram",
    "Hyderabad": "Hyderabad",
    "hyderabad ": "Hyderabad",
    "Hyd": "Hyderabad",
}

LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00")


def main():
    orders_raw = pd.read_csv(ROOT / "orders.csv", low_memory=False)
    customers = pd.read_csv(ROOT / "customers.csv", low_memory=False)
    stores = pd.read_csv(ROOT / "stores.csv", low_memory=False)
    riders = pd.read_csv(ROOT / "riders.csv", low_memory=False)
    exp = pd.read_csv(ROOT / "experiment_assignment.csv", low_memory=False)
    rider_cost = pd.read_csv(ROOT / "cost_rider_by_hour.csv", low_memory=False)
    with open(ROOT / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    audit = {"raw_orders_rows": int(len(orders_raw))}

    df = orders_raw.copy()

    # 1. City standardization
    unmapped_cities = set(df["city"].unique()) - set(CITY_MAP.keys())
    if unmapped_cities:
        raise ValueError(f"Unmapped city values found: {unmapped_cities}")
    df["city_raw"] = df["city"]
    df["city"] = df["city"].map(CITY_MAP)
    audit["city_standardized_rows"] = int((df["city_raw"] != df["city"]).sum())
    audit["city_mapping_counts"] = (
        df.groupby(["city_raw", "city"]).size().reset_index(name="row_count").to_dict(orient="records")
    )

    # 2. UTC -> IST timestamp normalization
    # Explicit UTC rows: source_system == 'legacy_pos' and created_at ends with 'Z'
    is_utc = df["created_at"].astype(str).str.endswith("Z")
    audit["raw_utc_rows"] = int(is_utc.sum())
    audit["raw_ist_rows"] = int((~is_utc).sum())

    parsed_naive = pd.to_datetime(
        df["created_at"].astype(str).str.replace("Z", "", regex=False),
        format="mixed",
    )
    df["created_at_ist"] = parsed_naive.where(
        ~is_utc, parsed_naive + pd.Timedelta(hours=5, minutes=30)
    )
    df["was_utc"] = is_utc

    # 3. Deduplication on order_id
    # Prefer 'app' over 'legacy_pos' if both exist, and canonical city spelling (already standardized)
    df["_src_rank"] = df["source_system"].map({"app": 0, "legacy_pos": 1}).fillna(2)
    df = df.sort_values(["order_id", "_src_rank", "created_at_ist"]).reset_index(drop=True)

    dup_mask = df.duplicated(subset=["order_id"], keep="first")
    audit["duplicate_order_rows_removed"] = int(dup_mask.sum())
    audit["duplicates_removed_by_status"] = df.loc[dup_mask, "status"].value_counts().to_dict()
    df = df.loc[~dup_mask].drop(columns=["_src_rank"]).reset_index(drop=True)
    audit["after_dedup_rows"] = int(len(df))

    # 4. Exclude test orders (is_test == True)
    test_mask = df["is_test"] == True
    audit["test_rows_removed"] = int(test_mask.sum())
    audit["test_rows_removed_by_status"] = df.loc[test_mask, "status"].value_counts().to_dict()
    df = df.loc[~test_mask].reset_index(drop=True)
    audit["after_test_removal_rows"] = int(len(df))

    # 5. Separate Refunds, Cancelled, and Delivered orders
    refunds_df = df[df["status"] == "REFUNDED"].copy()
    refunds_df["base_order_id"] = refunds_df["order_id"].str.replace("-R", "", regex=False)
    refunds_df["refund_amount"] = refunds_df["gmv"].abs()
    refunds_df = refunds_df.rename(
        columns={"order_id": "refund_id", "created_at_ist": "refunded_at_ist"}
    )

    cancelled_df = df[df["status"] == "CANCELLED"].copy()
    delivered_df = df[df["status"] == "DELIVERED"].copy()

    audit["cleaned_delivered_orders"] = int(len(delivered_df))
    audit["cleaned_refund_rows"] = int(len(refunds_df))
    audit["cleaned_cancelled_rows"] = int(len(cancelled_df))

    # 6. Enrich delivered orders with refunds, time features, SLA, and unit economics
    refund_agg = (
        refunds_df.groupby("base_order_id", as_index=False)
        .agg(refund_amount=("refund_amount", "sum"), refund_count=("refund_id", "count"))
    )
    delivered_df = delivered_df.merge(
        refund_agg, left_on="order_id", right_on="base_order_id", how="left"
    ).drop(columns=["base_order_id"])
    delivered_df["refund_amount"] = delivered_df["refund_amount"].fillna(0.0)
    delivered_df["refund_count"] = delivered_df["refund_count"].fillna(0).astype(int)
    delivered_df["is_refunded"] = delivered_df["refund_count"] > 0
    delivered_df["net_gmv"] = delivered_df["gmv"] - delivered_df["refund_amount"]

    # Time features in IST
    delivered_df["order_date_ist"] = delivered_df["created_at_ist"].dt.date
    delivered_df["hour_ist"] = delivered_df["created_at_ist"].dt.hour
    delivered_df["is_night"] = (delivered_df["hour_ist"] >= 0) & (delivered_df["hour_ist"] < 4)
    delivered_df["day_night"] = np.where(delivered_df["is_night"], "Night", "Day")
    delivered_df["since_launch"] = delivered_df["created_at_ist"] >= LAUNCH_TS_IST

    # Week number (Week 1 starts 2026-08-03 00:00:00 IST)
    week1_start = pd.Timestamp("2026-08-03 00:00:00")
    delivered_df["week_num"] = (
        ((delivered_df["created_at_ist"] - week1_start).dt.days // 7) + 1
    ).astype(int)

    # On-time delivery
    delivered_df["is_on_time"] = delivered_df["delivered_minutes"] <= delivered_df["promised_minutes"]

    # Unit economics (order-level variable components)
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pkg_cost = float(cost_sheet["packaging_cost_per_order"])
    delivered_df = delivered_df.merge(
        rider_cost, left_on="hour_ist", right_on="hour", how="left"
    ).drop(columns=["hour"])
    delivered_df["packaging_cost"] = pkg_cost
    # Net revenue = 22% of (Net GMV - discount) + delivery_fee
    delivered_df["net_revenue"] = (
        gm_rate * (delivered_df["net_gmv"] - delivered_df["discount"])
        + delivered_df["delivery_fee"]
    )
    delivered_df["variable_contribution_margin"] = (
        delivered_df["net_revenue"]
        - delivered_df["rider_cost_per_order"]
        - delivered_df["packaging_cost"]
    )

    # Join experiment group
    delivered_df = delivered_df.merge(
        exp[["customer_id", "experiment_group"]], on="customer_id", how="left"
    )

    # 7. Build complete Store-Nights table (16 night-enabled stores x 56 nights = 896 rows)
    night_stores = stores[stores["night_enabled"] == True].copy()
    night_dates = pd.date_range("2026-09-28", "2026-11-22", freq="D").date
    store_nights = (
        night_stores[["store_id", "city"]]
        .assign(key=1)
        .merge(pd.DataFrame({"night_date": night_dates, "key": 1}), on="key")
        .drop(columns=["key"])
    )
    store_night_orders = (
        delivered_df[delivered_df["since_launch"] & delivered_df["is_night"]]
        .groupby(["store_id", "order_date_ist"], as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            refund_amount=("refund_amount", "sum"),
            net_gmv=("net_gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            variable_cm=("variable_contribution_margin", "sum"),
        )
        .rename(columns={"order_date_ist": "night_date"})
    )
    store_nights = store_nights.merge(
        store_night_orders, on=["store_id", "night_date"], how="left"
    )
    for c in [
        "night_orders", "gmv", "refund_amount", "net_gmv", "discount",
        "delivery_fee", "net_revenue", "rider_cost", "packaging_cost", "variable_cm"
    ]:
        store_nights[c] = store_nights[c].fillna(0.0)
    store_nights["night_orders"] = store_nights["night_orders"].astype(int)
    store_nights["night_store_cost"] = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    store_nights["total_cm"] = store_nights["variable_cm"] - store_nights["night_store_cost"]

    audit["store_nights_total"] = int(len(store_nights))
    audit["store_nights_zero_orders"] = int((store_nights["night_orders"] == 0).sum())
    audit["total_night_store_cost_inr"] = float(store_nights["night_store_cost"].sum())

    # Save processed datasets (Parquet + CSV for key tables)
    delivered_df.to_parquet(PROC_DIR / "orders_delivered_cleaned.parquet", index=False)
    refunds_df.to_parquet(PROC_DIR / "refunds_cleaned.parquet", index=False)
    cancelled_df.to_parquet(PROC_DIR / "orders_cancelled_cleaned.parquet", index=False)
    store_nights.to_parquet(PROC_DIR / "store_nights.parquet", index=False)

    # Also save clean dimensions
    customers.to_parquet(PROC_DIR / "customers.parquet", index=False)
    stores.to_parquet(PROC_DIR / "stores.parquet", index=False)
    riders.to_parquet(PROC_DIR / "riders.parquet", index=False)
    exp.to_parquet(PROC_DIR / "experiment_assignment.parquet", index=False)
    rider_cost.to_parquet(PROC_DIR / "cost_rider_by_hour.parquet", index=False)

    (OUT_DIR / "cleaning_audit.json").write_text(json.dumps(audit, indent=2, default=str), encoding="utf-8")
    print("Cleaning pipeline complete. Audit summary:")
    print(json.dumps({k: v for k, v in audit.items() if k != "city_mapping_counts"}, indent=2))


if __name__ == "__main__":
    main()
