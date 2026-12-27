# 04. Ingestion Methodology

## Execution Flow

Running `python -m src.bronze.ingest` executes the following deterministic pipeline:

1. **Source Discovery**: Scans `data/raw/` then project root for all 7 expected datasets.
2. **SHA-256 Fingerprinting**: Computes streaming 64 KB chunk SHA-256 digests for each readable file.
3. **Deterministic Batch ID**: Computes `bronze_<sha256[:16]>` over sorted `(source_name, sha256)` pairs.
4. **Schema Inspection**: Loads raw CSV/JSON without mutating values, records pandas/PyArrow types, and verifies critical columns.
5. **Descriptive Profiling**: Computes missingness, distinct counts, duplicate rows/keys, numeric min/max, timestamp format distributions, and `orders.csv` deep diagnostics.
6. **Idempotent Parquet Write**: Checks `data/bronze/metadata/source_manifest.json` and existing Parquet row counts. If the SHA-256 and row count match, skips rewriting (`SKIPPED_UNCHANGED`); otherwise appends the 4 `_` metadata columns and writes Snappy-compressed Parquet via PyArrow.
7. **Metadata & Audit Persistence**: Writes `source_manifest.json`, `source_manifest.csv`, `schema_inventory.json`, `ingestion_log.json`, `ingestion_summary.json`, `source_inventory.csv`, and `bronze_profiling.json`.
8. **Exit Code**: Returns `0` when all expected sources succeed and row counts match; returns `1` if any source is missing, unreadable, fails ingestion, or has a row count mismatch.

## Testing Methodology

Automated tests in `tests/test_bronze_ingestion.py` use `pytest` `tmp_path` fixtures to validate discovery, missing-file reporting, deterministic SHA-256, metadata capture, row-count parity, raw mess preservation, idempotency, raw immutability, failure logging, and read-back verification against the real Bronze outputs.

## Limitations & Assumptions

- Raw files currently reside in `E:\Accio\` rather than `data/raw/` so existing downstream scripts continue to operate undisturbed.
- `cost_sheet.json` is stored as a 1-row Parquet table in Bronze to provide uniform Parquet consumption alongside the 6 CSV sources.
