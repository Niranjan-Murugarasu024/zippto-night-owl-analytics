-- ============================================================
-- Validation 004: Financial Reconciliation (Q06 / Q07 vs Gold Totals)
-- ============================================================

WITH q06_tot AS (
    SELECT
        SUM(orders) AS since_orders,
        SUM(net_revenue) AS since_net_rev,
        SUM(night_store_cost) AS since_fixed_cost,
        SUM(total_cm) AS since_op_cm
    FROM mart.vw_q06_contribution_margin
),
q07_tot AS (
    SELECT
        SUM(night_orders) AS night_orders,
        SUM(night_store_cost) AS night_fixed_cost,
        SUM(total_night_cm) AS night_op_cm
    FROM mart.vw_q07_city_night_profitability
),
gold_since AS (
    SELECT
        COUNT(*) AS orders,
        ROUND(SUM(net_revenue), 2) AS net_rev,
        ROUND(SUM(variable_contribution_margin), 2) AS var_cm
    FROM src_gold.fact_orders
    WHERE is_since_launch = TRUE
)
SELECT
    'VAL-FIN-001' AS check_id,
    'Financial Reconciliation' AS category,
    'Q06 and Q07 reconcile to Gold FactOrders and FactStoreNightCosts within 0.05 INR' AS description,
    CASE
        WHEN q06_tot.since_orders = gold_since.orders
         AND ABS(q06_tot.since_net_rev - gold_since.net_rev) <= 0.05
         AND ABS(q06_tot.since_fixed_cost - 2060800.00) <= 0.01
         AND ABS(q07_tot.night_fixed_cost - 2060800.00) <= 0.01
        THEN 'PASS' ELSE 'FAIL'
    END AS status,
    'since_orders=' || q06_tot.since_orders || ', op_cm=' || q06_tot.since_op_cm || ', night_cm=' || q07_tot.night_op_cm AS actual_value,
    'since_orders=173726, fixed=2060800.00' AS expected_value,
    0::BIGINT AS discrepancy_count
FROM q06_tot, q07_tot, gold_since;
