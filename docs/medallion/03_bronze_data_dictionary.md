# 03. Bronze Data Dictionary

Every Bronze Parquet table preserves all original source columns verbatim and appends four technical lineage columns:

| Technical Column | Type | Description |
|---|---|---|
| `_source_file` | `string` | Relative path of the raw source file |
| `_ingestion_timestamp_utc` | `string` | UTC ISO-8601 timestamp when the batch ingested the file |
| `_source_file_hash` | `string` | SHA-256 hex digest of the raw source file |
| `_ingestion_batch_id` | `string` | Deterministic batch ID (`bronze_<16-hex-chars>`) |

## Business Columns by Table

### `orders` (`data/bronze/orders/orders.parquet`, 340,249 rows)
- `order_id` (`str`), `customer_id` (`str`), `store_id` (`str`), `rider_id` (`str`), `city` (`str`), `created_at` (`str`), `source_system` (`str`), `status` (`str`), `gmv` (`float64`), `discount` (`float64`), `delivery_fee` (`float64`), `promo_code` (`str`), `promised_minutes` (`int64`), `delivered_minutes` (`float64`), `is_test` (`bool`).

### `customers` (`data/bronze/customers/customers.parquet`, 42,000 rows)
- `customer_id` (`str`), `city` (`str`), `signup_date` (`str`).

### `stores` (`data/bronze/stores/stores.parquet`, 28 rows)
- `store_id` (`str`), `city` (`str`), `night_enabled` (`bool`).

### `riders` (`data/bronze/riders/riders.parquet`, 240 rows)
- `rider_id` (`str`), `city` (`str`).

### `experiment_assignment` (`data/bronze/experiment_assignment/experiment_assignment.parquet`, 42,000 rows)
- `customer_id` (`str`), `experiment_group` (`str`), `assigned_at` (`str`).

### `cost_rider_by_hour` (`data/bronze/cost_rider_by_hour/cost_rider_by_hour.parquet`, 24 rows)
- `hour` (`int64`), `rider_cost_per_order` (`float64`).

### `cost_sheet` (`data/bronze/cost_sheet/cost_sheet.parquet`, 1 row)
- `gross_margin_on_goods` (`float64`), `packaging_cost_per_order` (`float64`), `night_store_cost_per_store_per_night_inr` (`float64`), `notes` (`str`).
