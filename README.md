# Zippto Night Owl — Analytics & Interactive Streamlit Dashboard

> **Are midnight-to-4 AM grocery deliveries profitable, and does free delivery generate sustainable incremental demand?**

[![Streamlit App](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://share.streamlit.io/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org/)

---

## 1. Business Problem
Evaluate the portfolio and city-level unit economics of Zippto's **Night Owl** late-night grocery delivery service (`00:00–04:00 IST`)—accounting for gross margin, delivery/surge fee realization, promo discounts, hourly rider costs, packaging costs, refunds, and fixed store-night operating costs—and determine whether an 8-week **Free Delivery A/B Experiment** (Weeks 9–16) generated profitable incremental demand.

## 2. Project Objectives
1. **Stage 1 — Bronze:** Ingest raw operational, master, experiment, and cost datasets into immutable Parquet with SHA-256 lineage.
2. **Stage 2 — Silver:** Deduplicate orders, normalize mixed UTC/IST timestamps to IST, standardize city names, isolate orphan refunds, and quarantine anomalies with full row-level reconciliation.
3. **Stage 3 — Gold:** Build a reconciled star schema (7 dimensions, 6 fact tables) separating variable order economics from store-night fixed costs.
4. **Stage 4 — SQL Analytics:** Answer all 12 CFO business questions (`Q01`–`Q12`) in a persistent DuckDB warehouse with schema migrations, SCD Type 1/2 dimensions, and audit logging.
5. **Stage 5 — Experimentation:** Evaluate causal demand lift and incremental contribution margin using Intention-to-Treat (ITT) statistical inference (`N = 42,000`).
6. **Stage 6 — Interactive Dashboard:** Deliver a six-page, zero-PII Streamlit + Plotly executive dashboard ready for Streamlit Community Cloud.

## 3. Analytical Scope & Context
- **Cities:** Bengaluru, Gurugram, Hyderabad, Mumbai (16 active stores; 16-week window starting 3 August 2026).
- **Night Owl Launch:** Week 9 (`28 September 2026, 00:00 IST`), spanning Weeks 9–16 (8 weeks; 896 store-nights).
- **Daypart Definition:** **Night** = `00:00–03:59 IST`; **Day** = `04:00–23:59 IST`.

## 4. Data-Quality & Transformation Methodology
- **Bronze (`src/bronze/`):** Preserved 340,249 raw order rows and 6 supporting tables with SHA-256 manifests ([01_bronze_architecture.md](docs/medallion/01_bronze_architecture.md)).
- **Silver (`src/silver/`):** Removed **3,702** duplicate order rows, converted mixed UTC/IST timestamps to IST, standardized city spellings, separated **10,005** linked refund transactions (`₹3,374,553.45` all-period), and quarantined invalid/orphan records ([06_silver_architecture.md](docs/medallion/06_silver_architecture.md)).
- **Gold (`src/gold/`):** Produced `FactOrders` (**316,981** delivered orders: `143,255` Pre-Launch + `173,726` Since Launch), `FactCancelledOrders`, `FactRefunds`, `FactStoreNightCosts` (`896` store-nights), `FactExperimentUsers` (`42,000` assigned users), and `FactExperimentUserWeek` (`336,000` user-weeks) ([12_gold_architecture.md](docs/medallion/12_gold_architecture.md)).

## 5. SQL & Python Workflow
- **Stage 4 DuckDB (`src/sql_analysis/`, `sql/stage4/`):** Persistent warehouse with versioned migrations (`05_migrations/`), SCD Type 1 (`DimCustomer`) & Type 2 (`DimStore`), analytical views (`03_analytical_views/`), and `Q01`–`Q12` queries (`02_business_questions/`). See [sql/stage4/README.md](sql/stage4/README.md).
- **Stage 5 Experimentation (`src/experiment_analysis/`):** Baseline balance checks, Welch t-tests, clustered/unclustered bootstrap CIs (`10,000` replications), permutation tests, Holm-Bonferroni multiple-testing correction across 17 secondary metrics, weekly W9–W16 trajectories, and incremental economic impact.

## 6. Unit Economics Methodology
- **Net GMV** = `GMV − Refunded GMV` (original-order cohort attribution for order economics).
- **Net Revenue** = `(Net GMV × Gross Margin %) + Delivery Fee + Surge Fee − Promo Discount − Payment Gateway Fee`.
- **Variable Contribution Margin (CM)** = `Net Revenue − Rider Cost − Packaging Cost`.
- **Operational CM (Night)** = `Night Variable CM − Fixed Store-Night Cost` (fixed store-night cost of `₹2,300/store-night` is subtracted once at store-night portfolio grain, never allocated inside per-order variable CM).

## 7. Key Findings
- **Portfolio & Night Volume:** `316,981` all-period delivered orders; `173,726` since-launch delivered orders, including `29,343` Night orders (**16.8904%** share).
- **Night Profitability:** Night orders generate positive variable CM before fixed costs, but after subtracting `₹2,060,800` in fixed store-night costs (`896` store-nights), **Night Operational CM is -₹714,893.05** (`-₹24.36`/order vs Day `+₹94.88`/order).
- **City Night Economics:** All four cities are negative on loaded Night Operational CM/order: Hyderabad (`-₹54.67`), Gurugram (`-₹53.49`), Mumbai (`-₹12.34`), and Bengaluru (`-₹4.69`).
- **Free Delivery Experiment (`N = 42,000` ITT):** Free delivery increased night orders per assigned user from `0.6501` (control) to `0.7467` (treatment), an ATE of `+0.0966` (**+14.85% relative lift**, Welch `p < 0.001`). However, waived delivery fees and variable fulfillment costs resulted in negative incremental economics: **Night Variable CM/user `-₹12.73`**, **Total Variable CM/user `-₹7.75`**, and **Net Revenue/user `-₹0.11`**.

## 8. Six-Page Streamlit Dashboard Overview
Entrypoint: `streamlit_app/app.py` (with City, Day/Night, and Experiment Week filters):
1. **Executive Overview:** Portfolio KPIs, dynamic insight banner, W1–W16 volume/revenue trend, City Net GMV & Variable CM, Day vs Night profitability, and City Night CM/order.
2. **Night Owl Operations:** Night KPIs, 24-hour (`00–23 IST`) order & on-time SLA curves (`80.31%` benchmark), city cancellations/refunds, and hourly summary.
3. **City & Store Performance:** City Net GMV & loaded Night CM/order rankings, city profitability table, and 16-store night summary.
4. **Profitability & Unit Economics:** Since-launch GMV-to-Net-Revenue bridge, per-order economics, operating cost composition donut, cost breakdown, and city refund attribution.
5. **Free Delivery Experiment:** Full ITT cohort (`N = 42,000`) KPIs, demand & economic impact cards, W9–W16 arm trajectories, Holm-adjusted secondary results, and incremental economic impact (held independent of City filtering).
6. **Quality & Methodology:** Data-quality KPIs, population & processing reconciliations, ITT integrity (`42,000` assigned, `4,420` zero-delivered, `4,272` zero-any-order, `148` cancelled-only), city reconciliation, and W9–W16 reference.

## 9. Technology Stack
- **Dashboard:** Streamlit (`>=1.36.0`), Plotly (`>=5.20.0`), Pandas (`>=2.0.0`)
- **Data Engineering & Analytics (local pipeline):** Python 3.13, Pandas, PyArrow, DuckDB, SciPy/NumPy, Pytest

## 10. Local Installation & Launch
From the repository root:
```bash
pip install -r streamlit_app/requirements.txt
streamlit run streamlit_app/app.py
```
On Windows PowerShell (if `streamlit` is not on `PATH`):
```powershell
python -m streamlit run streamlit_app/app.py
```

## 11. Streamlit Community Cloud Deployment
1. Push this curated repository to GitHub (`https://github.com/Niranjan-Murugarasu024/zippto-night-owl-analytics.git`).
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create a new app pointing to:
   - **Repository:** `Niranjan-Murugarasu024/zippto-night-owl-analytics`
   - **Main file path:** `streamlit_app/app.py`
   - **Requirements file:** `streamlit_app/requirements.txt` (detected automatically alongside `app.py`)
3. Root `.streamlit/config.toml` provides the dark theme and viewer toolbar settings automatically.

## 12. Data Availability & Privacy Statement
- **Public Dashboard Data (`streamlit_app/data/`):** Contains **9 pre-aggregated, zero-PII CSVs** (`151,341` bytes / `~147.8 KB` total). No customer names, emails, phone numbers, addresses, `customer_id`, `rider_id`, `order_id`, or raw transaction rows are included. See [PUBLIC_DATA_AUDIT.md](docs/repository_cleanup/PUBLIC_DATA_AUDIT.md).
- **Private Local Data (Excluded via `.gitignore`):** `source_data/`, `data/` (Bronze/Silver/Gold Parquet & DuckDB), `outputs/`, `backups/`, `release/`, and `powerbi/` are excluded from GitHub.
- **Reproducibility Scope:**
  - **Directly reproducible from public repo:** Launching the full 6-page Streamlit dashboard and running the **9 self-contained synthetic/unit test suites** (`29` tests, e.g., `pytest tests/test_business_rules.py tests/test_silver_forensic_audit.py tests/test_stage5_*.py -k "not real"`).
  - **Requires private `source_data/`:** Re-running `src/bronze/ingest.py` → `src/silver/build_silver.py` → `src/gold/build_gold.py` → `src/sql_analysis/run_stage4.py` → `src/experiment_analysis/run_stage5.py` and `test_real_*` / `test_stage6_powerbi.py` tests.

## 13. Repository Directory Structure
```text
zippto-night-owl-analytics/
├── .gitignore
├── .streamlit/
│   └── config.toml
├── README.md
├── questions.md
├── docs/
│   ├── experimentation/
│   ├── medallion/
│   ├── repository_cleanup/
│   ├── sql/
│   └── technical_audits/
├── sql/
│   ├── 03_business_questions.sql
│   └── stage4/
├── src/
│   ├── audits/
│   ├── bronze/
│   ├── experiment_analysis/
│   ├── gold/
│   ├── silver/
│   └── sql_analysis/
├── streamlit_app/
│   ├── app.py
│   ├── README.md
│   ├── requirements.txt
│   └── data/ (9 approved aggregated CSVs)
└── tests/
```
