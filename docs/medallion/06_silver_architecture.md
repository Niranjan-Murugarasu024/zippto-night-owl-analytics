# 06. Silver Layer Architecture — Zippto Night Owl

## Overview

Stage 2 implements the **Silver Layer** (`data/silver/`), reading exclusively from immutable Bronze Parquet tables (`data/bronze/`) and producing typed, standardized, deduplicated, and referentially-validated Parquet tables with full row-level lineage and quarantine isolation.

## Bronze-to-Silver Data Flow

```mermaid
flowchart LR
    subgraph Bronze["Bronze Layer (Immutable)"]
        BO["orders (340,249)"]
        BC["customers (42,000)"]
        BS["stores (28)"]
        BR["riders (240)"]
        BE["experiment_assignment (42,000)"]
        BCR["cost_rider_by_hour (24)"]
        BCS["cost_sheet (1)"]
    end

    subgraph SilverPipe["Silver Pipeline (src/silver/)"]
        RD["readers.py (+_bronze_row_number)"]
        NM["normalization.py (Types & City Map)"]
        TS["timestamp_processing.py (UTC/Naive -> IST)"]
        DD["deduplication.py (3-Stage Dedup)"]
        RF["refund_processing.py (Split & Link)"]
        RI["referential_integrity.py (PK & FK Checks)"]
        QC["quality_checks.py (14 Contracts)"]
    end

    subgraph SilverOut["Silver Layer (data/silver/)"]
        SO["orders (326,542)"]
        SR["refunds (10,005)"]
        SD["Dimensions & Costs (42,293)"]
        SQ["quarantine/ (0 rows)"]
        SA["audit/ & metadata/"]
    end

    Bronze --> RD --> NM --> TS --> DD --> RF --> RI --> QC
    QC --> SO & SR & SD & SQ & SA
```

## Silver Tables & Responsibilities

- `orders/orders.parquet` (`326,542` rows): Resolved non-refund base orders (`DELIVERED` + `CANCELLED`, including `900` flagged `is_test=True` records with `is_analytics_eligible=False`).
- `refunds/refunds.parquet` (`10,005` rows): Separate refund transaction events linked to base orders via `original_order_id`.
- `customers/customers.parquet` (`42,000` rows), `stores/stores.parquet` (`28` rows), `riders/riders.parquet` (`240` rows): Standardized dimensions.
- `experiment_assignment/experiment_assignment.parquet` (`42,000` rows): Validated A/B assignment with `assigned_at_ist`.
- `cost_rider_by_hour/cost_rider_by_hour.parquet` (`24` rows), `cost_sheet/cost_sheet.parquet` (`1` row): Validated cost inputs.
- `quarantine/`: Holds `conflicting_order_ids.parquet`, `invalid_timestamps.parquet`, `unknown_city_values.parquet`, and `referential_integrity_exceptions.parquet`.
