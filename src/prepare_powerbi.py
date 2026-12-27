"""
Phase 8: Export Power BI-ready Star Schema tables to data/analytical/powerbi/
"""

from pathlib import Path
import pandas as pd

ROOT = Path(r"e:\Accio")
PROC_DIR = ROOT / "data" / "processed"
PBI_DIR = ROOT / "data" / "analytical" / "powerbi"
PBI_DIR.mkdir(parents=True, exist_ok=True)


def hour_band(h: int) -> str:
    if 0 <= h < 4:
        return "00-04 Night"
    if 4 <= h < 8:
        return "04-08 Early Morning"
    if 8 <= h < 12:
        return "08-12 Morning"
    if 12 <= h < 16:
        return "12-16 Afternoon"
    if 16 <= h < 20:
        return "16-20 Evening"
    return "20-24 Late Evening"


def main():
    orders = pd.read_parquet(PROC_DIR / "orders_delivered_cleaned.parquet")
    store_nights = pd.read_parquet(PROC_DIR / "store_nights.parquet")
    customers = pd.read_parquet(PROC_DIR / "customers.parquet")
    stores = pd.read_parquet(PROC_DIR / "stores.parquet")
    riders = pd.read_parquet(PROC_DIR / "riders.parquet")
    exp = pd.read_parquet(PROC_DIR / "experiment_assignment.parquet")
    rider_cost = pd.read_parquet(PROC_DIR / "cost_rider_by_hour.parquet")

    # 1. FactOrders
    fact_orders = orders[[
        "order_id", "customer_id", "store_id", "rider_id", "city", "experiment_group",
        "order_date_ist", "hour_ist", "week_num", "since_launch", "is_night", "day_night",
        "promo_code", "gmv", "refund_amount", "net_gmv", "discount", "delivery_fee",
        "net_revenue", "rider_cost_per_order", "packaging_cost",
        "variable_contribution_margin", "promised_minutes", "delivered_minutes",
        "is_on_time", "is_refunded"
    ]].copy()
    fact_orders["date_key"] = pd.to_datetime(fact_orders["order_date_ist"]).dt.strftime("%Y%m%d").astype(int)
    fact_orders.to_parquet(PBI_DIR / "FactOrders.parquet", index=False)

    # 2. FactStoreNightCosts
    fact_sn = store_nights.copy()
    fact_sn["date_key"] = pd.to_datetime(fact_sn["night_date"]).dt.strftime("%Y%m%d").astype(int)
    fact_sn["store_night_key"] = fact_sn["store_id"] + "_" + fact_sn["date_key"].astype(str)
    fact_sn.to_parquet(PBI_DIR / "FactStoreNightCosts.parquet", index=False)

    # 3. FactExperimentUsers
    since = orders[orders["since_launch"]]
    u_all = since.groupby("customer_id", as_index=False).agg(
        since_orders=("order_id", "count"),
        since_var_cm=("variable_contribution_margin", "sum"),
    )
    u_night = since[since["is_night"]].groupby("customer_id", as_index=False).agg(
        night_orders_since_launch=("order_id", "count"),
        night_var_cm=("variable_contribution_margin", "sum"),
    )
    fact_exp = exp.merge(customers[["customer_id", "city"]], on="customer_id", how="left")
    fact_exp = fact_exp.merge(u_all, on="customer_id", how="left").merge(u_night, on="customer_id", how="left")
    for c in ["since_orders", "since_var_cm", "night_orders_since_launch", "night_var_cm"]:
        fact_exp[c] = fact_exp[c].fillna(0)
    fact_exp.to_parquet(PBI_DIR / "FactExperimentUsers.parquet", index=False)

    # 4. Dimensions
    dates = pd.date_range("2026-08-03", "2026-11-23", freq="D")
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "date": dates.date,
        "week_num": ((dates - pd.Timestamp("2026-08-03")).days // 7) + 1,
        "is_since_launch": dates >= pd.Timestamp("2026-09-28"),
        "day_of_week": dates.day_name(),
    })
    dim_date.to_parquet(PBI_DIR / "DimDate.parquet", index=False)

    dim_time = rider_cost.rename(columns={"hour": "hour_ist"}).copy()
    dim_time["day_night"] = dim_time["hour_ist"].apply(lambda h: "Night" if h < 4 else "Day")
    dim_time["hour_band"] = dim_time["hour_ist"].apply(hour_band)
    dim_time.to_parquet(PBI_DIR / "DimTime.parquet", index=False)

    dim_city = pd.DataFrame({"city": sorted(stores["city"].unique())})
    dim_city.to_parquet(PBI_DIR / "DimCity.parquet", index=False)

    stores.to_parquet(PBI_DIR / "DimStore.parquet", index=False)
    customers.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left").to_parquet(
        PBI_DIR / "DimCustomer.parquet", index=False
    )
    riders.to_parquet(PBI_DIR / "DimRider.parquet", index=False)
    pd.DataFrame({"experiment_group": ["free_delivery", "control"]}).to_parquet(
        PBI_DIR / "DimExperimentGroup.parquet", index=False
    )
    print("Power BI star schema Parquet tables exported to", PBI_DIR)


if __name__ == "__main__":
    main()
