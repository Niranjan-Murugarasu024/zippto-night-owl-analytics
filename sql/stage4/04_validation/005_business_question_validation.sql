-- ============================================================
-- Validation 005: Business Question Reconciliation (Q01-Q12) & Audit-Run Integrity
-- ============================================================

WITH lineage_check AS (
    SELECT
        COUNT(DISTINCT audit_run_id) AS complete_success_runs
    FROM (
        SELECT audit_run_id
        FROM audit.bronze_silver_lineage_metrics
        WHERE audit_status = 'SUCCESS'
        GROUP BY audit_run_id
        HAVING COUNT(DISTINCT metric_key) = 6
    )
)
SELECT
    'VAL-BQ-001' AS check_id,
    'Business Questions' AS category,
    'Q01, Q03, Q10, Q11, Q12 match verified historical targets with complete single-run lineage metrics' AS description,
    CASE
        WHEN (SELECT delivered_orders_all_16_weeks FROM mart.vw_q01_delivered_orders) = 316981
         AND (SELECT night_orders FROM mart.vw_q03_night_order_share) = 29343
         AND (SELECT complete_success_runs FROM lineage_check) >= 1
         AND (SELECT duplicate_order_rows_removed FROM mart.vw_q10_duplicate_orders) = 3702
         AND (SELECT raw_utc_rows FROM mart.vw_q11_utc_timestamp_records) = 102224
         AND (SELECT SUM(assigned_users) FROM mart.vw_q12_experiment_night_orders) = 42000
        THEN 'PASS' ELSE 'FAIL'
    END AS status,
    'Q01=' || (SELECT delivered_orders_all_16_weeks FROM mart.vw_q01_delivered_orders)
    || ', Q03_night=' || (SELECT night_orders FROM mart.vw_q03_night_order_share)
    || ', Q10=' || COALESCE(CAST((SELECT duplicate_order_rows_removed FROM mart.vw_q10_duplicate_orders) AS VARCHAR), 'NULL')
    || ', Q11=' || COALESCE(CAST((SELECT raw_utc_rows FROM mart.vw_q11_utc_timestamp_records) AS VARCHAR), 'NULL')
    || ', Q12_users=' || (SELECT SUM(assigned_users) FROM mart.vw_q12_experiment_night_orders) AS actual_value,
    'Q01=316981, Q03=29343, Q10=3702, Q11=102224, Q12=42000' AS expected_value,
    0::BIGINT AS discrepancy_count;
