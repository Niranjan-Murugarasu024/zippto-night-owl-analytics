-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Reusable Analytical View: Refund Performance
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_refund_performance AS
SELECT
    c.city AS original_order_city,
    orig_d.date AS original_order_date,
    orig_d.is_since_launch AS original_order_since_launch,
    ref_d.date AS refund_date,
    CASE WHEN orig_t.is_night THEN 'Night' ELSE 'Day' END AS original_order_daypart,
    COUNT(*) AS refund_transaction_count,
    ROUND(SUM(r.refund_amount), 2) AS refund_amount
FROM src_gold.fact_refunds r
JOIN src_gold.fact_orders o
    ON r.original_order_id = o.order_id
JOIN src_gold.dim_city c
    ON o.city_key = c.city_key
JOIN src_gold.dim_date orig_d
    ON r.original_order_date_key = orig_d.date_key
JOIN src_gold.dim_date ref_d
    ON r.refund_date_key = ref_d.date_key
JOIN src_gold.dim_time orig_t
    ON o.time_key = orig_t.time_key
GROUP BY 1, 2, 3, 4, 5
ORDER BY original_order_date ASC, original_order_city ASC;
