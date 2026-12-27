-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Reusable Analytical View: Daypart Performance (Since Launch)
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_daypart_performance AS
WITH dp_orders AS (
    SELECT
        day_part,
        COUNT(*) AS orders,
        SUM(gmv) AS gmv_raw,
        SUM(refund_amount) AS refund_raw,
        SUM(net_revenue) AS net_rev_raw,
        SUM(variable_contribution_margin) AS var_cm_raw,
        SUM(CASE WHEN on_time_flag THEN 1 ELSE 0 END) AS on_time_orders
    FROM src_gold.fact_orders
    WHERE is_since_launch = TRUE
      AND is_analytics_eligible = TRUE
      AND is_test = FALSE
      AND status = 'DELIVERED'
    GROUP BY day_part
),
fixed_night AS (
    SELECT SUM(s.fixed_store_night_cost) AS fixed_cost_raw
    FROM src_gold.fact_store_night_costs s
    JOIN src_gold.dim_date d
        ON s.date_key = d.date_key
    WHERE d.is_since_launch = TRUE
      AND d.is_experiment_period = TRUE
)
SELECT
    o.day_part,
    o.orders,
    ROUND(o.gmv_raw / o.orders, 2) AS aov,
    ROUND(100.0 * o.refund_raw / o.gmv_raw, 2) AS refund_rate_pct,
    ROUND(100.0 * o.on_time_orders / o.orders, 2) AS on_time_pct,
    ROUND(o.net_rev_raw, 2) AS net_revenue,
    ROUND(o.var_cm_raw, 2) AS variable_cm,
    ROUND(CASE WHEN o.day_part = 'Night' THEN f.fixed_cost_raw ELSE 0.0 END, 2) AS fixed_store_night_cost,
    ROUND(o.var_cm_raw - CASE WHEN o.day_part = 'Night' THEN f.fixed_cost_raw ELSE 0.0 END, 2) AS operational_cm
FROM dp_orders o
CROSS JOIN fixed_night f
ORDER BY o.day_part DESC;
