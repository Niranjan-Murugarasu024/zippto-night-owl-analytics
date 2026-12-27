-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Immutable Gold Source Views (src_gold)
-- Note: {GOLD_DIR} is resolved dynamically by source_registration.py
-- ============================================================

CREATE OR REPLACE VIEW src_gold.dim_date AS
SELECT
    date_key, date, year, quarter, month_number, month_name,
    day_of_month, day_of_week, day_name, week_start_date,
    week_number, week_label, is_weekend, is_since_launch,
    is_experiment_period, days_from_launch
FROM read_parquet('{GOLD_DIR}/dimensions/DimDate.parquet');

CREATE OR REPLACE VIEW src_gold.dim_time AS
SELECT
    time_key, hour, hour_label, time_band, day_part, is_night, is_day
FROM read_parquet('{GOLD_DIR}/dimensions/DimTime.parquet');

CREATE OR REPLACE VIEW src_gold.dim_city AS
SELECT
    city_key, city
FROM read_parquet('{GOLD_DIR}/dimensions/DimCity.parquet');

CREATE OR REPLACE VIEW src_gold.dim_customer AS
SELECT
    customer_key, customer_id, city_key, city, signup_date
FROM read_parquet('{GOLD_DIR}/dimensions/DimCustomer.parquet');

CREATE OR REPLACE VIEW src_gold.dim_store AS
SELECT
    store_key, store_id, city_key, city, night_enabled
FROM read_parquet('{GOLD_DIR}/dimensions/DimStore.parquet');

CREATE OR REPLACE VIEW src_gold.dim_rider AS
SELECT
    rider_key, rider_id, city_key, city
FROM read_parquet('{GOLD_DIR}/dimensions/DimRider.parquet');

CREATE OR REPLACE VIEW src_gold.dim_experiment_group AS
SELECT
    experiment_group_key, experiment_group
FROM read_parquet('{GOLD_DIR}/dimensions/DimExperimentGroup.parquet');

CREATE OR REPLACE VIEW src_gold.fact_orders AS
SELECT
    order_id, customer_id, store_id, rider_id,
    date_key, time_key, city_key, customer_key, store_key, rider_key,
    created_at_ist, order_date, order_hour, day_part, time_band,
    is_night_order, is_since_launch,
    promised_minutes, delivered_minutes, on_time_flag, status, source_system,
    is_test, is_analytics_eligible,
    gmv, refund_amount, refund_transaction_count, net_gmv,
    discount, delivery_fee, net_revenue,
    rider_cost, packaging_cost, variable_contribution_margin,
    _source_file, _ingestion_timestamp_utc, _source_file_hash, _ingestion_batch_id, _bronze_row_number
FROM read_parquet('{GOLD_DIR}/facts/FactOrders.parquet');

CREATE OR REPLACE VIEW src_gold.fact_refunds AS
SELECT
    refund_id, original_order_id, refunded_at_ist,
    refund_date_key, refund_time_key, original_order_date_key,
    customer_key, store_key, city_key,
    refund_amount, gmv, is_analytics_eligible,
    _source_file, _ingestion_timestamp_utc, _source_file_hash, _ingestion_batch_id, _bronze_row_number
FROM read_parquet('{GOLD_DIR}/facts/FactRefunds.parquet');

CREATE OR REPLACE VIEW src_gold.fact_cancelled_orders AS
SELECT
    order_id, customer_id, store_id, rider_id,
    date_key, time_key, city_key, customer_key, store_key, rider_key,
    created_at_ist, order_hour, day_part, is_since_launch,
    promised_minutes, status, source_system,
    gmv, discount, delivery_fee, is_test, is_analytics_eligible,
    _source_file, _ingestion_timestamp_utc, _source_file_hash, _ingestion_batch_id, _bronze_row_number
FROM read_parquet('{GOLD_DIR}/facts/FactCancelledOrders.parquet');

CREATE OR REPLACE VIEW src_gold.fact_experiment_users AS
SELECT
    customer_id, customer_key, experiment_group_key, experiment_group,
    city_key, assigned_at_ist, signup_date,
    pre_assignment_orders, pre_assignment_night_orders, pre_assignment_day_orders,
    pre_assignment_gmv, pre_assignment_customer_activity,
    post_assignment_total_orders, post_assignment_night_orders, post_assignment_day_orders,
    post_assignment_total_gmv, post_assignment_night_gmv, post_assignment_total_refunds,
    post_assignment_total_net_revenue, post_assignment_night_net_revenue,
    post_assignment_total_variable_cm, post_assignment_night_variable_cm,
    night_customer_converted, overall_customer_converted, has_any_post_assignment_order
FROM read_parquet('{GOLD_DIR}/facts/FactExperimentUsers.parquet');

CREATE OR REPLACE VIEW src_gold.fact_experiment_user_week AS
SELECT
    customer_id, experiment_group_key,
    week_start_date, week_number, is_complete_week,
    weekly_total_orders, weekly_night_orders, weekly_day_orders,
    weekly_gmv, weekly_net_revenue, weekly_variable_cm,
    weekly_night_variable_cm, weekly_night_customer_converted
FROM read_parquet('{GOLD_DIR}/facts/FactExperimentUserWeek.parquet');

CREATE OR REPLACE VIEW src_gold.fact_store_night_costs AS
SELECT
    store_key, store_id, city_key,
    night_date, date_key, operational_night_number,
    night_enabled, fixed_store_night_cost
FROM read_parquet('{GOLD_DIR}/facts/FactStoreNightCosts.parquet');
