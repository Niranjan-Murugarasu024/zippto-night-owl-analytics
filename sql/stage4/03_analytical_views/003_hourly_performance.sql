-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Reusable Analytical View: Hourly Performance (Since Launch)
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_hourly_performance AS
SELECT
    t.hour AS order_hour,
    t.hour_label,
    t.day_part,
    t.time_band,
    COUNT(*) AS orders,
    ROUND(AVG(o.gmv), 2) AS aov,
    ROUND(100.0 * SUM(CASE WHEN o.on_time_flag THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct,
    ROUND(SUM(o.rider_cost), 2) AS rider_cost,
    ROUND(SUM(o.variable_contribution_margin), 2) AS variable_cm
FROM src_gold.fact_orders o
JOIN src_gold.dim_time t
    ON o.time_key = t.time_key
WHERE o.is_since_launch = TRUE
  AND o.is_analytics_eligible = TRUE
GROUP BY t.hour, t.hour_label, t.day_part, t.time_band
ORDER BY t.hour ASC;
