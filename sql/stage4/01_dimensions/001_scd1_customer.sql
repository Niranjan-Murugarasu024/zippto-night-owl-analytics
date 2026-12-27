-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SCD Type 1 Customer Dimension Load
-- Target: dw.dim_customer_scd1
-- Source: src_gold.dim_customer
-- ============================================================

BEGIN TRANSACTION;

MERGE INTO dw.dim_customer_scd1 AS tgt
USING (
    SELECT
        customer_id,
        city_key,
        city,
        CAST(signup_date AS DATE) AS signup_date,
        sha256(
            CAST(
                json_object(
                    'city_key', city_key,
                    'city', COALESCE(city, ''),
                    'signup_date', COALESCE(CAST(signup_date AS VARCHAR), '')
                ) AS VARCHAR
            )
        ) AS attribute_hash,
        CURRENT_TIMESTAMP AS obs_ts,
        '{SNAPSHOT_ID}' AS source_snapshot_id
    FROM src_gold.dim_customer
) AS src
ON tgt.customer_id = src.customer_id
WHEN MATCHED AND tgt.attribute_hash <> src.attribute_hash THEN
    UPDATE SET
        city_key = src.city_key,
        city = src.city,
        signup_date = src.signup_date,
        attribute_hash = src.attribute_hash,
        updated_at_utc = src.obs_ts,
        source_snapshot_id = src.source_snapshot_id
WHEN NOT MATCHED THEN
    INSERT (
        customer_sk,
        customer_id,
        city_key,
        city,
        signup_date,
        attribute_hash,
        created_at_utc,
        updated_at_utc,
        source_snapshot_id
    )
    VALUES (
        nextval('dw.seq_customer_sk'),
        src.customer_id,
        src.city_key,
        src.city,
        src.signup_date,
        src.attribute_hash,
        src.obs_ts,
        src.obs_ts,
        src.source_snapshot_id
    );

COMMIT;
