"""
Continuous Date Dimension (`DimDate`) for Stage 3 Gold.
"""

from datetime import date
import pandas as pd

from src.gold.business_rules import EXPERIMENT_END_DATE, LAUNCH_DATE, WEEK1_START_DATE, compute_week_number


def build_dim_date(min_date: date, max_date: date) -> pd.DataFrame:
    """
    Build continuous daily DimDate from `min_date` to `max_date` (inclusive).

    Preserves W1..W16+ numbering anchored to 2026-08-03 and marks
    `is_since_launch` (>= 2026-09-28) and `is_experiment_period` (2026-09-28..2026-11-22).
    """
    dates = pd.date_range(start=min_date, end=max_date, freq="D")
    dt_series = pd.Series(dates)
    week_num = compute_week_number(dt_series)
    # Monday start of each Wk anchored to WEEK1_START_DATE (2026-08-03 is Monday)
    week_start = (pd.Timestamp(WEEK1_START_DATE) + pd.to_timedelta((week_num - 1) * 7, unit="D")).dt.date

    launch_ts = pd.Timestamp(LAUNCH_DATE)
    exp_end_ts = pd.Timestamp(EXPERIMENT_END_DATE)

    return pd.DataFrame(
        {
            "date_key": dt_series.dt.strftime("%Y%m%d").astype("int64"),
            "date": dt_series.dt.date,
            "year": dt_series.dt.year.astype("int64"),
            "quarter": dt_series.dt.quarter.astype("int64"),
            "month_number": dt_series.dt.month.astype("int64"),
            "month_name": dt_series.dt.month_name().astype("string"),
            "day_of_month": dt_series.dt.day.astype("int64"),
            "day_of_week": (dt_series.dt.dayofweek + 1).astype("int64"),  # 1=Mon..7=Sun
            "day_name": dt_series.dt.day_name().astype("string"),
            "week_start_date": week_start,
            "week_number": week_num,
            "week_label": ("W" + week_num.astype(str)).astype("string"),
            "is_weekend": (dt_series.dt.dayofweek >= 5).astype(bool),
            "is_since_launch": (dt_series >= launch_ts).astype(bool),
            "is_experiment_period": ((dt_series >= launch_ts) & (dt_series <= exp_end_ts)).astype(bool),
            "days_from_launch": (dt_series - launch_ts).dt.days.astype("int64"),
        }
    )
