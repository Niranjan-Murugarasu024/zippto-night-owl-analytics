-- ============================================================
-- Validation 003: Fact Grain Integrity
-- ============================================================

WITH diffs AS (
    SELECT
        (SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM src_gold.fact_orders) AS fo_dup,
        (SELECT COUNT(*) - COUNT(DISTINCT refund_id) FROM src_gold.fact_refunds) AS fr_dup,
        (SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM src_gold.fact_cancelled_orders) AS fc_dup,
        (SELECT COUNT(*) - COUNT(DISTINCT customer_id) FROM src_gold.fact_experiment_users) AS feu_dup,
        (SELECT COUNT(*) FROM src_gold.fact_experiment_user_week) - (SELECT COUNT(*) FROM (SELECT DISTINCT customer_id, week_start_date FROM src_gold.fact_experiment_user_week)) AS feuw_dup,
        (SELECT COUNT(*) FROM src_gold.fact_store_night_costs) - (SELECT COUNT(*) FROM (SELECT DISTINCT store_id, night_date FROM src_gold.fact_store_night_costs)) AS fsnc_dup
)
SELECT
    'VAL-GRN-001' AS check_id,
    'Fact Grain' AS category,
    'All 6 Gold fact tables have 100% unique declared grains' AS description,
    CASE WHEN (fo_dup + fr_dup + fc_dup + feu_dup + feuw_dup + fsnc_dup) = 0 THEN 'PASS' ELSE 'FAIL' END AS status,
    'total_dups=' || (fo_dup + fr_dup + fc_dup + feu_dup + feuw_dup + fsnc_dup) AS actual_value,
    'total_dups=0' AS expected_value,
    (fo_dup + fr_dup + fc_dup + feu_dup + feuw_dup + fsnc_dup) AS discrepancy_count
FROM diffs;
