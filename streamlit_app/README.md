# Zippto Night Owl — Streamlit Dashboard

Public-deployment-ready six-page interactive analytics dashboard built with **Streamlit** and **Plotly** using aggregated, zero-PII outputs from the Zippto Night Owl Medallion & Experimentation pipeline.

## Pages
1. **Executive Overview**: Portfolio KPIs, dynamic insight banner, W1–W16 trend, City Net GMV & Variable CM, Day vs Night profitability, and City Night CM/order.
2. **Night Owl Operations**: Night KPIs, 24-hour (00–23 IST) volume & on-time SLA curves with 80.31% benchmark, city cancellations/refunds, and hourly summary.
3. **City & Store Performance**: City Net GMV & loaded Night CM/order rankings, city profitability table, and 16-store night summary.
4. **Profitability & Unit Economics**: Since-launch revenue bridge, per-order economics, operating cost composition donut, cost breakdown, and refund attribution.
5. **Free Delivery Experiment**: Full ITT cohort (`N = 42,000`) KPIs, demand & economic impact cards, W9–W16 arm trajectories, Holm-adjusted secondary results, and incremental economic impact (independent of City filter).
6. **Quality & Methodology**: Data-quality KPIs, population & processing reconciliations, ITT integrity, city reconciliation, and W9–W16 reference.

## Local Run
From the repository root:
```bash
pip install -r streamlit_app/requirements.txt
streamlit run streamlit_app/app.py
```

## Public GitHub & Streamlit Community Cloud Deployment
- `streamlit_app/data/` contains **only aggregated, zero-PII CSVs** (no `customer_id`, `rider_id`, or `order_id` records).
- Raw CSV/JSON files (`source_data/`), Bronze/Silver/Gold Parquet layers, and DuckDB files remain excluded via `.gitignore`.
- Deploy directly on [Streamlit Community Cloud](https://share.streamlit.io/) with main file path `streamlit_app/app.py`.
