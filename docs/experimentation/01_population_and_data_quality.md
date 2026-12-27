# 01. Population & Data Quality

- All `11/11` experiment data quality checks (`DQ-01`..`DQ-11`) passed with `0` discrepancies (`experiment_data_quality_report.csv`).
- `FactExperimentUsers` (`42,000`), `FactExperimentUserWeek` (`336,000`), and `FactOrders` (`316,981`) reconcile with `0` order or night-order discrepancies (`143,255` pre-assignment + `173,726` post-assignment = `316,981`).
- `4,420` assigned users with zero post-assignment delivered orders are retained in all per-user denominators.
