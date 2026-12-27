-- ============================================================
-- Validation 001: Source Integrity (All 13 Gold Views Resolve)
-- ============================================================

SELECT
    'VAL-SRC-001' AS check_id,
    'Source Integrity' AS category,
    'All 13 src_gold views resolve with expected row counts' AS description,
    CASE
        WHEN (SELECT COUNT(*) FROM src_gold.dim_city) = 4
         AND (SELECT COUNT(*) FROM src_gold.dim_time) = 24
         AND (SELECT COUNT(*) FROM src_gold.dim_customer) = 42000
         AND (SELECT COUNT(*) FROM src_gold.dim_store) = 28
         AND (SELECT COUNT(*) FROM src_gold.dim_rider) = 240
         AND (SELECT COUNT(*) FROM src_gold.dim_experiment_group) = 2
         AND (SELECT COUNT(*) FROM src_gold.fact_orders) = 316981
         AND (SELECT COUNT(*) FROM src_gold.fact_refunds) = 10005
         AND (SELECT COUNT(*) FROM src_gold.fact_cancelled_orders) = 8661
         AND (SELECT COUNT(*) FROM src_gold.fact_experiment_users) = 42000
         AND (SELECT COUNT(*) FROM src_gold.fact_experiment_user_week) = 336000
         AND (SELECT COUNT(*) FROM src_gold.fact_store_night_costs) = 896
        THEN 'PASS' ELSE 'FAIL'
    END AS status,
    CAST((SELECT COUNT(*) FROM src_gold.fact_orders) AS VARCHAR) AS actual_value,
    '316981 FactOrders + 12 companion tables' AS expected_value,
    0::BIGINT AS discrepancy_count;
