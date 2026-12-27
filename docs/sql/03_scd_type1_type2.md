# 03. SCD Type 1 & Type 2 Implementation

- **SCD Type 1 (`dw.dim_customer_scd1`)**: `MERGE INTO` on `customer_id`; updates `city_key`, `city`, `signup_date`, `attribute_hash`, `updated_at_utc` only when `attribute_hash` differs, preserving `customer_sk`.
- **SCD Type 2 (`dw.dim_store_scd2`)**: Two-step atomic `MERGE INTO` inside `BEGIN TRANSACTION ... COMMIT`:
  1. Expire current row (`is_current = FALSE`, `valid_to_utc = obs_ts`) when `attribute_hash` differs.
  2. Insert new version (`is_current = TRUE`, `[obs_ts, 9999-12-31 23:59:59)`) with new `store_sk`.
- **Attribute Hash**: `sha256(CAST(json_object(...) AS VARCHAR))` for null-safe, collision-free change detection.
- **Limitation**: Source Gold dimensions are point-in-time snapshots without historical change logs; SCD2 validity intervals are system-observed timestamps.
