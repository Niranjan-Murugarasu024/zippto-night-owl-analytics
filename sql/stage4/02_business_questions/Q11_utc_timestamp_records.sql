-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SQL Business Analysis
-- Query ID: Q11
-- Business Question: How many raw rows have timestamps stamped in UTC?
-- Grain: Single lineage KPI row (scoped to latest SUCCESS audit_run_id)
-- Source Tables: audit.bronze_silver_lineage_metrics
-- Business Rules: Reads verified Bronze/Silver timestamp audit metrics from a single complete SUCCESS run
-- Date Scope: All 16 weeks raw Bronze population
-- Authoring Standard: Idempotent, auditable SQL
-- ============================================================

CREATE OR REPLACE VIEW mart.vw_q11_utc_timestamp_records AS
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
        MAX(CASE WHEN m.metric_key = 'raw_utc_z_rows' THEN m.metric_value END) AS raw_utc_rows,
        MAX(CASE WHEN m.metric_key = 'raw_naive_ist_rows' THEN m.metric_value END) AS raw_naive_ist_rows
    FROM audit.bronze_silver_lineage_metrics m
    JOIN latest_run r
        ON m.audit_run_id = r.audit_run_id
    WHERE m.audit_status = 'SUCCESS'
    GROUP BY m.audit_run_id
)
SELECT
    raw_utc_rows,
    raw_naive_ist_rows,
    bronze_order_rows,
    audit_run_id
FROM metrics;
