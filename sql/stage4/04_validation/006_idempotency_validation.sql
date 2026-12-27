-- ============================================================
-- Validation 006: Idempotency & Control Log Integrity
-- ============================================================

SELECT
    'VAL-IDM-001' AS check_id,
    'Idempotency' AS category,
    'All applied migrations succeeded and SCD tables match exact source cardinalities' AS description,
    CASE
        WHEN (SELECT COUNT(*) FROM control.schema_migrations WHERE execution_status <> 'SUCCESS') = 0
         AND (SELECT COUNT(*) FROM dw.dim_customer_scd1) = (SELECT COUNT(*) FROM src_gold.dim_customer)
         AND (SELECT COUNT(*) FROM dw.dim_store_scd2 WHERE is_current = TRUE) = (SELECT COUNT(*) FROM src_gold.dim_store)
        THEN 'PASS' ELSE 'FAIL'
    END AS status,
    'migrations=' || (SELECT COUNT(*) FROM control.schema_migrations) || ', scd1=' || (SELECT COUNT(*) FROM dw.dim_customer_scd1) AS actual_value,
    '0 failed migrations; scd1=42000; scd2_current=28' AS expected_value,
    0::BIGINT AS discrepancy_count;
