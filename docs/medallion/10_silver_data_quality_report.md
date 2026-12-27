# 10. Silver Data Quality Report

Overall Quality Status: **PASS** (`14 PASS`, `0 WARNING`, `0 FAIL`)

| # | Contract Check | Status | Summary |
|---:|---|---|---|
| 1 | `parquet_roundtrip_readable` | PASS | All 8 Silver Parquet tables reopened; `Asia/Kolkata` timezone preserved. |
| 2 | `required_columns_exist` | PASS | All required Silver columns present. |
| 3 | `critical_identifiers_non_null` | PASS | Zero nulls in `order_id`, `customer_id`, `store_id`, `rider_id`. |
| 4 | `primary_keys_unique` | PASS | All 6 table primary keys are 100% unique. |
| 5 | `approved_city_domain` | PASS | All city values belong to `{Bengaluru, Mumbai, Gurugram, Hyderabad}`. |
| 6 | `timestamps_ist_timezone_aware` | PASS | `2026-08-03 06:00:31+05:30` to `2026-11-23 05:03:47+05:30`. |
| 7 | `invalid_timestamps_quarantined` | PASS | `0` invalid timestamps. |
| 8 | `refund_records_separated` | PASS | `10,005` refunds separated from `326,542` base orders. |
| 9 | `refund_linkage_audited` | PASS | `10,005` linked (`0` orphans, `0` multi-refund orders). |
| 10 | `test_records_explicitly_flagged` | PASS | `900` test orders flagged with `is_analytics_eligible=False`. |
| 11 | `referential_integrity_accounted` | PASS | `0` production FK exceptions; `900` test customer exceptions classified. |
| 12 | `source_row_reconciliation_balances` | PASS | `340,249` Bronze rows = `340,249` accounted rows. |
| 13 | `technical_lineage_preserved` | PASS | All Silver tables retain Bronze lineage + `_bronze_row_number`. |
| 14 | `cost_and_dimension_contracts` | PASS | Hours `0..23` complete with non-negative rider costs. |

## Known Limitations
- `delivered_minutes` remains nullable (`float64`) for `CANCELLED` and `REFUNDED` records where delivery did not occur.
- `promo_code` remains nullable (`string`) when no promo code was applied.
