"""
Bronze-to-Silver row-level lineage verification.

Independently reconstructs zero-indexed Bronze row positions and verifies that
every Silver record maps back to an authentic Bronze row with matching raw
identifiers, raw values, and Bronze ingestion metadata.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck
from src.audits.inventory import LINEAGE_COLS


def verify_lineage(
    bronze_dfs: Dict[str, pd.DataFrame],
    silver_dfs: Dict[str, pd.DataFrame],
) -> Tuple[Dict[str, Any], List[AuditCheck]]:
    """Verify row-level Bronze-to-Silver lineage for every Silver table."""
    table_results: Dict[str, Any] = {}
    checks: List[AuditCheck] = []

    total_lineage_mismatches = 0

    for silver_name, sdf in silver_dfs.items():
        bronze_name = "orders" if silver_name == "refunds" else silver_name
        bdf = bronze_dfs[bronze_name].reset_index(drop=True)

        req_cols = list(LINEAGE_COLS) + ["_bronze_row_number"]
        missing_cols = [c for c in req_cols if c not in sdf.columns]
        null_lineage = int(sdf[[c for c in req_cols if c in sdf.columns]].isna().sum().sum()) if req_cols else 0

        if missing_cols:
            total_lineage_mismatches += len(sdf)
            table_results[silver_name] = {
                "bronze_source": bronze_name,
                "silver_rows": int(len(sdf)),
                "missing_lineage_cols": missing_cols,
                "null_lineage_values": null_lineage,
                "invalid_row_numbers": int(len(sdf)),
                "duplicate_row_numbers": 0,
                "field_mismatches": int(len(sdf)),
            }
            continue

        row_nums = sdf["_bronze_row_number"]
        invalid_rn = int(((row_nums < 0) | (row_nums >= len(bdf))).sum())
        dup_rn = int(row_nums.duplicated().sum())

        valid_mask = (row_nums >= 0) & (row_nums < len(bdf))
        valid_sdf = sdf.loc[valid_mask].reset_index(drop=True)
        matched_bdf = bdf.iloc[valid_sdf["_bronze_row_number"].to_numpy()].reset_index(drop=True)

        # Compare technical metadata + core raw fields
        field_mismatches = 0
        mismatch_details: Dict[str, int] = {}

        for lcol in LINEAGE_COLS:
            mm = int((valid_sdf[lcol].astype(str) != matched_bdf[lcol].astype(str)).sum())
            if mm > 0:
                mismatch_details[lcol] = mm
                field_mismatches += mm

        # Compare business raw fields
        compare_pairs: List[Tuple[str, str]] = []
        if silver_name == "orders":
            compare_pairs = [
                ("order_id", "order_id"),
                ("customer_id", "customer_id"),
                ("store_id", "store_id"),
                ("rider_id", "rider_id"),
                ("city_raw", "city"),
                ("created_at_raw", "created_at"),
                ("source_system", "source_system"),
                ("status", "status"),
                ("gmv", "gmv"),
                ("discount", "discount"),
                ("delivery_fee", "delivery_fee"),
                ("promised_minutes", "promised_minutes"),
                ("is_test", "is_test"),
            ]
        elif silver_name == "refunds":
            compare_pairs = [
                ("refund_id", "order_id"),
                ("customer_id", "customer_id"),
                ("store_id", "store_id"),
                ("rider_id", "rider_id"),
                ("city_raw", "city"),
                ("created_at_raw", "created_at"),
                ("status", "status"),
                ("gmv", "gmv"),
                ("is_test", "is_test"),
            ]
        elif silver_name == "customers":
            compare_pairs = [("customer_id", "customer_id"), ("city_raw", "city")]
        elif silver_name == "stores":
            compare_pairs = [("store_id", "store_id"), ("city_raw", "city"), ("night_enabled", "night_enabled")]
        elif silver_name == "riders":
            compare_pairs = [("rider_id", "rider_id"), ("city_raw", "city")]
        elif silver_name == "experiment_assignment":
            compare_pairs = [("customer_id", "customer_id"), ("assigned_at_raw", "assigned_at")]
        elif silver_name == "cost_rider_by_hour":
            compare_pairs = [("hour", "hour"), ("rider_cost_per_order", "rider_cost_per_order")]
        elif silver_name == "cost_sheet":
            compare_pairs = [
                ("gross_margin_on_goods", "gross_margin_on_goods"),
                ("packaging_cost_per_order", "packaging_cost_per_order"),
                ("night_store_cost_per_store_per_night_inr", "night_store_cost_per_store_per_night_inr"),
            ]

        for s_col, b_col in compare_pairs:
            if s_col in valid_sdf.columns and b_col in matched_bdf.columns:
                mm = int((valid_sdf[s_col].astype(str) != matched_bdf[b_col].astype(str)).sum())
                if mm > 0:
                    mismatch_details[f"{s_col}->{b_col}"] = mm
                    field_mismatches += mm

        total_issues = null_lineage + invalid_rn + dup_rn + field_mismatches
        total_lineage_mismatches += total_issues

        table_results[silver_name] = {
            "bronze_source": bronze_name,
            "silver_rows": int(len(sdf)),
            "missing_lineage_cols": [],
            "null_lineage_values": null_lineage,
            "invalid_row_numbers": invalid_rn,
            "duplicate_row_numbers": dup_rn,
            "field_mismatches": field_mismatches,
            "mismatch_details": mismatch_details,
            "exact_lineage_matches": int(len(valid_sdf)) if field_mismatches == 0 else int(len(valid_sdf)) - field_mismatches,
        }

    checks.append(
        AuditCheck(
            check_id="LIN-001",
            category="Lineage",
            description="Every Silver record maps to an exact Bronze row position with matching lineage and raw fields",
            severity="CRITICAL",
            status="PASS" if total_lineage_mismatches == 0 else "FAIL",
            actual_value=f"{total_lineage_mismatches} lineage/field mismatches across {len(silver_dfs)} tables",
            expected_condition="0 missing, invalid, duplicate, or mismatched Bronze row references",
            discrepancy_count=total_lineage_mismatches,
            evidence="All Silver tables vs Bronze _bronze_row_number reconstruction",
            recommended_action="None" if total_lineage_mismatches == 0 else "Investigate mismatched _bronze_row_number references",
        )
    )

    return table_results, checks
