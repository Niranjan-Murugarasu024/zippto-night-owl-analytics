"""
City alias normalization and explicit data-type standardization for Stage 2 Silver.
"""

from typing import Any, Dict, List, Tuple
import pandas as pd


APPROVED_CITY_MAP: Dict[str, str] = {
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

CANONICAL_CITIES = frozenset(APPROVED_CITY_MAP.values())


def normalize_cities(
    df: pd.DataFrame,
    source_table: str,
    city_col: str = "city",
) -> Tuple[pd.DataFrame, pd.DataFrame, List[Dict[str, Any]]]:
    """
    Normalize city aliases using APPROVED_CITY_MAP.

    Preserves `city_raw`, writes canonical `city`, and separates any unknown
    city values into a quarantine DataFrame instead of fuzzy-matching.
    """
    out = df.copy()
    out["city_raw"] = out[city_col].astype("string")
    lookup_key = out["city_raw"].str.strip().str.lower()
    mapped = lookup_key.map(APPROVED_CITY_MAP)

    unknown_mask = mapped.isna()
    quarantine_df = out.loc[unknown_mask].copy()
    if not quarantine_df.empty:
        quarantine_df["_quarantine_reason"] = "UNKNOWN_CITY_VALUE"
        quarantine_df["_source_table"] = source_table

    valid_df = out.loc[~unknown_mask].copy()
    valid_df[city_col] = mapped.loc[~unknown_mask].astype("string")

    audit_df = (
        out.assign(_mapped_city=mapped.fillna("QUARANTINED_UNKNOWN"))
        .groupby(["city_raw", "_mapped_city"], dropna=False)
        .size()
        .reset_index(name="record_count")
    )
    audit_records: List[Dict[str, Any]] = [
        {
            "source_table": source_table,
            "city_raw": None if pd.isna(r["city_raw"]) else str(r["city_raw"]),
            "canonical_city": str(r["_mapped_city"]),
            "record_count": int(r["record_count"]),
            "is_known_alias": str(r["_mapped_city"]) in CANONICAL_CITIES,
        }
        for _, r in audit_df.iterrows()
    ]

    return valid_df, quarantine_df, audit_records


def standardize_orders_types(df: pd.DataFrame) -> pd.DataFrame:
    """Apply explicit, validated Silver data types to orders."""
    out = df.copy()
    for col in ("order_id", "customer_id", "store_id", "rider_id", "city", "source_system", "status"):
        out[col] = out[col].astype("string")
    out["promo_code"] = out["promo_code"].astype("string")
    for col in ("gmv", "discount", "delivery_fee", "delivered_minutes"):
        out[col] = pd.to_numeric(out[col], errors="raise").astype("float64")
    out["promised_minutes"] = pd.to_numeric(out["promised_minutes"], errors="raise").astype("int64")
    out["is_test"] = out["is_test"].astype(bool)
    return out
