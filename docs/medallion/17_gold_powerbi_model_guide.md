# 17. Gold Power BI Model Guide

## Star Schema Relationships
- `FactOrders` -> `DimDate[date_key]`, `DimTime[time_key]`, `DimCity[city_key]`, `DimCustomer[customer_key]`, `DimStore[store_key]`, `DimRider[rider_key]` (`Many:1`, single-direction filter).
- `FactRefunds` -> `DimDate[date_key]` via `refund_date_key` (active) and `original_order_date_key` (inactive, activate via `USERELATIONSHIP` when attributing refunds to original order cohorts).
- `FactCancelledOrders` -> `DimDate`, `DimTime`, `DimCity`, `DimCustomer`, `DimStore`, `DimRider`.
- `FactExperimentUsers` -> `DimCustomer[customer_key]` (`1:1`), `DimExperimentGroup[experiment_group_key]` (`Many:1`).
- `FactExperimentUserWeek` -> `DimExperimentGroup[experiment_group_key]`, `DimCustomer[customer_id]`.
- `FactStoreNightCosts` -> `DimStore[store_key]`, `DimCity[city_key]`, `DimDate[date_key]`.

## DAX & Modeling Rules
- **Transaction-level fields**: `gmv`, `refund_amount`, `net_gmv`, `discount`, `delivery_fee`, `net_revenue`, `rider_cost`, `packaging_cost`, `variable_contribution_margin` live in `FactOrders`.
- **DAX measures**:
  - `Total Variable CM = SUM(FactOrders[variable_contribution_margin])`
  - `Total Fixed Night Cost = SUM(FactStoreNightCosts[fixed_store_night_cost])`
  - `Operational CM = [Total Variable CM] - [Total Fixed Night Cost]`
- **Warnings**:
  - Never subtract `FactStoreNightCosts[fixed_store_night_cost]` inside `FactOrders` row context.
  - Never sum `FactOrders[refund_amount]` and `FactRefunds[refund_amount]` together in the same KPI (double counting).
