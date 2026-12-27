-- ============================================================
-- Migration 003: Audit-Run Integrity for Lineage Metrics (Q10/Q11)
-- Adds audit_run_id, audit_status, source_filename, source_checksum
-- ============================================================

DROP TABLE IF EXISTS audit.bronze_silver_lineage_metrics;

CREATE TABLE audit.bronze_silver_lineage_metrics (
    audit_run_id VARCHAR NOT NULL,
    metric_key VARCHAR NOT NULL,
    metric_value BIGINT NOT NULL,
    audit_status VARCHAR NOT NULL,
    source_filename VARCHAR NOT NULL,
    source_checksum VARCHAR NOT NULL,
    recorded_at_utc TIMESTAMP NOT NULL,
    PRIMARY KEY (audit_run_id, metric_key)
);
