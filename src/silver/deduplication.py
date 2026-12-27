"""
Three-stage deterministic deduplication for Stage 2 Silver orders.

Stage A: Exact raw source-row duplicates -> retain lowest _bronze_row_number.
Stage B: Duplicate order_ids identical on all substantive business fields after
         safe normalization -> retain deterministic representative.
Stage C: Duplicate order_ids with conflicting substantive business fields ->
         quarantine ALL rows of the conflicting order_id (no arbitrary drop).
"""

from typing import Any, Dict, List, Tuple
import pandas as pd


RAW_BUSINESS_COLS = [
    "order_id",
    "customer_id",
    "store_id",
    "rider_id",
    "city_raw",
    "created_at_raw",
    "source_system",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]

SUBSTANTIVE_NORMALIZED_COLS = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]


def deduplicate_orders(
    df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[Dict[str, Any]], Dict[str, int]]:
    """
    Execute 3-stage deduplication on `orders`.

    Returns (resolved_df, conflicting_quarantine_df, audit_records, summary_counts).
    """
    work = df.sort_values("_bronze_row_number", kind="mergesort").reset_index(drop=True)
    input_rows = int(len(work))
    audit_records: List[Dict[str, Any]] = []

    # --- Stage A: Exact source-row duplicates ---
    exact_dup_mask = work.duplicated(subset=RAW_BUSINESS_COLS, keep="first")
    exact_removed = work.loc[exact_dup_mask]
    for _, row in exact_removed.iterrows():
        audit_records.append(
            {
                "order_id": str(row["order_id"]),
                "bronze_row_number": int(row["_bronze_row_number"]),
                "stage": "STAGE_A_EXACT_DUPLICATE",
                "action": "REMOVED_DUPLICATE",
                "reason": "Exact match on all raw business columns; kept lowest _bronze_row_number.",
                "source_system": str(row["source_system"]),
                "city_raw": str(row["city_raw"]),
            }
        )
    stage_a_removed_count = int(exact_dup_mask.sum())
    work = work.loc[~exact_dup_mask].reset_index(drop=True)

    # --- Stage B & C: Remaining duplicate order_ids ---
    dup_id_mask = work["order_id"].duplicated(keep=False)
    unique_singletons = work.loc[~dup_id_mask].copy()
    dup_candidates = work.loc[dup_id_mask].copy()

    resolved_from_dups: List[pd.DataFrame] = []
    conflicting_groups: List[pd.DataFrame] = []
    stage_b_removed_count = 0
    conflicting_ids_count = 0
    conflicting_rows_count = 0

    if not dup_candidates.empty:
        # Deterministic preference rank for Stage B winners:
        # 1. Canonical city_raw == city (0 vs 1)
        # 2. source_system == 'app' (0) over 'legacy_pos' (1)
        # 3. Lowest _bronze_row_number
        dup_candidates["_city_canonical_rank"] = (
            dup_candidates["city_raw"].astype(str) != dup_candidates["city"].astype(str)
        ).astype(int)
        dup_candidates["_src_rank"] = (
            dup_candidates["source_system"].map({"app": 0, "legacy_pos": 1}).fillna(2)
        )

        for oid, group in dup_candidates.groupby("order_id", sort=False):
            diff_cols = [
                col
                for col in SUBSTANTIVE_NORMALIZED_COLS
                if group[col].nunique(dropna=False) > 1
            ]

            if not diff_cols:
                # Stage B: Safe normalized duplicate -> pick deterministic winner
                sorted_g = group.sort_values(
                    ["_city_canonical_rank", "_src_rank", "_bronze_row_number"],
                    kind="mergesort",
                )
                winner = sorted_g.iloc[[0]].drop(columns=["_city_canonical_rank", "_src_rank"])
                losers = sorted_g.iloc[1:]
                resolved_from_dups.append(winner)
                stage_b_removed_count += int(len(losers))

                winner_row_num = int(winner["_bronze_row_number"].iloc[0])
                for _, row in losers.iterrows():
                    audit_records.append(
                        {
                            "order_id": str(oid),
                            "bronze_row_number": int(row["_bronze_row_number"]),
                            "stage": "STAGE_B_NORMALIZED_EQUIVALENT",
                            "action": "REMOVED_DUPLICATE",
                            "reason": (
                                f"Identical substantive business fields after city/IST normalization; "
                                f"retained _bronze_row_number={winner_row_num}."
                            ),
                            "source_system": str(row["source_system"]),
                            "city_raw": str(row["city_raw"]),
                        }
                    )
            else:
                # Stage C: Genuine conflict -> quarantine all rows of this order_id
                q_group = group.drop(columns=["_city_canonical_rank", "_src_rank"]).copy()
                q_group["_quarantine_reason"] = "CONFLICTING_BUSINESS_FIELDS"
                q_group["_conflicting_columns"] = ", ".join(diff_cols)
                conflicting_groups.append(q_group)
                conflicting_ids_count += 1
                conflicting_rows_count += int(len(q_group))

                for _, row in q_group.iterrows():
                    audit_records.append(
                        {
                            "order_id": str(oid),
                            "bronze_row_number": int(row["_bronze_row_number"]),
                            "stage": "STAGE_C_CONFLICTING_ORDER_ID",
                            "action": "QUARANTINED",
                            "reason": f"Conflicting values on columns: {', '.join(diff_cols)}",
                            "source_system": str(row["source_system"]),
                            "city_raw": str(row["city_raw"]),
                        }
                    )

    if resolved_from_dups:
        resolved_df = pd.concat([unique_singletons] + resolved_from_dups, ignore_index=True)
    else:
        resolved_df = unique_singletons.reset_index(drop=True)

    resolved_df = resolved_df.sort_values("_bronze_row_number", kind="mergesort").reset_index(drop=True)

    if conflicting_groups:
        conflicting_quarantine_df = pd.concat(conflicting_groups, ignore_index=True)
    else:
        conflicting_quarantine_df = work.iloc[0:0].copy()
        conflicting_quarantine_df["_quarantine_reason"] = pd.Series(dtype="string")
        conflicting_quarantine_df["_conflicting_columns"] = pd.Series(dtype="string")

    summary_counts = {
        "input_rows": input_rows,
        "stage_a_exact_duplicates_removed": stage_a_removed_count,
        "stage_b_normalized_duplicates_removed": stage_b_removed_count,
        "total_duplicates_safely_resolved": stage_a_removed_count + stage_b_removed_count,
        "stage_c_conflicting_order_ids": conflicting_ids_count,
        "stage_c_conflicting_rows_quarantined": conflicting_rows_count,
        "final_resolved_unique_rows": int(len(resolved_df)),
    }

    return resolved_df, conflicting_quarantine_df, audit_records, summary_counts
