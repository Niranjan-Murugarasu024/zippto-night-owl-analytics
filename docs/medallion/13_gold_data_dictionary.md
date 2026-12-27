# 13. Gold Data Dictionary

## Dimensions (`data/gold/dimensions/`)
- `DimDate` (`113` rows, `16` cols, PK `date_key`): `date_key` (`int64`), `date`, `year`, `quarter`, `month_number`, `month_name`, `day_of_month`, `day_of_week`, `day_name`, `week_start_date`, `week_number` (`W1..W17`), `week_label`, `is_weekend`, `is_since_launch`, `is_experiment_period`, `days_from_launch`.
- `DimTime` (`24` rows, `7` cols, PK `time_key`): `time_key` (`int64`), `hour`, `hour_label`, `time_band`, `day_part`, `is_night`, `is_day`.
- `DimCity` (`4` rows, `2` cols, PK `city_key`): `city_key` (`int64`), `city` (`string`).
- `DimCustomer` (`42,000` rows, `5` cols, PK `customer_key`): `customer_key`, `customer_id`, `city_key`, `city`, `signup_date`.
- `DimStore` (`28` rows, `5` cols, PK `store_key`): `store_key`, `store_id`, `city_key`, `city`, `night_enabled`.
- `DimRider` (`240` rows, `4` cols, PK `rider_key`): `rider_key`, `rider_id`, `city_key`, `city`.
- `DimExperimentGroup` (`2` rows, `2` cols, PK `experiment_group_key`): `experiment_group_key`, `experiment_group`.

## Facts (`data/gold/facts/`)
- `FactOrders` (`316,981` rows, `39` cols, PK `order_id`): Business IDs, 6 dimension keys, IST temporal flags, SLA (`promised_minutes`, `delivered_minutes`, `on_time_flag`), financial measures (`gmv`, `refund_amount`, `refund_transaction_count`, `net_gmv`, `discount`, `delivery_fee`, `net_revenue`, `rider_cost`, `packaging_cost`, `variable_contribution_margin`), and 5 lineage columns.
- `FactRefunds` (`10,005` rows, `17` cols, PK `refund_id`): `original_order_id`, `refunded_at_ist`, `refund_date_key`, `refund_time_key`, `original_order_date_key`, `customer_key`, `store_key`, `city_key`, `refund_amount`, `gmv`, `is_analytics_eligible`, and 5 lineage columns.
- `FactCancelledOrders` (`8,661` rows, `27` cols, PK `order_id`): Business IDs, 6 dimension keys, IST attributes, `promised_minutes`, `status`, `source_system`, `gmv`, `discount`, `delivery_fee`, eligibility flags, and 5 lineage columns.
- `FactExperimentUsers` (`42,000` rows, `25` cols, PK `customer_id`): Assignment attributes, pre-assignment baselines (`pre_assignment_*`), post-assignment outcomes (`post_assignment_*`), and conversion flags.
- `FactExperimentUserWeek` (`336,000` rows, `13` cols, PK `(customer_id, week_start_date)`): `experiment_group_key`, `week_number` (`9..16`), `is_complete_week`, and weekly order/GMV/revenue/CM metrics.
- `FactStoreNightCosts` (`896` rows, `8` cols, PK `(store_id, night_date)`): `store_key`, `city_key`, `date_key`, `operational_night_number` (`1..56`), `night_enabled`, `fixed_store_night_cost`.
