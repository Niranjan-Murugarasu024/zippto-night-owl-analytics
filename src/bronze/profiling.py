"""
Descriptive Bronze-layer data profiling without cleaning or modifying data.

Documents source characteristics, anomalies, timestamp formats, duplicates,
and quality observations so Stage 2 (Silver) can resolve them systematically.
"""

import re
from typing import Any, Dict, List
import pandas as pd


_OFFSET_PATTERN = re.compile(r"(?:[+-]\d{2}:?\d{2}|Z)$")
_EXPLICIT_OFFSET_PATTERN = re.compile(r"[+-]\d{2}:?\d{2}$")


def _profile_column_missingness(series: pd.Series) -> Dict[str, int]:
    null_count = int(series.isna().sum())
    if pd.api.types.is_string_dtype(series) or series.dtype == object:
        non_null = series.dropna().astype(str)
        empty_count = int((non_null == "").sum())
        whitespace_count = int(((non_null.str.strip() == "") & (non_null != "")).sum())
    else:
        empty_count = 0
        whitespace_count = 0
    return {
        "nulls": null_count,
        "empty_strings": empty_count,
        "whitespace_only": whitespace_count,
        "total_missing": null_count + empty_count,
    }


def _profile_timestamps(series: pd.Series) -> Dict[str, Any]:
    non_null = series.dropna().astype(str)
    if non_null.empty:
        return {
            "non_null_count": 0,
            "endswith_Z_utc": 0,
            "has_T_separator": 0,
            "explicit_numeric_offset": 0,
            "naive_no_tz_indicator": 0,
            "invalid_parse_candidates": 0,
            "min_timestamp": None,
            "max_timestamp": None,
            "format_examples": {},
        }

    endswith_z = non_null.str.endswith("Z")
    has_t = non_null.str.contains("T", regex=False)
    has_explicit_offset = non_null.str.contains(_EXPLICIT_OFFSET_PATTERN, regex=True)
    naive = ~non_null.str.contains(_OFFSET_PATTERN, regex=True)

    # Parse safely to find invalid candidates and min/max without mutating source
    parsed = pd.to_datetime(non_null, format="mixed", utc=True, errors="coerce")
    invalid_count = int(parsed.isna().sum())
    valid_parsed = parsed.dropna()

    examples: Dict[str, str] = {}
    if endswith_z.any():
        examples["utc_Z"] = str(non_null[endswith_z].iloc[0])
    if has_explicit_offset.any():
        examples["explicit_offset"] = str(non_null[has_explicit_offset].iloc[0])
    if naive.any():
        examples["naive"] = str(non_null[naive].iloc[0])

    return {
        "non_null_count": int(len(non_null)),
        "endswith_Z_utc": int(endswith_z.sum()),
        "has_T_separator": int(has_t.sum()),
        "explicit_numeric_offset": int(has_explicit_offset.sum()),
        "naive_no_tz_indicator": int(naive.sum()),
        "invalid_parse_candidates": invalid_count,
        "min_timestamp": str(valid_parsed.min()) if not valid_parsed.empty else None,
        "max_timestamp": str(valid_parsed.max()) if not valid_parsed.empty else None,
        "format_examples": examples,
    }


def _profile_orders_specific(df: pd.DataFrame) -> Dict[str, Any]:
    """Capture all 11 required Bronze-level profiling observations for orders.csv."""
    total_rows = int(len(df))
    unique_order_ids = int(df["order_id"].nunique(dropna=True))
    dup_order_id_all_rows = int(df["order_id"].duplicated(keep=False).sum())
    dup_order_id_extra_rows = int(df["order_id"].duplicated(keep="first").sum())

    city_counts = {
        str(k): int(v) for k, v in df["city"].value_counts(dropna=False).items()
    }
    status_counts = {
        str(k): int(v) for k, v in df["status"].value_counts(dropna=False).items()
    }
    source_system_counts = {
        str(k): int(v) for k, v in df["source_system"].value_counts(dropna=False).items()
    }
    promo_code_counts = {
        str(k): int(v) for k, v in df["promo_code"].value_counts(dropna=False).items()
    }

    ts_profile = _profile_timestamps(df["created_at"])

    # Financial value signs
    financial_summary = {}
    for col in ("gmv", "discount", "delivery_fee"):
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            financial_summary[col] = {
                "positive_count": int((s > 0).sum()),
                "zero_count": int((s == 0).sum()),
                "negative_count": int((s < 0).sum()),
                "null_count": int(s.isna().sum()),
                "min": float(s.min()) if s.notna().any() else None,
                "max": float(s.max()) if s.notna().any() else None,
            }

    # Test order indicators
    is_test_counts = {
        str(k): int(v) for k, v in df["is_test"].value_counts(dropna=False).items()
    }
    test_customer_id_like = int(
        df["customer_id"].astype(str).str.contains("test", case=False, na=False).sum()
    )
    test_order_id_like = int(
        df["order_id"].astype(str).str.contains("test", case=False, na=False).sum()
    )

    # Refund-related records
    refund_rows = df[df["status"] == "REFUNDED"]
    refund_id_endswith_r = int(refund_rows["order_id"].astype(str).str.endswith("-R").sum())
    base_ids = refund_rows["order_id"].astype(str).str.replace("-R", "", regex=False)
    refund_base_in_orders = int(base_ids.isin(df["order_id"]).sum())

    # Missing identifiers
    missing_identifiers = {
        col: _profile_column_missingness(df[col])
        for col in ("customer_id", "store_id", "rider_id")
        if col in df.columns
    }

    return {
        "order_id_uniqueness": {
            "total_rows": total_rows,
            "unique_order_ids": unique_order_ids,
            "is_unique": unique_order_ids == total_rows,
            "duplicate_order_id_involved_rows": dup_order_id_all_rows,
            "duplicate_order_id_extra_rows": dup_order_id_extra_rows,
        },
        "city_spelling_variations": city_counts,
        "timestamp_formats": ts_profile,
        "financial_values": financial_summary,
        "order_status_distribution": status_counts,
        "source_system_distribution": source_system_counts,
        "promo_code_distribution": promo_code_counts,
        "test_order_indicators": {
            "is_test_counts": is_test_counts,
            "customer_id_contains_test": test_customer_id_like,
            "order_id_contains_test": test_order_id_like,
        },
        "refund_records": {
            "refund_status_count": int(len(refund_rows)),
            "refund_id_endswith_R": refund_id_endswith_r,
            "refund_base_order_id_found_in_orders": refund_base_in_orders,
            "negative_gmv_non_refund_count": int(
                ((df["gmv"] < 0) & (df["status"] != "REFUNDED")).sum()
            ),
            "non_negative_gmv_refund_count": int(
                ((df["gmv"] >= 0) & (df["status"] == "REFUNDED")).sum()
            ),
        },
        "missing_identifiers": missing_identifiers,
    }


