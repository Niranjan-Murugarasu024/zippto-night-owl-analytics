# 00. Engine and Architecture Audit — Stage 4

## Engine Verification
- **Engine**: DuckDB `2.0.1` (`duckdb>=1.4.0` installed via `pip` and verified on Python 3.13.3 / Windows 11).
- **Compatibility**:
  - `MERGE INTO` (introduced in DuckDB 1.4.0): Verified working in `2.0.1`.
  - Persistent database file: `data/warehouse/zippto_analytics.duckdb`.
  - Native Parquet reading: `read_parquet(...)` verified against Gold Parquet files.
  - Explicit transactions: `BEGIN TRANSACTION` / `COMMIT` / `ROLLBACK` verified.

## Schema Architecture
- `src_gold`: Replaceable views over immutable `data/gold/` Parquet files (explicit column projections, no `SELECT *`).
- `dw`: Persistent SQL-managed dimensions (`dw.dim_customer_scd1`, `dw.dim_store_scd2`).
- `mart`: Analytical views (`vw_city_performance`, `vw_daypart_performance`, `vw_hourly_performance`, `vw_weekly_performance`, `vw_refund_performance`, `vw_experiment_descriptives`) and business-question views (`vw_q01_delivered_orders` .. `vw_q12_experiment_night_orders`).
- `audit`: SQL validation and reconciliation tables (`audit.sql_validation_results`).
- `control`: Migration history (`control.schema_migrations`) and SQL execution logs (`control.sql_execution_log`).
