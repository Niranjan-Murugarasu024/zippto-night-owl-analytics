# 02. Baseline Balance

Evaluated strictly on pre-assignment data (`created_at_ist < assigned_at_ist`, `signup_date` tenure at `2026-09-28`, and `city`) in `baseline_balance_report.csv`:
- All 11 pre-assignment variables have `|SMD| < 0.10` (maximum `|SMD| = 0.0255` for customer tenure; pre-assignment orders `|SMD| = 0.0021`; pre-assignment GMV `|SMD| = 0.0061`).
- No evidence of randomization imbalance or pre-assignment leakage.