def profile_dataframe(
    df: pd.DataFrame,
    source_name: str,
    business_key_candidates: List[str],
    timestamp_columns: List[str],
) -> Dict[str, Any]:
    """Generate a non-destructive Bronze profile for any source DataFrame."""
    missing_by_col = {str(col): _profile_column_missingness(df[col]) for col in df.columns}
    total_missing = sum(v["total_missing"] for v in missing_by_col.values())
    distinct_by_col = {str(col): int(df[col].nunique(dropna=True)) for col in df.columns}
    duplicate_full_rows = int(df.duplicated().sum())

    # Business key candidate duplicate checks
    key_duplicates: Dict[str, Any] = {}
    for key_col in business_key_candidates:
        if key_col in df.columns:
            key_duplicates[key_col] = {
                "unique_count": int(df[key_col].nunique(dropna=True)),
                "duplicate_extra_rows": int(df[key_col].duplicated(keep="first").sum()),
                "duplicate_involved_rows": int(df[key_col].duplicated(keep=False).sum()),
            }

    # Numeric min/max
    numeric_ranges: Dict[str, Dict[str, Any]] = {}
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col]):
            s = df[col].dropna()
            numeric_ranges[str(col)] = {
                "min": float(s.min()) if not s.empty else None,
                "max": float(s.max()) if not s.empty else None,
            }

    # Timestamp profiling
    timestamp_profiles: Dict[str, Any] = {}
    all_min_ts: List[pd.Timestamp] = []
    all_max_ts: List[pd.Timestamp] = []
    for ts_col in timestamp_columns:
        if ts_col in df.columns:
            tp = _profile_timestamps(df[ts_col])
            timestamp_profiles[ts_col] = tp
            if tp["min_timestamp"] is not None:
                all_min_ts.append(pd.Timestamp(tp["min_timestamp"]))
            if tp["max_timestamp"] is not None:
                all_max_ts.append(pd.Timestamp(tp["max_timestamp"]))

    # Low-cardinality categorical distributions (<= 30 distinct values, excluding bools)
    categorical_distributions: Dict[str, Dict[str, int]] = {}
    for col in df.columns:
        if (pd.api.types.is_string_dtype(df[col]) or df[col].dtype == object) and col not in timestamp_columns:
            if 0 < distinct_by_col[str(col)] <= 30:
                categorical_distributions[str(col)] = {
                    str(k): int(v) for k, v in df[col].value_counts(dropna=False).items()
                }

    profile: Dict[str, Any] = {
        "source_name": source_name,
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "total_missing_values": int(total_missing),
        "missing_by_column": missing_by_col,
        "distinct_by_column": distinct_by_col,
        "duplicate_full_rows": duplicate_full_rows,
        "duplicate_candidate_keys": key_duplicates,
        "dtypes": {str(c): str(df[c].dtype) for c in df.columns},
        "numeric_ranges": numeric_ranges,
        "timestamp_profiles": timestamp_profiles,
        "min_timestamp": str(min(all_min_ts)) if all_min_ts else None,
        "max_timestamp": str(max(all_max_ts)) if all_max_ts else None,
        "categorical_distributions": categorical_distributions,
    }

    if source_name == "orders":
        profile["orders_deep_profile"] = _profile_orders_specific(df)

    return profile
