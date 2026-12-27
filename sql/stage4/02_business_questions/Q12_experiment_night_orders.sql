-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q12
-- Business Question: Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?
-- Grain: Experiment group (free_delivery, control) with relative lift
-- Source Tables: src_gold.fact_experiment_users
-- Business Rules: Intention-to-treat denominator = all 42,000 assigned users including zero-order users
-- Date Scope: Since launch (2026-09-28 to 2026-11-22 IST)
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q12_experiment_night_orders AS
WITH grp AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(post_assignment_night_orders) AS total_night_orders,
        1.0 * SUM(post_assignment_night_orders) / COUNT(*) AS night_orders_per_user_raw
    FROM src_gold.fact_experiment_users
    GROUP BY experiment_group
),
control_rate AS (
    SELECT
        night_orders_per_user_raw AS ctrl_rate
    FROM grp
    WHERE experiment_group = 'control'
)
SELECT
    g.experiment_group,
    g.assigned_users,
    g.total_night_orders,
    ROUND(g.night_orders_per_user_raw, 6) AS night_orders_per_user,
    ROUND(100.0 * (g.night_orders_per_user_raw - c.ctrl_rate) / c.ctrl_rate, 2) AS lift_vs_control_pct
FROM grp g
CROSS JOIN control_rate c
ORDER BY g.experiment_group DESC;
