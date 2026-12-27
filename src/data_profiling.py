"""
Phase 1.3, 1.4 & Phase 2: Comprehensive Dataset Profiling & Data Quality Audit
Inspects every dataset completely using pandas and outputs structured diagnostics
to outputs/profiling_summary.json for downstream reporting and cleaning.
"""

import json
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"e:\Accio")
OUT_DIR = ROOT / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def check_string_issues(series: pd.Series) -> dict:
    if series.dtype != object and not pd.api.types.is_string_dtype(series):
        return {"nulls": int(series.isna().sum()), "empty_str": 0, "whitespace_only": 0}
    nulls = int(series.isna().sum())
    non_null = series.dropna().astype(str)
    empty_str = int((non_null == "").sum())
    ws_only = int(((non_null.str.strip() == "") & (non_null != "")).sum())
    return {"nulls": nulls, "empty_str": empty_str, "whitespace_only": ws_only}


def main():
    orders = pd.read_csv(ROOT / "orders.csv", low_memory=False)
    customers = pd.read_csv(ROOT / "customers.csv", low_memory=False)
    stores = pd.read_csv(ROOT / "stores.csv", low_memory=False)
    riders = pd.read_csv(ROOT / "riders.csv", low_memory=False)
    exp = pd.read_csv(ROOT / "experiment_assignment.csv", low_memory=False)
    rider_cost = pd.read_csv(ROOT / "cost_rider_by_hour.csv", low_memory=False)
    with open(ROOT / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    summary = {}

    # 1. Basic shapes & missingness
    for name, df in [
        ("orders", orders),
        ("customers", customers),
        ("stores", stores),
        ("riders", riders),
        ("experiment_assignment", exp),
        ("cost_rider_by_hour", rider_cost),
    ]:
        missing = {col: check_string_issues(df[col]) for col in df.columns}
        exact_dups = int(df.duplicated().sum())
        summary[name] = {
            "rows": int(len(df)),
            "cols": int(len(df.columns)),
            "exact_duplicate_rows": exact_dups,
            "missing": missing,
        }

    # 2. Orders deep dive
    summary["orders"]["unique_order_id"] = int(orders["order_id"].nunique())
    summary["orders"]["duplicate_order_id_rows"] = int(orders["order_id"].duplicated(keep=False).sum())
    summary["orders"]["extra_duplicate_order_id_rows"] = int(orders["order_id"].duplicated(keep="first").sum())

    # Check if duplicate order_ids are exact row duplicates or differing rows
    dup_ids = orders[orders["order_id"].duplicated(keep=False)]
    summary["orders"]["dup_order_id_exact_match_count"] = int(dup_ids.duplicated(keep="first").sum())
    summary["orders"]["dup_order_id_diff_rows"] = int(
        dup_ids["order_id"].nunique()
        - dup_ids.drop_duplicates().groupby("order_id").size().eq(1).sum()
    )

    # Categorical distributions in orders
    summary["orders"]["status_counts"] = orders["status"].value_counts(dropna=False).to_dict()
    summary["orders"]["source_system_counts"] = orders["source_system"].value_counts(dropna=False).to_dict()
    summary["orders"]["is_test_counts"] = orders["is_test"].value_counts(dropna=False).to_dict()
    summary["orders"]["promo_code_counts"] = orders["promo_code"].value_counts(dropna=False).to_dict()
    summary["orders"]["city_raw_counts"] = orders["city"].value_counts(dropna=False).to_dict()

    # Check test orders beyond is_test
    summary["orders"]["test_customer_id_like"] = int(
        orders["customer_id"].astype(str).str.contains("test", case=False, na=False).sum()
    )
    summary["orders"]["test_order_id_like"] = int(
        orders["order_id"].astype(str).str.contains("test", case=False, na=False).sum()
    )

    # Timestamp format inspection
    has_t_z = orders["created_at"].astype(str).str.endswith("Z")
    has_t = orders["created_at"].astype(str).str.contains("T", regex=False)
    has_plus = orders["created_at"].astype(str).str.contains(r"\+", regex=True)
    summary["orders"]["created_at_endswith_Z"] = int(has_t_z.sum())
    summary["orders"]["created_at_has_T"] = int(has_t.sum())
    summary["orders"]["created_at_has_plus"] = int(has_plus.sum())
    summary["orders"]["source_vs_Z_crosstab"] = pd.crosstab(
        orders["source_system"].fillna("NULL"), has_t_z
    ).to_dict()

    # Refunds inspection
    refund_rows = orders[orders["status"] == "REFUNDED"]
    summary["orders"]["refund_rows_count"] = int(len(refund_rows))
    summary["orders"]["refund_id_endswith_R"] = int(
        refund_rows["order_id"].astype(str).str.endswith("-R").sum()
    )
    summary["orders"]["refund_base_ids_in_orders"] = int(
        refund_rows["order_id"].astype(str).str.replace("-R", "", regex=False).isin(orders["order_id"]).sum()
    )
    summary["orders"]["neg_gmv_non_refund"] = int(
        ((orders["gmv"] < 0) & (orders["status"] != "REFUNDED")).sum()
    )
    summary["orders"]["pos_gmv_refund"] = int(
        ((orders["gmv"] >= 0) & (orders["status"] == "REFUNDED")).sum()
    )

    # Numerical min/max on orders
    num_cols = ["gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]
    summary["orders"]["numeric_stats"] = {
        c: {
            "min": float(orders[c].min()) if orders[c].notna().any() else None,
            "max": float(orders[c].max()) if orders[c].notna().any() else None,
            "mean": float(orders[c].mean()) if orders[c].notna().any() else None,
        }
        for c in num_cols
    }

    # Customers, stores, riders, experiment_assignment checks
    summary["customers"]["unique_customer_id"] = int(customers["customer_id"].nunique())
    summary["customers"]["city_counts"] = customers["city"].value_counts(dropna=False).to_dict()
    summary["customers"]["signup_min"] = str(customers["signup_date"].min())
    summary["customers"]["signup_max"] = str(customers["signup_date"].max())

    summary["experiment_assignment"]["unique_customer_id"] = int(exp["customer_id"].nunique())
    summary["experiment_assignment"]["group_counts"] = exp["experiment_group"].value_counts(dropna=False).to_dict()
    summary["experiment_assignment"]["assigned_at_counts"] = exp["assigned_at"].value_counts(dropna=False).to_dict()

    # Referential integrity
    summary["referential_integrity"] = {
        "orders_cust_not_in_customers": int((~orders["customer_id"].isin(customers["customer_id"])).sum()),
        "orders_store_not_in_stores": int((~orders["store_id"].isin(stores["store_id"])).sum()),
        "orders_rider_not_in_riders": int((~orders["rider_id"].isin(riders["rider_id"])).sum()),
        "orders_cust_not_in_exp": int((~orders["customer_id"].isin(exp["customer_id"])).sum()),
        "exp_cust_not_in_customers": int((~exp["customer_id"].isin(customers["customer_id"])).sum()),
        "customers_not_in_exp": int((~customers["customer_id"].isin(exp["customer_id"])).sum()),
        "exp_users_with_zero_orders": int((~exp["customer_id"].isin(orders["customer_id"])).sum()),
    }

    out_path = OUT_DIR / "profiling_summary.json"
    out_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
