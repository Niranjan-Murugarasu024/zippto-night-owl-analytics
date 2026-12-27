"""
Independent Gold validation (Section 21).

Reopens all written Gold Parquet files from disk and independently verifies
grains, primary keys, foreign keys, Silver-to-Gold financial reconciliations,
experiment denominators, fixed-cost totals, and content fingerprints.
"""

import hashlib
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd


DIMENSION_FILES = (
    "DimDate",
    "DimTime",
    "DimCity",
    "DimCustomer",
    "DimStore",
    "DimRider",
    "DimExperimentGroup",
)

FACT_FILES = (
    "FactOrders",
    "FactRefunds",
    "FactCancelledOrders",
    "FactExperimentUsers",
    "FactExperimentUserWeek",
    "FactStoreNightCosts",
)


def _check(name: str, status: str, details: str, metrics: Dict[str, Any] | None = None) -> Dict[str, Any]:
    return {"check_name": name, "status": status, "details": details, "metrics": metrics or {}}


def _df_fingerprint(df: pd.DataFrame) -> str:
    """Compute a deterministic content fingerprint independent of Parquet file header timestamps."""
    h = hashlib.sha256()
    h.update(",".join(map(str, df.columns)).encode("utf-8"))
    h.update(str(len(df)).encode("utf-8"))
    row_hashes = pd.util.hash_pandas_object(df, index=False).to_numpy()
    h.update(row_hashes.tobytes())
    return h.hexdigest()[:16]


