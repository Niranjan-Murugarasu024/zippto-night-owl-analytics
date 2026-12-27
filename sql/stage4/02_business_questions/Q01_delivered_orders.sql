-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q01
-- Business Question: How many delivered orders are there after cleaning (all 16 weeks)?
-- Grain: Single portfolio KPI row
-- Source Tables: src_gold.fact_orders
-- Business Rules: Analytics-eligible, non-test DELIVERED base orders
-- Date Scope: All 16 weeks (2026-08-03 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q01_delivered_orders AS
WITH eligible_orders AS (
    SELECT
        order_id
    FROM src_gold.fact_orders
    WHERE is_analytics_eligible = TRUE
      AND is_test = FALSE
      AND status = 'DELIVERED'
)
SELECT
    COUNT(*) AS delivered_orders_all_16_weeks
FROM eligible_orders;
