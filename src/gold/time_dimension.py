"""
Hourly Time Dimension (`DimTime`) for Stage 3 Gold.
"""

import pandas as pd

from src.gold.business_rules import NIGHT_END_HOUR, classify_day_part, classify_time_band


def build_dim_time() -> pd.DataFrame:
    """Build exactly 24 hourly records (0..23) with canonical Night/Day classification."""
    hours = list(range(24))
    return pd.DataFrame(
        {
            "time_key": pd.Series(hours, dtype="int64"),
            "hour": pd.Series(hours, dtype="int64"),
            "hour_label": pd.Series([f"{h:02d}:00" for h in hours], dtype="string"),
            "time_band": pd.Series([classify_time_band(h) for h in hours], dtype="string"),
            "day_part": pd.Series([classify_day_part(h) for h in hours], dtype="string"),
            "is_night": pd.Series([h < NIGHT_END_HOUR for h in hours], dtype="bool"),
            "is_day": pd.Series([h >= NIGHT_END_HOUR for h in hours], dtype="bool"),
        }
    )
