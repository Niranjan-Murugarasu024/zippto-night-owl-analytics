-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q05
-- Business Question: What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?
-- Grain: Daypart (Night, Day)
-- Source Tables: src_gold.fact_orders
-- Business Rules: on_time_flag = (delivered_minutes IS NOT NULL AND delivered_minutes <= promised_minutes)
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q05_on_time_delivery AS
WITH since_launch_orders AS (
    SELECT
        day_part,
        on_time_flag
    FROM src_gold.fact_orders
    WHERE is_since_launch = TRUE
      AND is_analytics_eligible = TRUE
      AND is_test = FALSE
      AND status = 'DELIVERED'
)
SELECT
    day_part AS day_night,
    SUM(CASE WHEN on_time_flag THEN 1 ELSE 0 END) AS on_time_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN on_time_flag THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct
FROM since_launch_orders
GROUP BY day_part
ORDER BY day_part DESC;
