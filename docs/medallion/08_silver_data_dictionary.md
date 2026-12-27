# 08. Silver Data Dictionary

## Common Lineage Columns (All Silver Tables)
- `_source_file` (`string`): Raw source path from Bronze.
- `_ingestion_timestamp_utc` (`string`): Bronze ingestion UTC timestamp.
- `_source_file_hash` (`string`): SHA-256 of raw source file.
- `_ingestion_batch_id` (`string`): Bronze batch identifier.
- `_bronze_row_number` (`int64`): Deterministic 0-indexed row position in the Bronze Parquet file.

## `orders` (`data/silver/orders/orders.parquet`, 326,542 rows)
- `order_id` (`string`, PK), `customer_id` (`string`), `store_id` (`string`), `rider_id` (`string`)
- `city` (`string`), `city_raw` (`string`)
- `created_at_raw` (`string`), `created_at_ist` (`datetime64[ns, Asia/Kolkata]`), `_timestamp_input_format` (`string`), `_timestamp_conversion_method` (`string`)
- `source_system` (`string`), `status` (`string`: `DELIVERED` | `CANCELLED`)
- `gmv` (`float64`), `discount` (`float64`), `delivery_fee` (`float64`), `promo_code` (`string`, nullable)
- `promised_minutes` (`int64`), `delivered_minutes` (`float64`, nullable)
- `is_test` (`bool`), `is_analytics_eligible` (`bool`)

## `refunds` (`data/silver/refunds/refunds.parquet`, 10,005 rows)
- `refund_id` (`string`, PK), `original_order_id` (`string`, FK -> `orders.order_id`)
- `refunded_at_ist` (`datetime64[ns, Asia/Kolkata]`), `created_at_raw` (`string`)
- `gmv` (`float64`, negative), `refund_amount` (`float64`, positive), `is_linked_to_base_order` (`bool`)
- `is_test` (`bool`), `is_analytics_eligible` (`bool`), plus order context and Bronze lineage columns.

## Dimensions & Cost Tables
- `customers` (`42,000` rows): `customer_id` (`string`, PK), `city` (`string`), `city_raw` (`string`), `signup_date` (`date`).
- `stores` (`28` rows): `store_id` (`string`, PK), `city` (`string`), `city_raw` (`string`), `night_enabled` (`bool`).
- `riders` (`240` rows): `rider_id` (`string`, PK), `city` (`string`), `city_raw` (`string`).
- `experiment_assignment` (`42,000` rows): `customer_id` (`string`, PK), `experiment_group` (`string`), `assigned_at_raw` (`string`), `assigned_at_ist` (`datetime64[ns, Asia/Kolkata]`).
- `cost_rider_by_hour` (`24` rows): `hour` (`int64`, 0–23), `rider_cost_per_order` (`float64`).
- `cost_sheet` (`1` row): `gross_margin_on_goods`, `packaging_cost_per_order`, `night_store_cost_per_store_per_night_inr` (`float64`), `notes` (`string`).
