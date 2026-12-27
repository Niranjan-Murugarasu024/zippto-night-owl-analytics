# Data model and loading guide

## Load these analytical tables

The supplied analysis notes say the Power BI exports are written to `data/analytical/powerbi/`. Load these tables if they exist:

| Table | Grain | Required key fields | Primary use |
|---|---|---|---|
| `FactOrders` | One row per cleaned, delivered, non-test order | `order_id` | Order, GMV, refund, SLA and variable-margin measures |
| `FactStoreNightCosts` | One row per night-enabled store × night date | `store_night_key` | Fixed operating cost, including zero-order store-nights |
| `FactExperimentUsers` | One row per assigned user | `customer_id` | Assigned-user denominators and user-level experiment outcomes |
| `DimDate` | One row per date | `date_key` | Date and launch-week filtering |
| `DimTime` | One row per hour | `hour_ist` | Hour band / night-day filtering |
| `DimCity` | One row per canonical city | `city` | City filtering |
| `DimStore` | One row per store | `store_id` | Store and night-enabled filtering |
| `DimCustomer` | One row per customer | `customer_id` | Customer attributes |
| `DimRider` | One row per rider | `rider_id` | Rider attributes |
| `DimExperimentGroup` | One row per experiment group | `experiment_group` | Treatment/control filtering |

Do not load the raw event-level `orders.csv` directly as `FactOrders`: it contains duplicate order IDs, refund rows, cancelled rows and test orders. Load the cleaned analytical export produced by the existing pipeline.

## Relationships

Create these active, single-direction, one-to-many relationships from dimensions to facts:

- `DimDate[date_key]` → `FactOrders[date_key]`
- `DimDate[date_key]` → `FactStoreNightCosts[date_key]`
- `DimTime[hour_ist]` → `FactOrders[hour_ist]`
- `DimCity[city]` → `FactOrders[city]`
- `DimCity[city]` → `FactStoreNightCosts[city]`
- `DimCity[city]` → `FactExperimentUsers[city]`
- `DimStore[store_id]` → `FactOrders[store_id]`
- `DimStore[store_id]` → `FactStoreNightCosts[store_id]`
- `DimCustomer[customer_id]` → `FactOrders[customer_id]`
- `DimCustomer[customer_id]` → `FactExperimentUsers[customer_id]`
- `DimRider[rider_id]` → `FactOrders[rider_id]`
- `DimExperimentGroup[experiment_group]` → `FactOrders[experiment_group]`
- `DimExperimentGroup[experiment_group]` → `FactExperimentUsers[experiment_group]`

Avoid fact-to-fact joins and bidirectional relationships. `FactStoreNightCosts` must remain at store-night grain; never merge its fixed cost into each order row.

## Date and time setup

- Set `DimDate[date]` as the date table date column.
- Sort `DimDate[week_label]` by `DimDate[week_num]`.
- Sort `DimTime[hour_band]` by `DimTime[hour_band_sort]`.
- Use IST-normalized `created_at_ist` to derive `date_key`, `hour_ist`, `week_num`, `is_night`, and `since_launch`.
- Night means 00:00:00 IST inclusive through 04:00:00 IST exclusive (`hour_ist` 0–3).
- Launch starts 2026-09-28 00:00:00 IST.

## Suggested field types

- IDs and labels: Text.
- Date columns: Date.
- Timestamp columns: Date/Time.
- Counts and hour/week sort keys: Whole Number.
- Currency fields: Fixed Decimal Number where possible; format as INR.
- Rates: Decimal Number, formatted as percentage.
- Flags: True/False.

## Required columns referenced by the DAX pack

`FactOrders`: `order_id`, `customer_id`, `store_id`, `city`, `date_key`, `hour_ist`, `experiment_group`, `gmv`, `refund_amount`, `net_gmv`, `discount`, `delivery_fee`, `net_revenue`, `rider_cost_per_order`, `packaging_cost`, `variable_contribution_margin`, `promised_minutes`, `delivered_minutes`, `is_night`, `since_launch`, `is_on_time`.

`FactStoreNightCosts`: `store_night_key`, `date_key`, `store_id`, `city`, `night_store_cost`, `night_orders`.

`FactExperimentUsers`: `customer_id`, `city`, `experiment_group`, `night_orders_since_launch`, `since_orders`, `since_var_cm`, `night_var_cm`.

`DimDate`: `date_key`, `date`, `week_num`, `week_label`, `is_since_launch`.

`DimTime`: `hour_ist`, `day_night`, `hour_band`, `hour_band_sort`.

## If your export filenames differ

Load the equivalent tables and rename them in Power Query to the exact names above. Do not invent missing fields; derive them in the upstream cleaning/export pipeline and validate against the source report.
