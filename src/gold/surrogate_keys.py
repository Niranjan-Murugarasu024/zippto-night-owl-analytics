"""
Deterministic surrogate-key generation for Stage 3 Gold dimensions.

Keys are assigned by sorting unique natural keys lexicographically and mapping
them to 1-based integers (`1..N`), guaranteeing identical keys across runs.
"""

from typing import Dict, Iterable
import pandas as pd


def build_deterministic_key_map(natural_keys: Iterable[str]) -> Dict[str, int]:
    """Map sorted unique string natural keys to deterministic 1..N integer surrogate keys."""
    unique_sorted = sorted(set(str(k) for k in natural_keys))
    return {val: idx + 1 for idx, val in enumerate(unique_sorted)}


def assign_surrogate_key(series: pd.Series, key_map: Dict[str, int]) -> pd.Series:
    """Map a natural-key Series to its deterministic int64 surrogate key."""
    mapped = series.astype(str).map(key_map)
    if mapped.isna().any():
        missing = sorted(set(series.loc[mapped.isna()].astype(str)))[:5]
        raise ValueError(f"Unmapped natural keys encountered during surrogate lookup: {missing}")
    return mapped.astype("int64")
