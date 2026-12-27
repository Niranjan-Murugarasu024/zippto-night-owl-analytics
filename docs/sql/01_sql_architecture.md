# 01. SQL Architecture — Stage 4

- **Engine**: Persistent DuckDB `2.0.1` at `data/warehouse/zippto_analytics.duckdb`.
- **Schemas**: `src_gold` (views over immutable Gold Parquet), `dw` (SCD1/SCD2 tables), `mart` (Q01–Q12 & analytical views), `audit` (validation & lineage metrics), `control` (migrations & execution logs).
- **Orchestrator**: `src/sql_analysis/run_stage4.py` resolves paths dynamically, runs checksum-verified migrations, loads SCDs atomically, refreshes `mart` views, exports CSVs, and logs validations.
