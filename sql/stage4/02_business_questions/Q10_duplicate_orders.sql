-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q10
-- Business Question: How many duplicate order rows did you remove?
-- Grain: Single lineage KPI row (scoped to latest SUCCESS audit_run_id)
-- Source Tables: audit.bronze_silver_lineage_metrics
-- Business Rules: Reads verified Bronze-to-Silver deduplication audit metrics from a single complete SUCCESS run
-- Date Scope: All 16 weeks raw Bronze population
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q10_duplicate_orders AS
WITH latest_run AS (
    SELECT audit_run_id
    FROM audit.bronze_silver_lineage_metrics
    WHERE audit_status = 'SUCCESS'
    GROUP BY audit_run_id
    HAVING COUNT(DISTINCT metric_key) >= 6
    ORDER BY MAX(recorded_at_utc) DESC
    LIMIT 1
),
metrics AS (
    SELECT
        m.audit_run_id,
        MAX(CASE WHEN m.metric_key = 'bronze_order_rows' THEN m.metric_value END) AS bronze_order_rows,
        MAX(CASE WHEN m.metric_key = 'stage_a_exact_duplicates_removed' THEN m.metric_value END) AS exact_duplicate_extra_rows,
        MAX(CASE WHEN m.metric_key = 'stage_b_normalized_duplicates_removed' THEN m.metric_value END) AS normalized_duplicate_extra_rows,
        MAX(CASE WHEN m.metric_key = 'stage_c_conflicting_rows_quarantined' THEN m.metric_value END) AS conflicting_rows_quarantined
    FROM audit.bronze_silver_lineage_metrics m
    JOIN latest_run r
        ON m.audit_run_id = r.audit_run_id
    WHERE m.audit_status = 'SUCCESS'
    GROUP BY m.audit_run_id
)
SELECT
    bronze_order_rows,
    exact_duplicate_extra_rows,
    normalized_duplicate_extra_rows,
    exact_duplicate_extra_rows + normalized_duplicate_extra_rows AS duplicate_order_rows_removed,
    conflicting_rows_quarantined,
    audit_run_id
FROM metrics;
