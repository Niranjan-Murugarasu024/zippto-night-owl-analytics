"""
Silver data-quality contracts (PASS / WARNING / FAIL) for Stage 2.
"""

from pathlib import Path
from typing import Any, Dict, List
import pandas as pd

from src.silver.normalization import CANONICAL_CITIES
from src.silver.readers import BRONZE_LINEAGE_COLS


def _check(name: str, status: str, details: str, metrics: Dict[str, Any] | None = None) -> Dict[str, Any]:
    return {
        "check_name": name,
        "status": status,
        "details": details,
        "metrics": metrics or {},
    }


def run_silver_quality_checks(
    silver_dir: Path,
    tables: Dict[str, pd.DataFrame],
    reconciliation: Dict[str, Any],
    timestamp_audit: Dict[str, Any],
    ri_audit: Dict[str, Any],
    refund_summary: Dict[str, Any],
) -> Dict[str, Any]:
    """Execute all 14 Silver data-quality contracts."""
    checks: List[Dict[str, Any]] = []

    # 1. All output Parquet files can be reopened
    unreadable: List[str] = []
    tz_roundtrip_ok = True
    for name in (
        "orders",
        "refunds",
        "customers",
        "stores",
        "riders",
        "experiment_assignment",
        "cost_rider_by_hour",
        "cost_sheet",
    ):
        p = silver_dir / name / f"{name}.parquet"
        try:
            reopened = pd.read_parquet(p)
            if name == "orders" and not reopened.empty:
                tz_str = str(reopened["created_at_ist"].dtype)
                if "Asia/Kolkata" not in tz_str:
                    tz_roundtrip_ok = False
            if name == "refunds" and not reopened.empty:
                tz_str = str(reopened["refunded_at_ist"].dtype)
                if "Asia/Kolkata" not in tz_str:
                    tz_roundtrip_ok = False
        except Exception as exc:
            unreadable.append(f"{name}: {exc}")

    checks.append(
        _check(
            "parquet_roundtrip_readable",
            "PASS" if not unreadable else "FAIL",
            "All 8 Silver Parquet tables reopened successfully." if not unreadable else f"Unreadable: {unreadable}",
        )
    )

    # 2. Required columns exist
    req_orders = {
        "order_id", "customer_id", "store_id", "rider_id", "city", "city_raw",
        "created_at_raw", "created_at_ist", "source_system", "status",
        "gmv", "discount", "delivery_fee", "is_test", "is_analytics_eligible",
    }
    missing_orders_cols = sorted(req_orders - set(tables["orders"].columns))
    checks.append(
        _check(
            "required_columns_exist",
            "PASS" if not missing_orders_cols else "FAIL",
            "All required Silver columns present." if not missing_orders_cols else f"Missing: {missing_orders_cols}",
        )
    )

    # 3. Critical identifiers non-null
    null_ids = {
        col: int(tables["orders"][col].isna().sum())
        for col in ("order_id", "customer_id", "store_id", "rider_id")
        if tables["orders"][col].isna().any()
    }
    checks.append(
        _check(
            "critical_identifiers_non_null",
            "PASS" if not null_ids else "FAIL",
            "All critical order identifiers are non-null." if not null_ids else f"Null IDs: {null_ids}",
        )
    )

    # 4. Primary keys unique
    pk_failures = [k for k, v in ri_audit["primary_key_checks"].items() if not v["is_unique"]]
    checks.append(
        _check(
            "primary_keys_unique",
            "PASS" if not pk_failures else "FAIL",
            "All Silver primary keys are unique." if not pk_failures else f"Non-unique PKs: {pk_failures}",
            ri_audit["primary_key_checks"],
        )
    )

    # 5. Standardized city values belong to approved city domain
    bad_cities: Dict[str, List[str]] = {}
    for tname in ("orders", "refunds", "customers", "stores", "riders"):
        df_t = tables[tname]
        if not df_t.empty:
            extra = sorted(set(df_t["city"].dropna().astype(str)) - CANONICAL_CITIES)
            if extra:
                bad_cities[tname] = extra
    checks.append(
        _check(
            "approved_city_domain",
            "PASS" if not bad_cities else "FAIL",
            "All city values belong to the approved 4-city domain." if not bad_cities else f"Invalid cities: {bad_cities}",
        )
    )

    # 6. Timestamps correctly typed and timezone-aware Asia/Kolkata
    checks.append(
        _check(
            "timestamps_ist_timezone_aware",
            "PASS" if tz_roundtrip_ok else "FAIL",
            "Timestamps are timezone-aware Asia/Kolkata across Parquet round-trip."
            if tz_roundtrip_ok
            else "Timezone lost or incorrect after Parquet round-trip.",
            {
                "min_created_at_ist": timestamp_audit["min_created_at_ist"],
                "max_created_at_ist": timestamp_audit["max_created_at_ist"],
            },
        )
    )

    # 7. No unexplained malformed timestamps silently dropped
    inv_ts = timestamp_audit["invalid_quarantined_rows"]
    checks.append(
        _check(
            "invalid_timestamps_quarantined",
            "PASS" if inv_ts == 0 else "WARNING",
            "Zero invalid timestamps." if inv_ts == 0 else f"{inv_ts} invalid timestamps quarantined.",
            {"invalid_quarantined_rows": inv_ts},
        )
    )

    # 8. Refund records separately identifiable
    refunds_only = (tables["refunds"]["status"] == "REFUNDED").all() if not tables["refunds"].empty else True
    no_refunds_in_base = (tables["orders"]["status"] != "REFUNDED").all() if not tables["orders"].empty else True
    checks.append(
        _check(
            "refund_records_separated",
            "PASS" if (refunds_only and no_refunds_in_base) else "FAIL",
            "Refund transactions are cleanly separated from base orders.",
            {"refund_rows": int(len(tables["refunds"])), "base_order_rows": int(len(tables["orders"]))},
        )
    )

    # 9. Refund-to-base-order links audited
    orphans = refund_summary["orphan_refund_count"]
    checks.append(
        _check(
            "refund_linkage_audited",
            "PASS" if orphans == 0 else "WARNING",
            "All refund transactions link to a resolved base order."
            if orphans == 0
            else f"{orphans} orphan refund(s) detected and flagged.",
            refund_summary,
        )
    )

    # 10. Test records explicitly identifiable
    has_test_flags = (
        "is_test" in tables["orders"].columns
        and "is_analytics_eligible" in tables["orders"].columns
        and bool((tables["orders"]["is_analytics_eligible"] == ~tables["orders"]["is_test"]).all())
    )
    checks.append(
        _check(
            "test_records_explicitly_flagged",
            "PASS" if has_test_flags else "FAIL",
            "Test records preserved with explicit is_test and is_analytics_eligible flags.",
            {
                "base_orders_test_count": int((tables["orders"]["is_test"] == True).sum()),
                "refunds_test_count": int((tables["refunds"]["is_test"] == True).sum()),
            },
        )
    )

    # 11. Referential integrity exceptions accounted for
    fk_quarantined = ri_audit["total_quarantined_fk_exceptions"]
    checks.append(
        _check(
            "referential_integrity_accounted",
            "PASS" if fk_quarantined == 0 else "WARNING",
            "Zero unexplained production FK exceptions; test-customer exceptions classified separately."
            if fk_quarantined == 0
            else f"{fk_quarantined} unexpected FK exceptions quarantined.",
            ri_audit["foreign_key_checks"],
        )
    )

    # 12. Source row reconciliation balances
    recon_ok = reconciliation["orders_reconciliation"]["balance_check_passed"]
    checks.append(
        _check(
            "source_row_reconciliation_balances",
            "PASS" if recon_ok else "FAIL",
            "Bronze-to-Silver order row reconciliation balances exactly."
            if recon_ok
            else "Bronze-to-Silver order row reconciliation mismatch.",
            reconciliation["orders_reconciliation"],
        )
    )

    # 13. Technical lineage remains available
    lineage_missing = {}
    required_lineage = list(BRONZE_LINEAGE_COLS) + ["_bronze_row_number"]
    for tname, df_t in tables.items():
        miss = [c for c in required_lineage if c not in df_t.columns]
        if miss:
            lineage_missing[tname] = miss
    checks.append(
        _check(
            "technical_lineage_preserved",
            "PASS" if not lineage_missing else "FAIL",
            "All Silver tables retain Bronze lineage and _bronze_row_number."
            if not lineage_missing
            else f"Missing lineage: {lineage_missing}",
        )
    )

    # 14. Cost tables & dimension sanity (hours 0..23, non-negative costs)
    hours_ok = sorted(tables["cost_rider_by_hour"]["hour"].tolist()) == list(range(24))
    costs_nonneg = bool((tables["cost_rider_by_hour"]["rider_cost_per_order"] >= 0).all())
    checks.append(
        _check(
            "cost_and_dimension_contracts",
            "PASS" if (hours_ok and costs_nonneg) else "FAIL",
            "Hourly rider costs cover hours 0..23 with non-negative values.",
        )
    )

    fail_count = sum(1 for c in checks if c["status"] == "FAIL")
    warn_count = sum(1 for c in checks if c["status"] == "WARNING")
    pass_count = sum(1 for c in checks if c["status"] == "PASS")

    overall_status = "FAIL" if fail_count > 0 else ("PASS_WITH_WARNINGS" if warn_count > 0 else "PASS")

    return {
        "overall_status": overall_status,
        "summary": {"PASS": pass_count, "WARNING": warn_count, "FAIL": fail_count},
        "checks": checks,
    }
