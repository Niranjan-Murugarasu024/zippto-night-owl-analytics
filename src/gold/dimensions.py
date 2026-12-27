"""
Core Entity Dimensions (`DimCity`, `DimCustomer`, `DimStore`, `DimRider`, `DimExperimentGroup`).
"""

from typing import Dict, Tuple
import pandas as pd

from src.gold.surrogate_keys import assign_surrogate_key, build_deterministic_key_map


def build_dimensions(
    silver_tables: Dict[str, pd.DataFrame],
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Dict[str, int]]]:
    """
    Build all 5 entity dimensions with deterministic surrogate keys.

    Returns (dimensions_dict, key_maps_dict).
    """
    # 1. DimCity — derived from union of canonical Silver cities
    all_cities = set()
    for tname in ("customers", "stores", "riders", "orders"):
        all_cities.update(silver_tables[tname]["city"].dropna().astype(str).unique())
    city_map = build_deterministic_key_map(all_cities)
    dim_city = pd.DataFrame(
        {
            "city_key": pd.Series([city_map[c] for c in sorted(city_map)], dtype="int64"),
            "city": pd.Series(sorted(city_map), dtype="string"),
        }
    )

    # 2. DimCustomer
    cust_src = silver_tables["customers"].sort_values("customer_id", kind="mergesort").reset_index(drop=True)
    cust_map = build_deterministic_key_map(cust_src["customer_id"])
    dim_customer = pd.DataFrame(
        {
            "customer_key": assign_surrogate_key(cust_src["customer_id"], cust_map),
            "customer_id": cust_src["customer_id"].astype("string"),
            "city_key": assign_surrogate_key(cust_src["city"], city_map),
            "city": cust_src["city"].astype("string"),
            "signup_date": cust_src["signup_date"],
        }
    )

    # 3. DimStore
    store_src = silver_tables["stores"].sort_values("store_id", kind="mergesort").reset_index(drop=True)
    store_map = build_deterministic_key_map(store_src["store_id"])
    dim_store = pd.DataFrame(
        {
            "store_key": assign_surrogate_key(store_src["store_id"], store_map),
            "store_id": store_src["store_id"].astype("string"),
            "city_key": assign_surrogate_key(store_src["city"], city_map),
            "city": store_src["city"].astype("string"),
            "night_enabled": store_src["night_enabled"].astype(bool),
        }
    )

    # 4. DimRider
    rider_src = silver_tables["riders"].sort_values("rider_id", kind="mergesort").reset_index(drop=True)
    rider_map = build_deterministic_key_map(rider_src["rider_id"])
    dim_rider = pd.DataFrame(
        {
            "rider_key": assign_surrogate_key(rider_src["rider_id"], rider_map),
            "rider_id": rider_src["rider_id"].astype("string"),
            "city_key": assign_surrogate_key(rider_src["city"], city_map),
            "city": rider_src["city"].astype("string"),
        }
    )

    # 5. DimExperimentGroup
    exp_groups = sorted(silver_tables["experiment_assignment"]["experiment_group"].dropna().astype(str).unique())
    exp_group_map = build_deterministic_key_map(exp_groups)
    dim_exp_group = pd.DataFrame(
        {
            "experiment_group_key": pd.Series([exp_group_map[g] for g in exp_groups], dtype="int64"),
            "experiment_group": pd.Series(exp_groups, dtype="string"),
        }
    )

    dims = {
        "DimCity": dim_city,
        "DimCustomer": dim_customer,
        "DimStore": dim_store,
        "DimRider": dim_rider,
        "DimExperimentGroup": dim_exp_group,
    }
    key_maps = {
        "city": city_map,
        "customer": cust_map,
        "store": store_map,
        "rider": rider_map,
        "experiment_group": exp_group_map,
    }
    return dims, key_maps
