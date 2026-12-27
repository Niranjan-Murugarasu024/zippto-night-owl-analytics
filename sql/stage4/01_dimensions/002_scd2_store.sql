-- ============================================================
-- Project: Zippto Night Owl
-- Stage: 4 - SCD Type 2 Store Dimension Load (Half-Open [valid_from, valid_to))
-- Target: dw.dim_store_scd2
-- Source: src_gold.dim_store
-- Note: System-observed validity intervals (no historical source change log).
-- ============================================================

BEGIN TRANSACTION;

-- Step 1: Expire current versions whose tracked attribute hash changed
MERGE INTO dw.dim_store_scd2 AS tgt
USING (
    SELECT
        store_id,
        city_key,
        city,
        night_enabled,
        sha256(
            CAST(
                json_object(
                    'city_key', city_key,
                    'city', COALESCE(city, ''),
                    'night_enabled', COALESCE(CAST(night_enabled AS VARCHAR), '')
                ) AS VARCHAR
            )
        ) AS attribute_hash,
        CURRENT_TIMESTAMP AS obs_ts
    FROM src_gold.dim_store
) AS src
ON tgt.store_id = src.store_id AND tgt.is_current = TRUE
WHEN MATCHED AND tgt.attribute_hash <> src.attribute_hash THEN
    UPDATE SET
        valid_to_utc = src.obs_ts,
        is_current = FALSE,
        change_reason = 'ATTRIBUTE_CHANGED_EXPIRED';

-- Step 2: Insert initial or newly-versioned current rows
MERGE INTO dw.dim_store_scd2 AS tgt
USING (
    SELECT
        store_id,
        city_key,
        city,
        night_enabled,
        sha256(
            CAST(
                json_object(
                    'city_key', city_key,
                    'city', COALESCE(city, ''),
                    'night_enabled', COALESCE(CAST(night_enabled AS VARCHAR), '')
                ) AS VARCHAR
            )
        ) AS attribute_hash,
        CURRENT_TIMESTAMP AS obs_ts,
        TIMESTAMP '9999-12-31 23:59:59' AS open_end_ts,
        '{SNAPSHOT_ID}' AS source_snapshot_id
    FROM src_gold.dim_store
) AS src
ON tgt.store_id = src.store_id AND tgt.is_current = TRUE
WHEN NOT MATCHED THEN
    INSERT (
        store_sk,
        store_id,
        city_key,
        city,
        night_enabled,
        attribute_hash,
        valid_from_utc,
        valid_to_utc,
        is_current,
        source_snapshot_id,
        recorded_at_utc,
        change_reason
    )
    VALUES (
        nextval('dw.seq_store_sk'),
        src.store_id,
        src.city_key,
        src.city,
        src.night_enabled,
        src.attribute_hash,
        src.obs_ts,
        src.open_end_ts,
        TRUE,
        src.source_snapshot_id,
        src.obs_ts,
        'SYSTEM_OBSERVED_SNAPSHOT'
    );

COMMIT;
