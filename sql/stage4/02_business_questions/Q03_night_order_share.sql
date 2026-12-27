-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q03
-- Business Question: What share of orders since launch are night orders (%)?
-- Grain: Single portfolio KPI row
-- Source Tables: src_gold.fact_orders
-- Business Rules: Night = 00:00 <= hour_ist < 04:00; denominator = all delivered orders since launch
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q03_night_order_share AS
WITH since_launch_orders AS (
    SELECT
        order_id,
        is_night_order
    FROM src_gold.fact_orders
    WHERE is_since_launch = TRUE
      AND is_analytics_eligible = TRUE
      AND is_test = FALSE
      AND status = 'DELIVERED'
)
SELECT
    SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND(100.0 * SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_order_share_pct
FROM since_launch_orders;
