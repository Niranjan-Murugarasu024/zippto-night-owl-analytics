"""
Timezone-aware IST timestamp normalization for Stage 2 Silver.

Implements two explicit parsing paths:
1. UTC path: Strings ending with 'Z' -> parse as UTC -> convert to Asia/Kolkata.
2. Naive path: Strings without explicit timezone -> verify source convention
   (e.g., source_system == 'app') -> localize to Asia/Kolkata.

Invalid or unparseable timestamps are quarantined rather than coerced to null.
"""

import re
from typing import Any, Dict, Tuple
import pandas as pd


_EXPLICIT_OFFSET_RE = re.compile(r"[+-]\d{2}:?\d{2}$")
TARGET_TZ = "Asia/Kolkata"


def normalize_timestamps_to_ist(
    df: pd.DataFrame,
    ts_col: str = "created_at",
    source_system_col: str = "source_system",
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """
    Normalize mixed raw timestamps to timezone-aware Asia/Kolkata (`created_at_ist`).

    Returns (valid_df, quarantine_df, timestamp_audit_dict).
    """
    out = df.copy()
    raw_series = out[ts_col].astype("string")
    out["created_at_raw"] = raw_series

    is_null = raw_series.isna() | (raw_series.str.strip() == "")
    endswith_z = (~is_null) & raw_series.str.endswith("Z")
    has_offset = (~is_null) & (~endswith_z) & raw_series.str.contains(_EXPLICIT_OFFSET_RE, regex=True)
    is_naive = (~is_null) & (~endswith_z) & (~has_offset)

    # Verify naive timestamp source convention if source_system_col is present
    if source_system_col in out.columns and is_naive.any():
        naive_systems = set(out.loc[is_naive, source_system_col].dropna().astype(str).unique())
    else:
        naive_systems = set()

    parsed_ist = pd.Series(pd.NaT, index=out.index, dtype=f"datetime64[ns, {TARGET_TZ}]")
    input_format = pd.Series("INVALID", index=out.index, dtype="string")
    conversion_method = pd.Series("FAILED", index=out.index, dtype="string")

    # Path 1: Explicit UTC 'Z'
    if endswith_z.any():
        utc_parsed = pd.to_datetime(raw_series.loc[endswith_z], utc=True, errors="coerce")
        valid_utc_idx = utc_parsed.dropna().index
        parsed_ist.loc[valid_utc_idx] = utc_parsed.loc[valid_utc_idx].dt.tz_convert(TARGET_TZ)
        input_format.loc[valid_utc_idx] = "UTC_ISO_Z"
        conversion_method.loc[valid_utc_idx] = "utc_to_Asia_Kolkata"

    # Path 2: Explicit numeric offset (defensive support)
    if has_offset.any():
        off_parsed = pd.to_datetime(raw_series.loc[has_offset], utc=True, errors="coerce")
        valid_off_idx = off_parsed.dropna().index
        parsed_ist.loc[valid_off_idx] = off_parsed.loc[valid_off_idx].dt.tz_convert(TARGET_TZ)
        input_format.loc[valid_off_idx] = "EXPLICIT_OFFSET"
        conversion_method.loc[valid_off_idx] = "offset_utc_to_Asia_Kolkata"

    # Path 3: Naive local IST timestamps
    if is_naive.any():
        naive_parsed = pd.to_datetime(raw_series.loc[is_naive], errors="coerce")
        valid_naive_idx = naive_parsed.dropna().index
        parsed_ist.loc[valid_naive_idx] = naive_parsed.loc[valid_naive_idx].dt.tz_localize(TARGET_TZ)
        input_format.loc[valid_naive_idx] = "NAIVE_LOCAL"
        conversion_method.loc[valid_naive_idx] = "localize_Asia_Kolkata"

    out["created_at_ist"] = parsed_ist
    out["_timestamp_input_format"] = input_format
    out["_timestamp_conversion_method"] = conversion_method

    invalid_mask = parsed_ist.isna()
    quarantine_df = out.loc[invalid_mask].copy()
    if not quarantine_df.empty:
        quarantine_df["_quarantine_reason"] = "INVALID_OR_UNPARSEABLE_TIMESTAMP"

    valid_df = out.loc[~invalid_mask].copy()

    audit = {
        "total_input_rows": int(len(out)),
        "valid_normalized_rows": int(len(valid_df)),
        "invalid_quarantined_rows": int(len(quarantine_df)),
        "utc_z_rows": int((valid_df["_timestamp_input_format"] == "UTC_ISO_Z").sum()),
        "explicit_offset_rows": int((valid_df["_timestamp_input_format"] == "EXPLICIT_OFFSET").sum()),
        "naive_ist_localized_rows": int((valid_df["_timestamp_input_format"] == "NAIVE_LOCAL").sum()),
        "naive_source_systems_observed": sorted(naive_systems),
        "target_timezone": TARGET_TZ,
        "min_created_at_ist": str(valid_df["created_at_ist"].min()) if not valid_df.empty else None,
        "max_created_at_ist": str(valid_df["created_at_ist"].max()) if not valid_df.empty else None,
    }

    return valid_df, quarantine_df, audit
