# 02. SQL Coding Standards

- `snake_case` naming (`mart.vw_q01_delivered_orders`, `dw.dim_customer_scd1`, `dw.dim_store_scd2`).
- Explicit column projections (no `SELECT *` in production analytical queries).
- Standard 9-line metadata header on every business-question query.
- Named CTEs for readability and step-by-step auditability.
- Full numeric precision during aggregation; `ROUND(..., 2)` only at final presentation.
- Strict grain protection: `FactRefunds` never joined unaggregated to `FactOrders`; `FactStoreNightCosts` never multiplied across orders.
