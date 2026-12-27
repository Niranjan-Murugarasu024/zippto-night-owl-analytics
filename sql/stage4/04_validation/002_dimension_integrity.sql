-- ============================================================
-- Validation 002: SCD1 & SCD2 Dimension Integrity
-- ============================================================

WITH scd1_dups AS (
    SELECT COUNT(*) AS n FROM (SELECT customer_id FROM dw.dim_customer_scd1 GROUP BY customer_id HAVING COUNT(*) > 1)
),
scd2_multi AS (
    SELECT COUNT(*) AS n FROM (SELECT store_id FROM dw.dim_store_scd2 WHERE is_current = TRUE GROUP BY store_id HAVING COUNT(*) > 1)
),
scd2_overlap AS (
    SELECT COUNT(*) AS n
    FROM dw.dim_store_scd2 a
    JOIN dw.dim_store_scd2 b
        ON a.store_id = b.store_id AND a.store_sk < b.store_sk
       AND a.valid_from_utc < b.valid_to_utc AND b.valid_from_utc < a.valid_to_utc
)
SELECT
    'VAL-DIM-001' AS check_id,
    'Dimension Integrity' AS category,
    'SCD1 customers unique; SCD2 stores have single current version and zero overlapping intervals' AS description,
    CASE
        WHEN (SELECT n FROM scd1_dups) = 0
         AND (SELECT n FROM scd2_multi) = 0
         AND (SELECT n FROM scd2_overlap) = 0
         AND (SELECT COUNT(*) FROM dw.dim_customer_scd1) = 42000
         AND (SELECT COUNT(*) FROM dw.dim_store_scd2 WHERE is_current = TRUE) = 28
        THEN 'PASS' ELSE 'FAIL'
    END AS status,
    'scd1=' || (SELECT COUNT(*) FROM dw.dim_customer_scd1) || ', scd2_curr=' || (SELECT COUNT(*) FROM dw.dim_store_scd2 WHERE is_current = TRUE) AS actual_value,
    'scd1=42000, scd2_curr=28, dups=0, overlaps=0' AS expected_value,
    (SELECT n FROM scd1_dups) + (SELECT n FROM scd2_multi) + (SELECT n FROM scd2_overlap) AS discrepancy_count;
