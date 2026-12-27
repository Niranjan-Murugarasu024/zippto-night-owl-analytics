# Legacy Script & Artifact Inventory

This inventory documents pre-Medallion / legacy scripts and outputs preserved for historical traceability alongside the canonical 6-stage architecture (`src/bronze/`, `src/silver/`, `src/audits/`, `src/gold/`, `src/sql_analysis/`, `src/experiment_analysis/`, `src/powerbi/`).

## 1. Legacy Root Python Scripts (`src/`)
| File | Role | Status | Canonical Replacement |
|---|---|---|---|
| `src/data_inventory.py` | Initial raw file inventory | Legacy (preserved) | `src/bronze/source_discovery.py` |
| `src/data_profiling.py` | Initial raw profiling | Legacy (preserved) | `src/bronze/profiling.py` |
| `src/data_cleaning.py` | Pre-Medallion cleaning into `data/processed/` | Legacy (preserved) | `src/silver/build_silver.py` |
| `src/generate_analytics.py` | Early analytical runner | Legacy (preserved) | `src/sql_analysis/run_stage4.py` |
| `src/prepare_powerbi.py` | Early star-schema export to `data/analytical/powerbi/` | Legacy (preserved) | `src/gold/build_gold.py` + `src/powerbi/prepare_pbi_layer.py` |
| `src/unit_economics.py` | Early unit economics calculations | Legacy (preserved) | `src/gold/financial_calculations.py` + `sql/stage4/` |
| `src/advanced_analysis.py` | Early counterfactual & unit economics | Legacy (preserved) | `src/experiment_analysis/run_stage5.py` |
| `src/experiment_analysis.py` | Early A/B test script | Legacy (preserved) | `src/experiment_analysis/run_stage5.py` |
| `src/build_dashboard.py` | Early HTML dashboard builder | Legacy (preserved) | `src/powerbi/build_pbip.py` |

## 2. Legacy SQL & Data Directories
- **`sql/03_business_questions.sql`**: Pre-Stage 4 business-question SQL script. Referenced by `tests/test_stage4_sql.py` / documentation; superseded by `sql/stage4/02_business_questions/Q01..Q12_*.sql`. Preserved for auditability.
- **`data/processed/`**: Legacy Parquet outputs from `src/data_cleaning.py`. Preserved locally (excluded from Git).
- **`data/analytical/powerbi/`**: Legacy star-schema exports from `src/prepare_powerbi.py`. Preserved locally (excluded from Git); superseded by `data/gold/` and `data/powerbi_prep/`.
- **`release/powerbi/Zippto_Night_Owl.pbix`**: 17,047-byte PBIX (`2026-12-27 09:21:36`) moved from root; predates the finalized 6-page PBIP in `powerbi/Zippto_Night_Owl/Zippto_Night_Owl.pbip`. Excluded from Git.
