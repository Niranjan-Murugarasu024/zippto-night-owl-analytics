-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q02
-- Business Question: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
-- Grain: City (4 canonical cities)
-- Source Tables: src_gold.fact_orders, src_gold.dim_city
-- Business Rules: net_gmv = gmv - refund_amount; since_launch = created_at_ist >= 2026-09-28
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q02_city_net_gmv AS
WITH since_launch_orders AS (
    SELECT
        c.city,
        o.order_id,
        o.gmv,
        o.refund_amount,
        o.net_gmv
    FROM src_gold.fact_orders o
    JOIN src_gold.dim_city c
        ON o.city_key = c.city_key
    WHERE o.is_since_launch = TRUE
      AND o.is_analytics_eligible = TRUE
      AND o.is_test = FALSE
      AND o.status = 'DELIVERED'
),
city_agg AS (
    SELECT
        city,
        COUNT(*) AS delivered_orders,
        SUM(gmv) AS gross_gmv_raw,
        SUM(refund_amount) AS total_refunds_raw,
        SUM(net_gmv) AS net_gmv_raw
    FROM since_launch_orders
    GROUP BY city
)
SELECT
    city,
    delivered_orders,
    ROUND(gross_gmv_raw, 2) AS gross_gmv,
    ROUND(total_refunds_raw, 2) AS total_refunds,
    ROUND(net_gmv_raw, 2) AS net_gmv,
    RANK() OVER (ORDER BY net_gmv_raw DESC) AS city_rank
FROM city_agg
ORDER BY net_gmv_raw DESC;
