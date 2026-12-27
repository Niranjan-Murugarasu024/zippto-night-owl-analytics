-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Reusable Analytical View: City Performance (Since Launch)
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_city_performance AS
WITH city_orders AS (
    SELECT
        c.city,
        COUNT(*) AS delivered_orders,
        SUM(o.gmv) AS gmv_raw,
        SUM(o.refund_amount) AS refund_amount_raw,
        SUM(o.net_gmv) AS net_gmv_raw,
        SUM(o.net_revenue) AS net_revenue_raw,
        SUM(o.variable_contribution_margin) AS variable_cm_raw
    FROM src_gold.fact_orders o
    JOIN src_gold.dim_city c
        ON o.city_key = c.city_key
    WHERE o.is_since_launch = TRUE
      AND o.is_analytics_eligible = TRUE
      AND o.is_test = FALSE
      AND o.status = 'DELIVERED'
    GROUP BY c.city
),
city_fixed AS (
    SELECT
        c.city,
        SUM(s.fixed_store_night_cost) AS fixed_store_night_cost_raw
    FROM src_gold.fact_store_night_costs s
    JOIN src_gold.dim_city c
        ON s.city_key = c.city_key
    JOIN src_gold.dim_date d
        ON s.date_key = d.date_key
    WHERE d.is_since_launch = TRUE
      AND d.is_experiment_period = TRUE
    GROUP BY c.city
)
SELECT
    o.city,
    o.delivered_orders,
    ROUND(o.gmv_raw, 2) AS gmv,
    ROUND(o.refund_amount_raw, 2) AS refund_amount,
    ROUND(o.net_gmv_raw, 2) AS net_gmv,
    ROUND(o.net_revenue_raw, 2) AS net_revenue,
    ROUND(o.variable_cm_raw, 2) AS variable_cm,
    ROUND(f.fixed_store_night_cost_raw, 2) AS fixed_store_night_cost,
    ROUND(o.variable_cm_raw - f.fixed_store_night_cost_raw, 2) AS operational_cm
FROM city_orders o
JOIN city_fixed f
    ON o.city = f.city
ORDER BY operational_cm DESC;
