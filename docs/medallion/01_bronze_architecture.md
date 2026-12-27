# 01. Bronze Layer Architecture — Zippto Night Owl

## Overview

Stage 1 implements the **Bronze Layer** of the Zippto Night Owl Medallion Architecture (`Bronze -> Silver -> Gold`) on Windows 11 / Python 3.13 using PyArrow and Pandas.

The Bronze layer acts as an **immutable, auditable landing zone** that preserves 100% of raw source fidelity while adding technical lineage metadata, SHA-256 checksums, schema inventories, and descriptive data-quality profiling.

## Architecture Diagram

```mermaid
flowchart LR
    subgraph Raw["Raw Sources (Immutable, Project Root)"]
        O["orders.csv (340,249 rows)"]
        C["customers.csv (42,000 rows)"]
        S["stores.csv (28 rows)"]
        R["riders.csv (240 rows)"]
        E["experiment_assignment.csv (42,000 rows)"]
        CR["cost_rider_by_hour.csv (24 rows)"]
        CS["cost_sheet.json (1 record)"]
    end

    subgraph Pipeline["Stage 1 Bronze Ingestion (src/bronze/)"]
        SD["source_discovery.py (Locate & SHA-256)"]
        SI["schema_inspection.py (Schema & Metadata Cols)"]
        PR["profiling.py (Non-Destructive Profiling)"]
        MD["metadata.py (Manifests & Idempotency)"]
        IN["ingest.py (Orchestrator & CLI)"]
    end

    subgraph Bronze["Bronze Layer (data/bronze/)"]
        BP["Parquet Tables (7 sources, Snappy)"]
        BM["metadata/ (manifest, schema_inventory, ingestion_log)"]
        BA["audit/ (ingestion_summary, source_inventory, profiling)"]
    end

    subgraph Reserved["Downstream Reserved Layers"]
        SL["data/silver/ (Stage 2)"]
        GL["data/gold/ (Stage 3)"]
    end

    Raw --> SD --> SI --> PR --> IN
    IN --> MD
    IN --> BP
    MD --> BM
    IN --> BA
    BP -. "Stage 2" .-> SL
    SL -. "Stage 3" .-> GL
```

## Directory Structure

- `data/bronze/<source_name>/<source_name>.parquet` — Snappy-compressed PyArrow Parquet copy with all original columns intact plus 4 technical metadata columns.
- `data/bronze/metadata/` — `source_manifest.json`, `source_manifest.csv`, `schema_inventory.json`, `ingestion_log.json`, `bronze_ingestion.log`.
- `data/bronze/audit/` — `ingestion_summary.json`, `source_inventory.csv`, `bronze_profiling.json`.
- `data/silver/` — Reserved empty directory for Stage 2.
- `data/gold/` — Reserved empty directory for Stage 3.
- `data/analytical/powerbi/` — Preserved untouched.

## Data-Preservation Strategy

No business cleaning is performed in Bronze:
- Duplicate `order_id` rows (3,702 extra rows) and exact duplicate rows (1,133) are preserved.
- Inconsistent city spellings (13 distinct values across 4 cities) are preserved.
- Mixed timestamp strings (`102,224` UTC `Z` strings and `238,025` naive IST strings) are preserved as raw strings.
- Test orders (`917` rows with `is_test == True`) and negative refund rows (`10,128` rows with `status == 'REFUNDED'`) are preserved.
