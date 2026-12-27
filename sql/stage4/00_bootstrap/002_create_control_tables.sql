-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - Control & Migration Metadata Tables
-- ============================================================

CREATE TABLE IF NOT EXISTS control.schema_migrations (
    version VARCHAR PRIMARY KEY,
    migration_name VARCHAR NOT NULL,
    checksum VARCHAR NOT NULL,
    applied_at_utc TIMESTAMP NOT NULL,
    execution_status VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS control.sql_execution_log (
    log_id BIGINT,
    run_id VARCHAR NOT NULL,
    executed_at_utc TIMESTAMP NOT NULL,
    sql_script VARCHAR NOT NULL,
    script_checksum VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    rows_inserted BIGINT DEFAULT 0,
    rows_updated BIGINT DEFAULT 0,
    rows_expired BIGINT DEFAULT 0,
    rows_rejected BIGINT DEFAULT 0,
    error_details VARCHAR,
    source_snapshot_id VARCHAR
);

CREATE SEQUENCE IF NOT EXISTS control.seq_sql_execution_log_id START 1;
