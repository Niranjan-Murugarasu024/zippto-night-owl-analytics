# Zippto Night Owl — Medallion Stage Alignment (S1–S7)

| Stage | Main Responsibility | Completion Condition | Code / Assets Location | Data / Output Location | Status |
|---|---|---|---|---|---|
| **S1** | Bronze ingestion | All sources inventoried and preserved | `src/bronze/`, `tests/test_bronze_ingestion.py` | `data/bronze/` | Completed |
| **S2** | Silver cleaning | Data-quality checks pass | `src/silver/` | `data/silver/` | Reserved |
| **S3** | Gold transformations | Business-ready tables reconcile | `src/gold/` | `data/gold/` | Reserved |
| **S4** | SQL business analysis | All 12 questions answered | `sql/`, `src/analysis/` | `outputs/` | Reserved (legacy preserved) |
| **S5** | Experiment analysis | Statistical evaluation completed | `src/analysis/` | `data/analytical/`, `outputs/` | Reserved (legacy preserved) |
| **S6** | Power BI | Interactive dashboard validated | `docs/powerbi_build_pack/` | `data/analytical/powerbi/`, `Zippto_Night_Owl.pbix` | Reserved (existing preserved) |
| **S7** | Reporting and submission | Public links and final report ready | `src/reporting/`, `docs/medallion/` | `outputs/` | Reserved |
