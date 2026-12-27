-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q08
-- Business Question: What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?
-- Grain: Single portfolio KPI row
-- Source Tables: src_gold.fact_orders
-- Business Rules: Distinct customer_id among eligible night delivered orders since launch
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q08_night_repeat_customers AS
WITH cust_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM src_gold.fact_orders
    WHERE is_since_launch = TRUE
      AND is_night_order = TRUE
      AND is_analytics_eligible = TRUE
      AND is_test = FALSE
      AND status = 'DELIVERED'
    GROUP BY customer_id
)
SELECT
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    COUNT(*) AS total_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM cust_night;
