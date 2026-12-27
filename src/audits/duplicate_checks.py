"""
Independent duplicate and deduplication forensic audit.
"""

from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck


APPROVED_CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

RAW_BIZ_COLS = [
    "order_id", "customer_id", "store_id", "rider_id", "city",
    "created_at", "source_system", "status", "gmv", "discount",
    "delivery_fee", "promo_code", "promised_minutes", "delivered_minutes", "is_test",
]

SUBSTANTIVE_COLS = [
    "customer_id", "store_id", "rider_id", "_city_norm", "_ts_ist",
    "status", "gmv", "discount", "delivery_fee", "promo_code",
    "promised_minutes", "delivered_minutes", "is_test",
]


def audit_duplicates(
    bronze_orders: pd.DataFrame,
    silver_orders: pd.DataFrame,
    silver_refunds: pd.DataFrame,
    conflicting_quarantine: pd.DataFrame,
    dedup_audit_path: Path | None = None,
) -> Tuple[Dict[str, Any], List[AuditCheck]]:
    """Independently recompute Stage A, B, and C duplicates from Bronze orders."""
    total_bronze = int(len(bronze_orders))
    unique_order_ids = int(bronze_orders["order_id"].nunique())
    dup_id_mask = bronze_orders["order_id"].duplicated(keep=False)
    dup_order_ids_count = int(bronze_orders.loc[dup_id_mask, "order_id"].nunique())
    rows_in_dup_groups = int(dup_id_mask.sum())
    extra_dup_rows = total_bronze - unique_order_ids

    # Stage A: Exact duplicates on raw business columns
    exact_mask = bronze_orders.duplicated(subset=RAW_BIZ_COLS, keep="first")
    exact_extra = int(exact_mask.sum())

    # Stage B & C: After exact dup removal, normalize city & timestamp independently
    work = bronze_orders.loc[~exact_mask].copy()
    work["_city_norm"] = work["city"].astype(str).str.strip().str.lower().map(APPROVED_CITY_MAP)
    is_utc = work["created_at"].astype(str).str.endswith("Z")
    ts_ist = pd.Series(pd.NaT, index=work.index, dtype="datetime64[ns, Asia/Kolkata]")
    if is_utc.any():
        ts_ist.loc[is_utc] = pd.to_datetime(work.loc[is_utc, "created_at"], utc=True, errors="coerce").dt.tz_convert("Asia/Kolkata")
    if (~is_utc).any():
        ts_ist.loc[~is_utc] = pd.to_datetime(work.loc[~is_utc, "created_at"], errors="coerce").dt.tz_localize("Asia/Kolkata")
    work["_ts_ist"] = ts_ist

    rem_dup = work.loc[work["order_id"].duplicated(keep=False)]
    norm_extra = 0
    conflict_ids = 0
    conflict_rows = 0

    for _, grp in rem_dup.groupby("order_id", sort=False):
        has_diff = any(grp[c].nunique(dropna=False) > 1 for c in SUBSTANTIVE_COLS)
        if has_diff:
            conflict_ids += 1
            conflict_rows += int(len(grp))
        else:
            norm_extra += int(len(grp) - 1)

    silver_unique_ids = int(silver_orders["order_id"].nunique()) + int(silver_refunds["refund_id"].nunique())
    silver_total_rows = int(len(silver_orders)) + int(len(silver_refunds))
    silver_pk_ok = (silver_unique_ids == silver_total_rows) and (
        len(set(silver_orders["order_id"]).intersection(set(silver_refunds["refund_id"]))) == 0
    )

    # Compare with existing dedup_audit.csv if present
    audit_stage_a = None
    audit_stage_b = None
    audit_stage_c = None
    if dedup_audit_path is not None and dedup_audit_path.is_file():
        da = pd.read_csv(dedup_audit_path)
        audit_stage_a = int((da["stage"] == "STAGE_A_EXACT_DUPLICATE").sum())
        audit_stage_b = int((da["stage"] == "STAGE_B_NORMALIZED_EQUIVALENT").sum())
        audit_stage_c = int((da["stage"] == "STAGE_C_CONFLICTING_ORDER_ID").sum())

    mismatch_count = (
        abs(conflict_ids - int(conflicting_quarantine["order_id"].nunique() if "order_id" in conflicting_quarantine.columns and not conflicting_quarantine.empty else 0))
        + abs(conflict_rows - int(len(conflicting_quarantine)))
        + (0 if audit_stage_a is None else abs(exact_extra - audit_stage_a))
        + (0 if audit_stage_b is None else abs(norm_extra - audit_stage_b))
    )

    checks = [
        AuditCheck(
            check_id="DUP-001",
            category="Deduplication",
            description="Independent Stage A/B/C duplicate recomputation matches Silver outputs and quarantine",
            severity="CRITICAL",
            status="PASS" if (mismatch_count == 0 and silver_pk_ok) else "FAIL",
            actual_value=f"exact={exact_extra}, norm={norm_extra}, conflicts={conflict_ids}, silver_unique={silver_pk_ok}",
            expected_condition="Exact agreement between Bronze recomputation, Silver uniqueness, and quarantine",
            discrepancy_count=mismatch_count + (0 if silver_pk_ok else 1),
            evidence="bronze.orders vs silver.orders + silver.refunds + deduplication_audit.csv",
            recommended_action="None" if (mismatch_count == 0 and silver_pk_ok) else "Investigate duplicate resolution mismatch",
        )
    ]

    summary = {
        "total_bronze_rows": total_bronze,
        "distinct_order_ids": unique_order_ids,
        "duplicated_order_id_count": dup_order_ids_count,
        "rows_in_duplicate_groups": rows_in_dup_groups,
        "duplicate_extra_rows_total": extra_dup_rows,
        "recomputed_stage_a_exact_extra": exact_extra,
        "recomputed_stage_b_normalized_extra": norm_extra,
        "recomputed_stage_c_conflict_ids": conflict_ids,
        "recomputed_stage_c_conflict_rows": conflict_rows,
        "audit_stage_a": audit_stage_a,
        "audit_stage_b": audit_stage_b,
        "audit_stage_c": audit_stage_c,
        "quarantine_conflict_rows": int(len(conflicting_quarantine)),
        "silver_combined_rows": silver_total_rows,
        "silver_combined_unique_ids": silver_unique_ids,
    }
    return summary, checks
