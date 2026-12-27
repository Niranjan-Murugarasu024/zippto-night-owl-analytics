-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q06
-- Business Question: What is the contribution margin per order for night and for day orders since launch?
-- Grain: Daypart (Night, Day)
-- Source Tables: src_gold.fact_orders, src_gold.fact_store_night_costs
-- Business Rules: Operational CM = SUM(variable_contribution_margin) - SUM(fixed_store_night_cost) for Night
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q06_contribution_margin AS
WITH order_agg AS (
    SELECT
        day_part,
        COUNT(*) AS orders,
        SUM(net_revenue) AS net_revenue_raw,
        SUM(rider_cost) AS rider_cost_raw,
        SUM(packaging_cost) AS packaging_cost_raw,
        SUM(variable_contribution_margin) AS variable_cm_raw
    FROM src_gold.fact_orders
    WHERE is_since_launch = TRUE
      AND is_analytics_eligible = TRUE
      AND is_test = FALSE
      AND status = 'DELIVERED'
    GROUP BY day_part
),
fixed_night AS (
    SELECT
        SUM(s.fixed_store_night_cost) AS total_night_store_cost_raw
    FROM src_gold.fact_store_night_costs s
    JOIN src_gold.dim_date d
        ON s.date_key = d.date_key
    WHERE d.is_since_launch = TRUE
      AND d.is_experiment_period = TRUE
)
SELECT
    o.day_part AS day_night,
    o.orders,
    ROUND(o.net_revenue_raw, 2) AS net_revenue,
    ROUND(o.rider_cost_raw, 2) AS rider_cost,
    ROUND(o.packaging_cost_raw, 2) AS packaging_cost,
    ROUND(o.variable_cm_raw, 2) AS variable_cm,
    ROUND(CASE WHEN o.day_part = 'Night' THEN f.total_night_store_cost_raw ELSE 0.0 END, 2) AS night_store_cost,
    ROUND(o.variable_cm_raw - CASE WHEN o.day_part = 'Night' THEN f.total_night_store_cost_raw ELSE 0.0 END, 2) AS total_cm,
    ROUND((o.variable_cm_raw - CASE WHEN o.day_part = 'Night' THEN f.total_night_store_cost_raw ELSE 0.0 END) / o.orders, 2) AS cm_per_order
FROM order_agg o
CROSS JOIN fixed_night f
ORDER BY o.day_part DESC;
