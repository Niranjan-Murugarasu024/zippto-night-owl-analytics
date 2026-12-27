-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q09
-- Business Question: What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?
-- Grain: Daypart (Night, Day)
-- Source Tables: src_gold.fact_orders
-- Business Rules: Original-order cohort attribution via FactOrders.refund_amount / FactOrders.gmv
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q09_refund_rate AS
WITH since_launch_orders AS (
    SELECT
        day_part,
        gmv,
        refund_amount,
        refund_transaction_count
    FROM src_gold.fact_orders
    WHERE is_since_launch = TRUE
      AND is_analytics_eligible = TRUE
      AND is_test = FALSE
      AND status = 'DELIVERED'
)
SELECT
    day_part AS day_night,
    SUM(refund_transaction_count) AS refund_transaction_count,
    SUM(CASE WHEN refund_transaction_count > 0 THEN 1 ELSE 0 END) AS refunded_order_count,
    COUNT(*) AS eligible_delivered_orders,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
FROM since_launch_orders
GROUP BY day_part
ORDER BY day_part DESC;
