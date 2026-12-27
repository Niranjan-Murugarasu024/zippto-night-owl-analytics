# 16. Gold Data Quality Report

Overall Status: **PASS** (`8 PASS`, `0 WARNING`, `0 FAIL`) — [gold_quality_report.json](file:///e:/Accio/data/gold/audit/gold_quality_report.json)

| Check | Status | Result |
|---|---|---|
| `gold_parquet_roundtrip_readable` | PASS | All 13 Gold Parquet files reopened cleanly. |
| `dimension_primary_keys_valid` | PASS | All 7 dimension PKs non-null and 100% unique. |
| `fact_grains_unique` | PASS | All 6 fact table grains 100% unique. |
| `star_schema_referential_integrity` | PASS | `0` unmatched foreign keys across all 19 FK relationships. |
| `timestamps_ist_preserved` | PASS | `Asia/Kolkata` timezone preserved across all Gold timestamps. |
| `financial_reconciliation_to_silver` | PASS | Max absolute difference `3.73e-09` INR (`<= 0.01`). |
| `experiment_denominator_and_week_reconciliation` | PASS | All `42,000` users retained; user-week totals match. |
| `silver_to_gold_row_reconciliation` | PASS | `316,981 + 8,661 + 900 = 326,542` Silver orders; `10,005` refunds. |

**Gold Readiness Status**: `READY FOR ANALYTICAL SQL AND EXPERIMENT ANALYSIS`
