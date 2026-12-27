-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SCD1 & SCD2 Dimension Integrity Validation
-- ============================================================

WITH scd1_dups AS (
    SELECT COUNT(*) AS dup_count
    FROM (
        SELECT customer_id FROM dw.dim_customer_scd1 GROUP BY customer_id HAVING COUNT(*) > 1
    )
),
scd2_multi_current AS (
    SELECT COUNT(*) AS multi_current_count
    FROM (
        SELECT store_id FROM dw.dim_store_scd2 WHERE is_current = TRUE GROUP BY store_id HAVING COUNT(*) > 1
    )
),
scd2_overlaps AS (
    SELECT COUNT(*) AS overlap_count
    FROM dw.dim_store_scd2 a
    JOIN dw.dim_store_scd2 b
        ON a.store_id = b.store_id
        AND a.store_sk < b.store_sk
        AND a.valid_from_utc < b.valid_to_utc
        AND b.valid_from_utc < a.valid_to_utc
)
SELECT
    (SELECT COUNT(*) FROM dw.dim_customer_scd1) AS scd1_customer_rows,
    (SELECT dup_count FROM scd1_dups) AS scd1_duplicate_keys,
    (SELECT COUNT(*) FROM dw.dim_store_scd2) AS scd2_store_total_versions,
    (SELECT COUNT(*) FROM dw.dim_store_scd2 WHERE is_current = TRUE) AS scd2_store_current_rows,
    (SELECT multi_current_count FROM scd2_multi_current) AS scd2_multi_current_keys,
    (SELECT overlap_count FROM scd2_overlaps) AS scd2_overlapping_intervals;
