# Zippto Night Owl — Public Data Privacy & Publication Audit

**Audit Date:** 2026-12-27  
**Application Entrypoint:** `streamlit_app/app.py`  
**Audited Folder:** `streamlit_app/data/`

---

## 1. Executive Summary

- **Total datasets audited in `streamlit_app/data/`:** 10 CSV files  
- **Datasets required by `streamlit_app/app.py`:** 9 CSV files (`151,341` bytes / `~147.8 KB` total)  
- **Datasets excluded (unused by `app.py`):** 1 CSV file (`experiment_population_summary.csv`, 312 bytes — excluded per Phase 2 Decision D and removed from `streamlit_app/data/`)  
- **PII / sensitive fields found:** **None.** No customer names, phone numbers, email addresses, delivery addresses, `customer_id`, `rider_id`, `order_id`, credentials, or raw transaction records are present. `store_night_summary.csv` uses 16 non-personal synthetic store codes (`SBEN00`–`SMUM03`) with store-level aggregates only.

---

## 2. Dataset-by-Dataset Audit Table

| Dataset Name | Size (Bytes) | Rows | Required by `app.py`? | Sensitive Fields Present? | Action | Reason | Approved for Public GitHub? |
|---|---:|---:|:---:|:---:|---|---|---|
| `orders_cube.csv` | 140,286 | 1,280 | Yes | None | Retain | Pre-aggregated cube by `(week_number, week_label, is_since_launch, city, day_part, hour, hour_label)`; zero customer, rider, or order IDs. | **Yes** |
| `store_night_costs_city.csv` | 134 | 4 | Yes | None | Retain | City-level fixed store-night costs and store-night counts (4 cities). | **Yes** |
| `store_night_summary.csv` | 1,057 | 16 | Yes | None (uses synthetic `store_id`: `SBEN00`–`SMUM03`) | Retain | Store-level night aggregates (`night_enabled`, order counts, Net GMV, Net Revenue, Variable CM); no addresses or PII. | **Yes** |
| `city_cancelled_refunds.csv` | 179 | 4 | Yes | None | Retain | City-level aggregate cancelled order counts, refund transaction counts, and refund totals. | **Yes** |
| `primary_metric_result.csv` | 801 | 1 | Yes | None | Retain | Aggregate Stage 5 ITT primary experiment statistics (`N = 42,000` summary, Welch/bootstrap/permutation results). | **Yes** |
| `secondary_metrics_report.csv` | 4,078 | 17 | Yes | None | Retain | Aggregate Stage 5 secondary metrics, 95% CIs, and Holm-adjusted p-values. | **Yes** |
| `economic_impact_report.csv` | 1,625 | 7 | Yes | None | Retain | Aggregate Stage 5 incremental revenue/CM impact estimates and CIs. | **Yes** |
| `weekly_experiment_results.csv` | 2,807 | 8 | Yes | None | Retain | Weekly W9–W16 arm-level aggregates (`treat_users`, `control_users`, orders/user, conversion, lift). | **Yes** |
| `portfolio_metadata.csv` | 374 | 1 | Yes | None | Retain | Portfolio scalar reconciliation counts (store counts, Bronze/Silver row counts, ITT totals, test count). | **Yes** |
| `experiment_population_summary.csv` | 312 | 1 | **No** | None | **Exclude / Remove** | Not loaded or referenced by `streamlit_app/app.py` (original remains locally in `outputs/stage5_experiment_analysis/`). | **No** |

---

## 3. Privacy & Sensitivity Checklist

| Category Checked | Status | Notes |
|---|---|---|
| Customer names, phones, emails, addresses | Clear | None present in any `streamlit_app/data/*.csv` file. |
| Customer / Rider / Order identifiers | Clear | Zero `customer_id`, `rider_id`, or `order_id` columns. |
| Raw transaction-level records | Clear | `orders_cube.csv` is aggregated to week × city × daypart × hour grain. |
| Secrets, tokens, credentials | Clear | None present in `streamlit_app/` or `.streamlit/config.toml`. |
| Excluded raw/warehouse layers | Protected | `source_data/`, `data/`, `outputs/`, `backups/`, `release/`, `powerbi/` are excluded by root `.gitignore`. |
