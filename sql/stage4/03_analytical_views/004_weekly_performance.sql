-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Reusable Analytical View: Weekly Performance (All 16 Weeks)
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_weekly_performance AS
SELECT
    d.week_number,
    d.week_label,
    d.week_start_date,
    o.day_part,
    COUNT(*) AS orders,
    ROUND(SUM(o.gmv), 2) AS gmv,
    ROUND(SUM(o.net_revenue), 2) AS net_revenue,
    ROUND(SUM(o.variable_contribution_margin), 2) AS variable_cm
FROM src_gold.fact_orders o
JOIN src_gold.dim_date d
    ON o.date_key = d.date_key
WHERE o.is_analytics_eligible = TRUE
GROUP BY d.week_number, d.week_label, d.week_start_date, o.day_part
ORDER BY d.week_number ASC, o.day_part DESC;
