-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q07
-- Business Question: Which city has the most negative contribution margin per night order?
-- Grain: City (ordered ascending by cm_per_night_order)
-- Source Tables: src_gold.fact_orders, src_gold.fact_store_night_costs, src_gold.dim_city
-- Business Rules: Night delivered orders since launch; fixed cost aggregated at city level from store-nights
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q07_city_night_profitability AS
WITH city_night_orders AS (
    SELECT
        c.city,
        COUNT(*) AS night_orders,
        SUM(o.variable_contribution_margin) AS variable_cm_raw
    FROM src_gold.fact_orders o
    JOIN src_gold.dim_city c
        ON o.city_key = c.city_key
    WHERE o.is_since_launch = TRUE
      AND o.is_night_order = TRUE
      AND o.is_analytics_eligible = TRUE
      AND o.is_test = FALSE
      AND o.status = 'DELIVERED'
    GROUP BY c.city
),
city_night_costs AS (
    SELECT
        c.city,
        SUM(s.fixed_store_night_cost) AS night_store_cost_raw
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
    o.night_orders,
    ROUND(o.variable_cm_raw, 2) AS variable_cm,
    ROUND(c.night_store_cost_raw, 2) AS night_store_cost,
    ROUND(o.variable_cm_raw - c.night_store_cost_raw, 2) AS total_night_cm,
    ROUND((o.variable_cm_raw - c.night_store_cost_raw) / o.night_orders, 2) AS cm_per_night_order
FROM city_night_orders o
JOIN city_night_costs c
    ON o.city = c.city
ORDER BY cm_per_night_order ASC;
