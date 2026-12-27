# 07. Silver Cleaning & Exception Rules

## 1. City Alias Normalization
- Surrounding whitespace is trimmed and case is lowercased before lookup against `APPROVED_CITY_MAP`.
- `city_raw` preserves the original string; `city` stores the canonical value (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`).
- No fuzzy matching is used; unknown values are routed to `quarantine/unknown_city_values.parquet` (`0` rows in current data).

## 2. Timestamp Normalization (`Asia/Kolkata`)
- **UTC path**: Strings ending in `Z` (`102,224` rows, all `source_system == 'legacy_pos'`) are parsed as UTC and converted to `Asia/Kolkata`.
- **Naive path**: Strings without timezone indicators (`238,025` rows, all `source_system == 'app'`) are localized directly to `Asia/Kolkata`.
- **Invalid timestamps**: Routed to `quarantine/invalid_timestamps.parquet` (`0` rows).
- Original text is preserved in `created_at_raw`; normalized timestamps are stored in `created_at_ist` (`datetime64[ns, Asia/Kolkata]`).

## 3. Three-Stage Deterministic Deduplication
- **Stage A (Exact duplicates)**: Identical across all 15 raw business columns (`1,133` extra rows removed, retaining lowest `_bronze_row_number`).
- **Stage B (Normalized equivalents)**: Identical across all 13 substantive business fields after city and IST normalization (`2,569` extra rows removed, preferring canonical `city_raw == city`, then `source_system == 'app'`, then lowest `_bronze_row_number`).
- **Stage C (Conflicting duplicates)**: Any `order_id` differing on substantive business fields is **never** arbitrarily resolved; all rows of the group are quarantined in `quarantine/conflicting_order_ids.parquet` (`0` conflicting IDs / `0` rows).

## 4. Refund Transaction Handling
- `status == 'REFUNDED'` rows (`10,005` after dedup) are separated from base orders.
- Only validated, linked refunds (`10,005` rows) are written to `refunds.parquet`; any orphan refund without a matching base order is excluded from `refunds.parquet` and preserved in `quarantine/referential_integrity_exceptions.parquet` with `_exception_classification = "ORPHAN_REFUND"` (`0` in current production data).
- `refund_id` preserves the original ID; `original_order_id` strips `-R` only when present.
- Original negative `gmv` is retained; `refund_amount = abs(gmv)`.

## 5. Test Record Handling
- Test rows (`is_test == True`, `900` after dedup) are preserved with `is_test` and `is_analytics_eligible = ~is_test`.
- Synthetic `test_cust_*` IDs unmatched in `customers` (`900` rows) are classified as expected test exceptions rather than production FK failures.
