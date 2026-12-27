-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q04
-- Business Question: What is the average order value (GMV) of night orders and of day orders since launch?
-- Grain: Daypart (Night, Day)
-- Source Tables: src_gold.fact_orders
-- Business Rules: AOV = SUM(gmv) / COUNT(*) for delivered orders since launch
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q04_night_day_aov AS
WITH since_launch_orders AS (
    SELECT
        day_part,
        gmv
    FROM src_gold.fact_orders
    WHERE is_since_launch = TRUE
      AND is_analytics_eligible = TRUE
      AND is_test = FALSE
      AND status = 'DELIVERED'
)
SELECT
    day_part AS day_night,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM since_launch_orders
GROUP BY day_part
ORDER BY day_part DESC;
