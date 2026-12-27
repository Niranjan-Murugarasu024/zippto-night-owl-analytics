# 05. Bronze Data Quality Report

## Bronze Data Quality Contract Summary

Batch ID: `bronze_c259335b093ecdf7` | Overall Status: `SUCCESS` (`7/7` sources)

| Source | Readable | Schema Discovered | Critical Cols | Source Rows | Bronze Rows | Row Match | Checksum Recorded |
|---|---:|---:|---:|---:|---:|---:|---:|
| `orders` | Yes | Yes | Yes | 340,249 | 340,249 | Yes | Yes |
| `customers` | Yes | Yes | Yes | 42,000 | 42,000 | Yes | Yes |
| `stores` | Yes | Yes | Yes | 28 | 28 | Yes | Yes |
| `riders` | Yes | Yes | Yes | 240 | 240 | Yes | Yes |
| `experiment_assignment` | Yes | Yes | Yes | 42,000 | 42,000 | Yes | Yes |
| `cost_rider_by_hour` | Yes | Yes | Yes | 24 | 24 | Yes | Yes |
| `cost_sheet` | Yes | Yes | Yes | 1 | 1 | Yes | Yes |

## Known Source-Quality Issues (Preserved in Bronze for Stage 2)

### `orders.csv` (340,249 rows, 15 columns)
1. **Duplicate `order_id`s**: `336,547` unique `order_id`s; `3,702` extra duplicate rows (`7,404` rows involved in duplicate `order_id`s); `1,133` exact full-row duplicates.
2. **City Spelling Variations (13 raw values)**: `Bengaluru` (80,300), `Mumbai` (72,839), `Gurugram` (42,640), `Hyderabad` (42,111), `Bombay` (15,687), `mumbai` (15,577), `bengaluru ` (11,624), `Bangalore` (11,578), `BLR` (11,501), `Gurgaon` (9,228), `gurugram` (9,088), `hyderabad ` (9,041), `Hyd` (9,035).
3. **Mixed Timestamp Formats (`created_at`)**:
   - `102,224` UTC timestamps ending in `Z` with `T` separator (`legacy_pos`, e.g. `2026-08-24T13:17:47Z`).
   - `238,025` naive timestamps without timezone indicator (`app`, e.g. `2026-11-10 18:02:19`).
   - `0` explicit numeric offsets; `0` unparseable timestamps.
   - Range: `2026-08-03 00:30:34+00:00` to `2026-11-23 04:33:26+00:00`.
4. **Financial Values**:
   - `gmv`: `330,121` positive, `10,128` negative (all `REFUNDED`), range `[-3166.67, 4088.40]`.
   - `discount`: `59,350` positive, `280,899` zero, range `[0.0, 75.0]`.
   - `delivery_fee`: `313,443` positive, `26,806` zero, range `[0.0, 25.0]`.
5. **Order Statuses**: `DELIVERED` (321,328), `REFUNDED` (10,128), `CANCELLED` (8,793).
6. **Test Orders**: `917` rows with `is_test == True` (all `917` also have `"test"` in `customer_id`).
7. **Refund Records**: `10,128` `REFUNDED` rows; all `10,128` end in `-R`, have negative `gmv`, and map to a base `order_id` in `orders.csv`.
8. **Missing Values**: `promo_code` has `280,899` nulls; `delivered_minutes` has `18,921` nulls (cancelled/refunded rows). `customer_id`, `store_id`, and `rider_id` have `0` missing values.

### Dimension & Cost Tables
- `customers.csv` (42,000 rows), `stores.csv` (28 rows), `riders.csv` (240 rows), `experiment_assignment.csv` (42,000 rows), `cost_rider_by_hour.csv` (24 rows), and `cost_sheet.json` (1 record) all have `0` missing values, `0` duplicate full rows, and unique business keys.
