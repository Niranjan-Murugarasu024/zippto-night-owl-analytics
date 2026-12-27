"""
FactStoreNightCosts builder — grain: 1 row per night-enabled store per operational night.
"""

import pandas as pd


def build_fact_store_night_costs(
    dim_store: pd.DataFrame,
    dim_date: pd.DataFrame,
    silver_cost_sheet: pd.DataFrame,
) -> pd.DataFrame:
    """Build fixed store-night cost fact across all operational nights (even zero-order nights)."""
    night_stores = dim_store.loc[dim_store["night_enabled"] == True, [
        "store_key", "store_id", "city_key", "night_enabled"
    ]].copy()

    op_nights = dim_date.loc[dim_date["is_experiment_period"] == True, [
        "date", "date_key"
    ]].sort_values("date", kind="mergesort").reset_index(drop=True)
    op_nights = op_nights.rename(columns={"date": "night_date"})
    op_nights["operational_night_number"] = (op_nights.index + 1).astype("int64")

    fixed_cost = float(silver_cost_sheet["night_store_cost_per_store_per_night_inr"].iloc[0])

    out = night_stores.assign(_k=1).merge(op_nights.assign(_k=1), on="_k").drop(columns=["_k"])
    out["fixed_store_night_cost"] = pd.Series(fixed_cost, index=out.index, dtype="float64")

    cols = [
        "store_key", "store_id", "city_key",
        "night_date", "date_key", "operational_night_number",
        "night_enabled", "fixed_store_night_cost",
    ]
    return out[cols].sort_values(["night_date", "store_id"], kind="mergesort").reset_index(drop=True)
