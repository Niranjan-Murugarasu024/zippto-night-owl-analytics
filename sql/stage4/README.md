# Stage 4: Professional SQL Analytics Engineering (`sql/stage4/`)

Persistent DuckDB (`data/warehouse/zippto_analytics.duckdb`) SQL layer over immutable Gold Parquet files (`data/gold/`).
Legacy `sql/03_business_questions.sql` is preserved untouched.

## Exact 12 Business Questions

| ID | Exact Question (`questions.md`) | Query File | Export File | Source Gold / Audit Tables |
|---|---|---|---|---|
| **Q01** | How many **delivered orders** are there after cleaning (all 16 weeks)? | `02_business_questions/Q01_delivered_orders.sql` | `Q01_delivered_orders.csv` | `src_gold.fact_orders` |
| **Q02** | What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities. | `02_business_questions/Q02_city_net_gmv.sql` | `Q02_city_net_gmv.csv` | `src_gold.fact_orders`, `src_gold.dim_city` |
| **Q03** | What **share of orders** since launch are night orders (%)? | `02_business_questions/Q03_night_order_share.sql` | `Q03_night_order_share.csv` | `src_gold.fact_orders` |
| **Q04** | What is the **average order value** (GMV) of night orders and of day orders since launch? | `02_business_questions/Q04_night_day_aov.sql` | `Q04_night_day_aov.csv` | `src_gold.fact_orders` |
| **Q05** | What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch? | `02_business_questions/Q05_on_time_delivery.sql` | `Q05_on_time_delivery.csv` | `src_gold.fact_orders` |
| **Q06** | What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)? | `02_business_questions/Q06_contribution_margin.sql` | `Q06_contribution_margin.csv` | `src_gold.fact_orders`, `src_gold.fact_store_night_costs` |
| **Q07** | Which **city** has the most negative contribution margin per night order? | `02_business_questions/Q07_city_night_profitability.sql` | `Q07_city_night_profitability.csv` | `src_gold.fact_orders`, `src_gold.fact_store_night_costs`, `src_gold.dim_city` |
| **Q08** | What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more? | `02_business_questions/Q08_night_repeat_customers.sql` | `Q08_night_repeat_customers.csv` | `src_gold.fact_orders` |
| **Q09** | What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch? | `02_business_questions.sql/Q09_refund_rate.sql` | `Q09_refund_rate.csv` | `src_gold.fact_orders` |
| **Q10** | How many **duplicate order rows** did you remove? | `02_business_questions/Q10_duplicate_orders.sql` | `Q10_duplicate_orders.csv` | `audit.bronze_silver_lineage_metrics` (from Silver/Bronze audits) |
| **Q11** | How many **raw rows** have timestamps stamped in UTC? | `02_business_questions/Q11_utc_timestamp_records.sql` | `Q11_utc_timestamp_records.csv` | `audit.bronze_silver_lineage_metrics` (from Silver/Bronze audits) |
| **Q12** | Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift? | `02_business_questions/Q12_experiment_night_orders.sql` | `Q12_experiment_night_orders.csv` | `src_gold.fact_experiment_users` |
