-- ============================================================
-- Migration 002: Persistent SCD Type 1 & Type 2 Dimension Tables
-- ============================================================

CREATE SEQUENCE IF NOT EXISTS dw.seq_customer_sk START 1;
CREATE SEQUENCE IF NOT EXISTS dw.seq_store_sk START 1;

CREATE TABLE IF NOT EXISTS dw.dim_customer_scd1 (
    customer_sk BIGINT PRIMARY KEY DEFAULT nextval('dw.seq_customer_sk'),
    customer_id VARCHAR NOT NULL UNIQUE,
    city_key BIGINT NOT NULL,
    city VARCHAR NOT NULL,
    signup_date DATE NOT NULL,
    attribute_hash VARCHAR NOT NULL,
    created_at_utc TIMESTAMP NOT NULL,
    updated_at_utc TIMESTAMP NOT NULL,
    source_snapshot_id VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.dim_store_scd2 (
    store_sk BIGINT PRIMARY KEY DEFAULT nextval('dw.seq_store_sk'),
    store_id VARCHAR NOT NULL,
    city_key BIGINT NOT NULL,
    city VARCHAR NOT NULL,
    night_enabled BOOLEAN NOT NULL,
    attribute_hash VARCHAR NOT NULL,
    valid_from_utc TIMESTAMP NOT NULL,
    valid_to_utc TIMESTAMP NOT NULL,
    is_current BOOLEAN NOT NULL,
    source_snapshot_id VARCHAR NOT NULL,
    recorded_at_utc TIMESTAMP NOT NULL,
    change_reason VARCHAR NOT NULL
);