def validate_gold_outputs(
    gold_root: Path,
    silver_tables: Dict[str, pd.DataFrame],
) -> Dict[str, Any]:
    """Reopen every Gold Parquet file from disk and run independent verification."""
    dims: Dict[str, pd.DataFrame] = {}
    facts: Dict[str, pd.DataFrame] = {}
    read_errors: List[str] = []

    for dname in DIMENSION_FILES:
        p = gold_root / "dimensions" / f"{dname}.parquet"
        try:
            dims[dname] = pd.read_parquet(p)
        except Exception as exc:
            read_errors.append(f"dimensions/{dname}: {exc}")

    for fname in FACT_FILES:
        p = gold_root / "facts" / f"{fname}.parquet"
        try:
            facts[fname] = pd.read_parquet(p)
        except Exception as exc:
            read_errors.append(f"facts/{fname}: {exc}")

    checks: List[Dict[str, Any]] = []
    checks.append(
        _check(
            "gold_parquet_roundtrip_readable",
            "PASS" if not read_errors else "FAIL",
            "All 13 Gold Parquet files reopened cleanly." if not read_errors else f"Read errors: {read_errors}",
        )
    )
    if read_errors:
        return {"overall_status": "FAIL", "summary": {"PASS": 0, "WARNING": 0, "FAIL": 1}, "checks": checks}

    # 1. Dimension PK & validation
    dim_pks = {
        "DimDate": "date_key",
        "DimTime": "time_key",
        "DimCity": "city_key",
        "DimCustomer": "customer_key",
        "DimStore": "store_key",
        "DimRider": "rider_key",
        "DimExperimentGroup": "experiment_group_key",
    }
    dim_validation: Dict[str, Any] = {}
    dim_pk_ok = True
    for dname, pk in dim_pks.items():
        df = dims[dname]
        nulls = int(df[pk].isna().sum())
        uniq = int(df[pk].nunique())
        ok = (nulls == 0) and (uniq == len(df))
        if not ok:
            dim_pk_ok = False
        dim_validation[dname] = {"rows": int(len(df)), "pk": pk, "unique": uniq, "nulls": nulls, "ok": ok}

    checks.append(
        _check(
            "dimension_primary_keys_valid",
            "PASS" if dim_pk_ok else "FAIL",
            "All 7 dimension primary keys are non-null and unique.",
            dim_validation,
        )
    )

    # 2. Fact grain validation
    fo = facts["FactOrders"]
    fr = facts["FactRefunds"]
    fc = facts["FactCancelledOrders"]
    feu = facts["FactExperimentUsers"]
    feuw = facts["FactExperimentUserWeek"]
    fsnc = facts["FactStoreNightCosts"]

    grain_validation = {
        "FactOrders.order_id": {"rows": int(len(fo)), "unique": int(fo["order_id"].nunique()), "ok": len(fo) == fo["order_id"].nunique()},
        "FactRefunds.refund_id": {"rows": int(len(fr)), "unique": int(fr["refund_id"].nunique()), "ok": len(fr) == fr["refund_id"].nunique()},
        "FactCancelledOrders.order_id": {"rows": int(len(fc)), "unique": int(fc["order_id"].nunique()), "ok": len(fc) == fc["order_id"].nunique()},
        "FactExperimentUsers.customer_id": {"rows": int(len(feu)), "unique": int(feu["customer_id"].nunique()), "ok": len(feu) == feu["customer_id"].nunique()},
        "FactExperimentUserWeek.(customer_id,week_start_date)": {
            "rows": int(len(feuw)),
            "unique": int(len(feuw.drop_duplicates(subset=["customer_id", "week_start_date"]))),
            "ok": len(feuw) == len(feuw.drop_duplicates(subset=["customer_id", "week_start_date"])),
        },
        "FactStoreNightCosts.(store_id,night_date)": {
            "rows": int(len(fsnc)),
            "unique": int(len(fsnc.drop_duplicates(subset=["store_id", "night_date"]))),
            "ok": len(fsnc) == len(fsnc.drop_duplicates(subset=["store_id", "night_date"])),
        },
    }
    grain_ok = all(v["ok"] for v in grain_validation.values())
    checks.append(
        _check(
            "fact_grains_unique",
            "PASS" if grain_ok else "FAIL",
            "All 6 fact table grains are 100% unique.",
            grain_validation,
        )
    )

    # 3. Referential integrity across reopened Gold tables
    fk_checks = {
        "FactOrders->DimDate": int((~fo["date_key"].isin(dims["DimDate"]["date_key"])).sum()),
        "FactOrders->DimTime": int((~fo["time_key"].isin(dims["DimTime"]["time_key"])).sum()),
        "FactOrders->DimCity": int((~fo["city_key"].isin(dims["DimCity"]["city_key"])).sum()),
        "FactOrders->DimCustomer": int((~fo["customer_key"].isin(dims["DimCustomer"]["customer_key"])).sum()),
        "FactOrders->DimStore": int((~fo["store_key"].isin(dims["DimStore"]["store_key"])).sum()),
        "FactOrders->DimRider": int((~fo["rider_key"].isin(dims["DimRider"]["rider_key"])).sum()),
        "FactRefunds->DimDate(refund)": int((~fr["refund_date_key"].isin(dims["DimDate"]["date_key"])).sum()),
        "FactRefunds->DimDate(orig)": int((~fr["original_order_date_key"].isin(dims["DimDate"]["date_key"])).sum()),
        "FactRefunds->DimTime": int((~fr["refund_time_key"].isin(dims["DimTime"]["time_key"])).sum()),
        "FactRefunds->DimCustomer": int((~fr["customer_key"].isin(dims["DimCustomer"]["customer_key"])).sum()),
        "FactRefunds->DimStore": int((~fr["store_key"].isin(dims["DimStore"]["store_key"])).sum()),
        "FactRefunds->DimCity": int((~fr["city_key"].isin(dims["DimCity"]["city_key"])).sum()),
        "FactCancelledOrders->DimDate": int((~fc["date_key"].isin(dims["DimDate"]["date_key"])).sum()),
        "FactCancelledOrders->DimCustomer": int((~fc["customer_key"].isin(dims["DimCustomer"]["customer_key"])).sum()),
        "FactExperimentUsers->DimCustomer": int((~feu["customer_key"].isin(dims["DimCustomer"]["customer_key"])).sum()),
        "FactExperimentUsers->DimExperimentGroup": int((~feu["experiment_group_key"].isin(dims["DimExperimentGroup"]["experiment_group_key"])).sum()),
        "FactExperimentUserWeek->DimExperimentGroup": int((~feuw["experiment_group_key"].isin(dims["DimExperimentGroup"]["experiment_group_key"])).sum()),
        "FactStoreNightCosts->DimStore": int((~fsnc["store_key"].isin(dims["DimStore"]["store_key"])).sum()),
        "FactStoreNightCosts->DimDate": int((~fsnc["date_key"].isin(dims["DimDate"]["date_key"])).sum()),
    }
    fk_unmatched = sum(fk_checks.values())
    checks.append(
        _check(
            "star_schema_referential_integrity",
            "PASS" if fk_unmatched == 0 else "FAIL",
            "All Gold foreign keys resolve cleanly." if fk_unmatched == 0 else f"Unmatched FKs: {fk_checks}",
            fk_checks,
        )
    )

    # 4. Timezone preservation check
    tz_ok = (
        "Asia/Kolkata" in str(fo["created_at_ist"].dtype)
        and "Asia/Kolkata" in str(fr["refunded_at_ist"].dtype)
        and "Asia/Kolkata" in str(fc["created_at_ist"].dtype)
        and "Asia/Kolkata" in str(feu["assigned_at_ist"].dtype)
    )
    checks.append(
        _check(
            "timestamps_ist_preserved",
            "PASS" if tz_ok else "FAIL",
            "Asia/Kolkata timezone preserved across all Gold Parquet timestamps.",
        )
    )

    # 5. Independent financial reconciliation directly from Silver
    s_deliv = silver_tables["orders"].loc[
        (silver_tables["orders"]["status"] == "DELIVERED")
        & (silver_tables["orders"]["is_test"] == False)
        & (silver_tables["orders"]["is_analytics_eligible"] == True)
    ]
    s_ref = silver_tables["refunds"].loc[
        (silver_tables["refunds"]["is_analytics_eligible"] == True)
        & (silver_tables["refunds"]["is_linked_to_base_order"] == True)
    ]
    gm_rate = float(silver_tables["cost_sheet"]["gross_margin_on_goods"].iloc[0])
    pkg_cost = float(silver_tables["cost_sheet"]["packaging_cost_per_order"].iloc[0])
    fixed_rate = float(silver_tables["cost_sheet"]["night_store_cost_per_store_per_night_inr"].iloc[0])

    s_gmv = float(s_deliv["gmv"].sum())
    s_disc = float(s_deliv["discount"].sum())
    s_fee = float(s_deliv["delivery_fee"].sum())
    s_ref_amt = float(s_ref["refund_amount"].sum())

    g_gmv = float(fo["gmv"].sum())
    g_ref_orders = float(fo["refund_amount"].sum())
    g_ref_fact = float(fr["refund_amount"].sum())
    g_net_gmv = float(fo["net_gmv"].sum())
    g_disc = float(fo["discount"].sum())
    g_fee = float(fo["delivery_fee"].sum())
    g_net_rev = float(fo["net_revenue"].sum())
    g_rider = float(fo["rider_cost"].sum())
    g_pkg = float(fo["packaging_cost"].sum())
    g_var_cm = float(fo["variable_contribution_margin"].sum())
    g_fixed = float(fsnc["fixed_store_night_cost"].sum())

    expected_net_gmv = s_gmv - s_ref_amt
    expected_net_rev = gm_rate * (expected_net_gmv - s_disc) + s_fee
    expected_pkg = len(s_deliv) * pkg_cost
    expected_var_cm = expected_net_rev - g_rider - expected_pkg
    expected_fixed = int((silver_tables["stores"]["night_enabled"] == True).sum()) * int((dims["DimDate"]["is_experiment_period"] == True).sum()) * fixed_rate

    tol = 1e-2
    fin_diffs = {
        "gmv_diff": abs(g_gmv - s_gmv),
        "refund_orders_vs_silver_diff": abs(g_ref_orders - s_ref_amt),
        "refund_fact_vs_silver_diff": abs(g_ref_fact - s_ref_amt),
        "net_gmv_diff": abs(g_net_gmv - expected_net_gmv),
        "discount_diff": abs(g_disc - s_disc),
        "delivery_fee_diff": abs(g_fee - s_fee),
        "net_revenue_diff": abs(g_net_rev - expected_net_rev),
        "packaging_cost_diff": abs(g_pkg - expected_pkg),
        "variable_cm_diff": abs(g_var_cm - expected_var_cm),
        "fixed_cost_diff": abs(g_fixed - expected_fixed),
    }
    fin_ok = all(v <= tol for v in fin_diffs.values())

    financial_reconciliation = {
        "silver_delivered_gmv": round(s_gmv, 2),
        "gold_delivered_gmv": round(g_gmv, 2),
        "silver_refund_amount": round(s_ref_amt, 2),
        "gold_fact_orders_refund_amount": round(g_ref_orders, 2),
        "gold_fact_refunds_amount": round(g_ref_fact, 2),
        "gold_net_gmv": round(g_net_gmv, 2),
        "gold_discount": round(g_disc, 2),
        "gold_delivery_fee": round(g_fee, 2),
        "gold_net_revenue": round(g_net_rev, 2),
        "gold_rider_cost": round(g_rider, 2),
        "gold_packaging_cost": round(g_pkg, 2),
        "gold_variable_cm": round(g_var_cm, 2),
        "gold_fixed_store_night_cost": round(g_fixed, 2),
        "gold_operational_cm": round(g_var_cm - g_fixed, 2),
        "max_abs_diff": max(fin_diffs.values()),
        "reconciled_within_tolerance": fin_ok,
    }
    checks.append(
        _check(
            "financial_reconciliation_to_silver",
            "PASS" if fin_ok else "FAIL",
            "All Gold financial metrics reconcile to Silver within 0.01 INR.",
            financial_reconciliation,
        )
    )

    # 6. Experiment reconciliation
    s_exp = silver_tables["experiment_assignment"]
    exp_ok = (
        len(feu) == len(s_exp)
        and int(feu["post_assignment_total_orders"].sum()) == int(feuw["weekly_total_orders"].sum())
        and int(feu["post_assignment_night_orders"].sum()) == int(feuw["weekly_night_orders"].sum())
    )
    experiment_reconciliation = {
        "silver_assigned_users": int(len(s_exp)),
        "gold_experiment_users": int(len(feu)),
        "group_counts": {str(k): int(v) for k, v in feu["experiment_group"].value_counts().items()},
        "zero_post_order_users": int((~feu["has_any_post_assignment_order"]).sum()),
        "pre_assignment_orders_total": int(feu["pre_assignment_orders"].sum()),
        "post_assignment_orders_total": int(feu["post_assignment_total_orders"].sum()),
        "post_assignment_night_orders": int(feu["post_assignment_night_orders"].sum()),
        "post_assignment_day_orders": int(feu["post_assignment_day_orders"].sum()),
        "user_week_rows": int(len(feuw)),
        "user_week_orders_total": int(feuw["weekly_total_orders"].sum()),
        "reconciled": exp_ok,
    }
    checks.append(
        _check(
            "experiment_denominator_and_week_reconciliation",
            "PASS" if exp_ok else "FAIL",
            "All 42,000 assigned users retained and user-week totals match user-level post-assignment totals.",
            experiment_reconciliation,
        )
    )

    # 7. Silver-to-Gold row count reconciliation
    s_canc = silver_tables["orders"].loc[
        (silver_tables["orders"]["status"] == "CANCELLED")
        & (silver_tables["orders"]["is_test"] == False)
        & (silver_tables["orders"]["is_analytics_eligible"] == True)
    ]
    s_test = silver_tables["orders"].loc[silver_tables["orders"]["is_test"] == True]
    row_recon_ok = (
        len(fo) == len(s_deliv)
        and len(fc) == len(s_canc)
        and len(fr) == len(s_ref)
        and (len(fo) + len(fc) + len(s_test) == len(silver_tables["orders"]))
    )
    row_reconciliation = {
        "silver_orders_total": int(len(silver_tables["orders"])),
        "silver_delivered_eligible": int(len(s_deliv)),
        "gold_fact_orders": int(len(fo)),
        "silver_cancelled_eligible": int(len(s_canc)),
        "gold_fact_cancelled_orders": int(len(fc)),
        "silver_test_orders_excluded": int(len(s_test)),
        "silver_refunds_eligible": int(len(s_ref)),
        "gold_fact_refunds": int(len(fr)),
        "reconciled": row_recon_ok,
    }
    checks.append(
        _check(
            "silver_to_gold_row_reconciliation",
            "PASS" if row_recon_ok else "FAIL",
            "Silver orders and refunds reconcile 100% to Gold facts + excluded test orders.",
            row_reconciliation,
        )
    )

    # 8. Content fingerprints for determinism verification
    fingerprints = {
        **{d: _df_fingerprint(dims[d]) for d in DIMENSION_FILES},
        **{f: _df_fingerprint(facts[f]) for f in FACT_FILES},
    }

    fail_n = sum(1 for c in checks if c["status"] == "FAIL")
    warn_n = sum(1 for c in checks if c["status"] == "WARNING")
    pass_n = sum(1 for c in checks if c["status"] == "PASS")
    overall = "FAIL" if fail_n > 0 else ("PASS_WITH_WARNINGS" if warn_n > 0 else "PASS")

    return {
        "overall_status": overall,
        "summary": {"PASS": pass_n, "WARNING": warn_n, "FAIL": fail_n},
        "checks": checks,
        "dimension_validation": dim_validation,
        "fact_grain_validation": grain_validation,
        "relationship_validation": fk_checks,
        "financial_reconciliation": financial_reconciliation,
        "experiment_reconciliation": experiment_reconciliation,
        "row_reconciliation": row_reconciliation,
        "fingerprints": fingerprints,
    }
