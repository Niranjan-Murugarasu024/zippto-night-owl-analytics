"""
Independent timestamp forensic validation (UTC 'Z' vs naive local IST).
"""

from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck


def _verify_table_timestamps(df: pd.DataFrame, ts_col: str) -> Dict[str, Any]:
    raw = df["created_at_raw"].astype(str)
    ist = df[ts_col]
    tz_str = str(ist.dtype)
    tz_ok = "Asia/Kolkata" in tz_str
    nat_count = int(ist.isna().sum())

    endswith_z = raw.str.endswith("Z")
    expected = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns, Asia/Kolkata]")

    if endswith_z.any():
        expected.loc[endswith_z] = (
            pd.to_datetime(raw.loc[endswith_z], utc=True, errors="coerce")
            .dt.tz_convert("Asia/Kolkata")
        )
    if (~endswith_z).any():
        expected.loc[~endswith_z] = (
            pd.to_datetime(raw.loc[~endswith_z], errors="coerce")
            .dt.tz_localize("Asia/Kolkata")
        )

    mismatches = int((ist != expected).sum())
    utc_mismatches = int((ist.loc[endswith_z] != expected.loc[endswith_z]).sum()) if endswith_z.any() else 0
    naive_mismatches = int((ist.loc[~endswith_z] != expected.loc[~endswith_z]).sum()) if (~endswith_z).any() else 0

    return {
        "rows_checked": int(len(df)),
        "dtype": tz_str,
        "tz_is_asia_kolkata": tz_ok,
        "nat_count": nat_count,
        "utc_z_rows": int(endswith_z.sum()),
        "naive_rows": int((~endswith_z).sum()),
        "utc_mismatches": utc_mismatches,
        "naive_mismatches": naive_mismatches,
        "total_mismatches": mismatches,
        "min_ist": str(ist.min()) if not df.empty else None,
        "max_ist": str(ist.max()) if not df.empty else None,
    }


def audit_timestamps(
    bronze_orders: pd.DataFrame,
    silver_orders: pd.DataFrame,
    silver_refunds: pd.DataFrame,
    silver_exp: pd.DataFrame,
    silver_customers: pd.DataFrame,
) -> Tuple[Dict[str, Any], List[AuditCheck]]:
    """Independently verify UTC->IST and naive->IST conversions across Silver."""
    # Bronze source_system vs Z crosstab
    b_z = bronze_orders["created_at"].astype(str).str.endswith("Z")
    legacy_non_z = int(((bronze_orders["source_system"] == "legacy_pos") & (~b_z)).sum())
    app_with_z = int(((bronze_orders["source_system"] == "app") & b_z).sum())

    orders_res = _verify_table_timestamps(silver_orders, "created_at_ist")
    refunds_res = _verify_table_timestamps(silver_refunds, "refunded_at_ist")

    exp_tz_ok = "Asia/Kolkata" in str(silver_exp["assigned_at_ist"].dtype)
    exp_nat = int(silver_exp["assigned_at_ist"].isna().sum())
    cust_signup_nat = int(pd.isna(silver_customers["signup_date"]).sum())

    total_mismatches = (
        orders_res["total_mismatches"]
        + refunds_res["total_mismatches"]
        + orders_res["nat_count"]
        + refunds_res["nat_count"]
        + (0 if orders_res["tz_is_asia_kolkata"] else 1)
        + (0 if refunds_res["tz_is_asia_kolkata"] else 1)
        + (0 if exp_tz_ok else 1)
        + exp_nat
        + cust_signup_nat
    )

    checks = [
        AuditCheck(
            check_id="TS-001",
            category="Timestamps",
            description="UTC 'Z' timestamps converted to Asia/Kolkata and naive local timestamps localized to Asia/Kolkata without mismatch",
            severity="CRITICAL",
            status="PASS" if total_mismatches == 0 else "FAIL",
            actual_value=f"orders_mm={orders_res['total_mismatches']}, refunds_mm={refunds_res['total_mismatches']}, tz_ok={orders_res['tz_is_asia_kolkata'] and refunds_res['tz_is_asia_kolkata']}",
            expected_condition="0 conversion mismatches, 0 NaT, Asia/Kolkata dtype preserved",
            discrepancy_count=total_mismatches,
            evidence="silver.orders[created_at_raw, created_at_ist] & silver.refunds[created_at_raw, refunded_at_ist]",
            recommended_action="None" if total_mismatches == 0 else "Fix UTC/IST timestamp conversion logic",
        ),
        AuditCheck(
            check_id="TS-002",
            category="Timestamps",
            description="Bronze source_system aligns 100% with timestamp format (legacy_pos=Z, app=naive)",
            severity="HIGH",
            status="PASS" if (legacy_non_z == 0 and app_with_z == 0) else "WARNING",
            actual_value=f"legacy_pos_non_z={legacy_non_z}, app_with_z={app_with_z}",
            expected_condition="legacy_pos_non_z=0 and app_with_z=0",
            discrepancy_count=legacy_non_z + app_with_z,
            evidence="bronze.orders[source_system, created_at]",
            recommended_action="None" if (legacy_non_z + app_with_z == 0) else "Inspect unexpected source_system/format combinations",
        ),
    ]

    summary = {
        "bronze_utc_z_count": int(b_z.sum()),
        "bronze_naive_count": int((~b_z).sum()),
        "bronze_legacy_pos_non_z": legacy_non_z,
        "bronze_app_with_z": app_with_z,
        "silver_orders": orders_res,
        "silver_refunds": refunds_res,
        "experiment_assigned_at_tz_ok": exp_tz_ok,
        "experiment_assigned_at_nat": exp_nat,
        "customers_signup_date_nat": cust_signup_nat,
    }
    return summary, checks
