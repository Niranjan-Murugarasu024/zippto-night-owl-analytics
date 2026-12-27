-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Reusable Analytical View: Experiment Descriptives
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_experiment_descriptives AS
SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    ROUND(100.0 * AVG(CASE WHEN overall_customer_converted THEN 1.0 ELSE 0.0 END), 2) AS delivered_conversion_pct,
    ROUND(100.0 * AVG(CASE WHEN night_customer_converted THEN 1.0 ELSE 0.0 END), 2) AS night_conversion_pct,
    ROUND(AVG(post_assignment_total_orders), 4) AS orders_per_assigned_user,
    ROUND(AVG(post_assignment_night_orders), 4) AS night_orders_per_assigned_user,
    ROUND(AVG(post_assignment_total_gmv), 2) AS gmv_per_assigned_user,
    ROUND(AVG(post_assignment_total_variable_cm), 2) AS variable_cm_per_assigned_user
FROM src_gold.fact_experiment_users
GROUP BY experiment_group
ORDER BY experiment_group DESC;
