# Zippto Night Owl — Public Repository File Manifest

**Target Public Repository:** `https://github.com/Niranjan-Murugarasu024/zippto-night-owl-analytics.git`  
**Local Workspace Root:** `E:\Accio`

---

## 1. Included in Public Repository

### Root & Configuration
- `.gitignore` — Excludes `data/`, `source_data/`, `backups/`, `outputs/`, `release/`, `powerbi/`, DuckDB/Parquet/PBIX files, secrets, caches, and nested `streamlit_app/.streamlit/`.
- `README.md` — Public project documentation, methodology, findings, launch instructions, and privacy notice.
- `questions.md` — The 12 canonical business questions and metric definitions.
- `.streamlit/config.toml` — Canonical Streamlit dark theme and viewer toolbar configuration.

### Streamlit Application (`streamlit_app/`)
- `streamlit_app/app.py` — Six-page interactive Streamlit + Plotly dashboard.
- `streamlit_app/README.md` — App-level overview and Community Cloud deployment notes.
- `streamlit_app/requirements.txt` — Minimal runtime dependencies (`streamlit>=1.36.0`, `plotly>=5.20.0`, `pandas>=2.0.0`).
- `streamlit_app/data/` (9 approved, zero-PII aggregated CSVs):
  - `orders_cube.csv`, `store_night_costs_city.csv`, `store_night_summary.csv`, `city_cancelled_refunds.csv`, `primary_metric_result.csv`, `secondary_metrics_report.csv`, `economic_impact_report.csv`, `weekly_experiment_results.csv`, `portfolio_metadata.csv`.

### SQL Analytics (`sql/`)
- `sql/03_business_questions.sql`
- `sql/stage4/README.md`, `00_bootstrap/`, `01_dimensions/`, `02_business_questions/` (`Q01`–`Q12`), `03_analytical_views/`, `04_validation/`, `05_migrations/`

### Source Code (`src/`)
- Canonical Medallion & Analytics packages: `src/bronze/`, `src/silver/`, `src/audits/`, `src/gold/`, `src/sql_analysis/`, `src/experiment_analysis/`
- *(Note: Legacy pre-Medallion scripts in `src/` root and `src/powerbi/` are preserved locally; legacy scripts are documented in `docs/technical_audits/legacy_script_inventory.md`.)*

### Documentation (`docs/`)
- `docs/medallion/` (Bronze, Silver, Gold architecture, cleaning rules, data dictionaries, reconciliation, and quality reports)
- `docs/sql/` (DuckDB engine audit, SQL standards, SCD Type 1/2, migrations, Q01–Q12 catalog, validation)
- `docs/experimentation/` (Design, population, baseline balance, primary/secondary/weekly analysis, economic impact, limitations)
- `docs/technical_audits/legacy_script_inventory.md`
- `docs/repository_cleanup/PUBLIC_DATA_AUDIT.md`, `docs/repository_cleanup/PUBLIC_REPO_MANIFEST.md`

### Tests (`tests/`)
- **Self-contained synthetic & unit test suites (9 files, 29 tests — runnable without private data):**
  - `test_business_rules.py`, `test_silver_forensic_audit.py`, `test_stage5_data_quality.py`, `test_stage5_economic_impact.py`, `test_stage5_population.py`, `test_stage5_primary_analysis.py`, `test_stage5_secondary_analysis.py`, `test_stage5_statistics.py`, `test_stage5_weekly_analysis.py`
- **Pipeline tests requiring local `data/` or `powerbi/` (6 files, 36 tests — included for code transparency; `test_real_*` and Stage 6 PBIP tests require private local artifacts):**
  - `test_bronze_ingestion.py`, `test_silver_cleaning.py`, `test_gold_transformations.py`, `test_stage4_sql.py`, `test_stage5_reconciliation.py`, `test_stage6_powerbi.py`

---

## 2. Explicitly Excluded (Preserved Locally Only)

| Path / Pattern | Reason for Exclusion |
|---|---|
| `source_data/` | Private raw CSV/JSON operational datasets (`orders.csv`, `customers.csv`, `riders.csv`, etc.). |
| `data/` | Derived Bronze/Silver/Gold Parquet layers, quarantine files, Power BI prep layer, and `zippto_analytics.duckdb`. |
| `backups/` | Local timestamped dashboard backups. |
| `outputs/` | Generated audit logs, intermediate CSVs/JSONs, and historical figures. |
| `release/` | Local PBIX binary (`release/powerbi/Zippto_Night_Owl.pbix`); note `release/reports/` and `release/screenshots/` are empty. |
| `powerbi/` | Power BI PBIP/PBIX project and `.pbi` local caches (public dashboard is Streamlit). |
| `streamlit_app/.streamlit/` | Consolidated into root `.streamlit/config.toml`. |
| `streamlit_app/data/experiment_population_summary.csv` | Unused by `streamlit_app/app.py`. |

---

## 3. Report PDF Status

- No final approved PDF report was found in `release/reports/` (folder is empty) or anywhere in `E:\Accio`. No `reports/` PDF was fabricated or added.
