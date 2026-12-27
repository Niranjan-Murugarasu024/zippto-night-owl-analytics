-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Audit & Lineage Metadata Tables
-- ============================================================

CREATE TABLE IF NOT EXISTS audit.sql_validation_results (
    run_id VARCHAR NOT NULL,
    checked_at_utc TIMESTAMP NOT NULL,
    check_id VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    description VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    actual_value VARCHAR,
    expected_value VARCHAR,
    discrepancy_count BIGINT DEFAULT 0
);

CREATE TABLE IF NOT EXISTS audit.bronze_silver_lineage_metrics (
    metric_key VARCHAR PRIMARY KEY,
    metric_value BIGINT NOT NULL,
    source_artifact VARCHAR NOT NULL,
    recorded_at_utc TIMESTAMP NOT NULL
);
