"""
City standardization and cross-table geographic consistency audit.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck
from src.audits.duplicate_checks import APPROVED_CITY_MAP


CANONICAL_CITIES = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}


def audit_cities(
    silver_dfs: Dict[str, pd.DataFrame],
) -> Tuple[Dict[str, Any], List[AuditCheck]]:
    """Verify city alias mapping and cross-table geographic consistency."""
    mapping_mismatches = 0
    unknown_cities = 0
    mapping_tables: Dict[str, List[Dict[str, Any]]] = {}

    for tname in ("orders", "refunds", "customers", "stores", "riders"):
        df = silver_dfs[tname]
        expected = df["city_raw"].astype(str).str.strip().str.lower().map(APPROVED_CITY_MAP)
        unk = int(expected.isna().sum())
        mm = int((df["city"].astype(str) != expected.astype(str)).sum())
        bad_dom = int((~df["city"].isin(CANONICAL_CITIES)).sum())
        unknown_cities += unk
        mapping_mismatches += mm + bad_dom

        vc = (
            df.groupby(["city_raw", "city"], dropna=False)
            .size()
            .reset_index(name="count")
        )
        mapping_tables[tname] = vc.to_dict(orient="records")

    # Cross-table geographic consistency for Silver base orders
    ord_df = silver_dfs["orders"]
    stores_df = silver_dfs["stores"][["store_id", "city"]].rename(columns={"city": "store_city"})
    riders_df = silver_dfs["riders"][["rider_id", "city"]].rename(columns={"city": "rider_city"})
    cust_df = silver_dfs["customers"][["customer_id", "city"]].rename(columns={"city": "cust_city"})

    m_store = ord_df.merge(stores_df, on="store_id", how="left")
    store_mismatch = int((m_store["city"] != m_store["store_city"]).sum())

    m_rider = ord_df.merge(riders_df, on="rider_id", how="left")
    rider_mismatch = int((m_rider["city"] != m_rider["rider_city"]).sum())

    m_cust = ord_df[~ord_df["is_test"]].merge(cust_df, on="customer_id", how="left")
    cust_mismatch = int((m_cust["city"] != m_cust["cust_city"]).sum())

    checks = [
        AuditCheck(
            check_id="CITY-001",
            category="City Standardization",
            description="All Silver city values match approved alias mapping and canonical 4-city domain",
            severity="HIGH",
            status="PASS" if (mapping_mismatches == 0 and unknown_cities == 0) else "FAIL",
            actual_value=f"mismatches={mapping_mismatches}, unknown={unknown_cities}",
            expected_condition="0 mapping mismatches and 0 unknown cities",
            discrepancy_count=mapping_mismatches + unknown_cities,
            evidence="orders, refunds, customers, stores, riders [city_raw, city]",
            recommended_action="None" if (mapping_mismatches + unknown_cities == 0) else "Fix city alias mapping",
        ),
        AuditCheck(
            check_id="CITY-002",
            category="City Standardization",
            description="Order city matches assigned store city and rider home city",
            severity="MEDIUM",
            status="PASS" if (store_mismatch == 0 and rider_mismatch == 0) else "WARNING",
            actual_value=f"store_mismatch={store_mismatch}, rider_mismatch={rider_mismatch}, cust_mismatch={cust_mismatch}",
            expected_condition="store_mismatch=0 and rider_mismatch=0",
            discrepancy_count=store_mismatch + rider_mismatch,
            evidence="silver.orders joined to stores/riders/customers",
            recommended_action="None" if (store_mismatch + rider_mismatch == 0) else "Investigate cross-city store/rider assignments",
        ),
    ]

    summary = {
        "mapping_mismatches": mapping_mismatches,
        "unknown_cities": unknown_cities,
        "mapping_tables": mapping_tables,
        "cross_table_geography": {
            "orders_total": int(len(ord_df)),
            "orders_vs_stores_mismatch": store_mismatch,
            "orders_vs_riders_mismatch": rider_mismatch,
            "prod_orders_checked_vs_customers": int(len(m_cust)),
            "prod_orders_vs_customers_mismatch": cust_mismatch,
        },
    }
    return summary, checks
