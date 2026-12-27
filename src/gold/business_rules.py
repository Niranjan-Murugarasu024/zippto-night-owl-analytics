"""
Canonical business rules for Stage 3 Gold (verified against Stage 2 & historical SQL).
"""

import pandas as pd


TARGET_TZ = "Asia/Kolkata"
WEEK1_START_DATE = pd.Timestamp("2026-08-03").date()
LAUNCH_DATE = pd.Timestamp("2026-09-28").date()
LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00", tz=TARGET_TZ)
EXPERIMENT_END_DATE = pd.Timestamp("2026-11-22").date()
NIGHT_END_HOUR = 4  # Night: 00:00:00 <= local time < 04:00:00


def classify_time_band(hour: int) -> str:
    """Canonical 4-hour time band naming matching historical Power BI / analytics."""
    if 0 <= hour < 4:
        return "00-04 Night"
    if 4 <= hour < 8:
        return "04-08 Early Morning"
    if 8 <= hour < 12:
        return "08-12 Morning"
    if 12 <= hour < 16:
        return "12-16 Afternoon"
    if 16 <= hour < 20:
        return "16-20 Evening"
    return "20-24 Late Evening"


def classify_day_part(hour: int) -> str:
    return "Night" if hour < NIGHT_END_HOUR else "Day"


def compute_week_number(d: pd.Series) -> pd.Series:
    """Compute 1-based experiment week number anchored to 2026-08-03 (W1..W16)."""
    dt = pd.to_datetime(d)
    w1 = pd.Timestamp(WEEK1_START_DATE)
    return (((dt - w1).dt.days // 7) + 1).astype("int64")
