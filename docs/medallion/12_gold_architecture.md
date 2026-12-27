# 12. Gold Architecture — Zippto Night Owl

## Dimensional Model & Star Schema

```mermaid
erDiagram
    DimDate ||--o{ FactOrders : "date_key"
    DimTime ||--o{ FactOrders : "time_key"
    DimCity ||--o{ FactOrders : "city_key"
    DimCustomer ||--o{ FactOrders : "customer_key"
    DimStore ||--o{ FactOrders : "store_key"
    DimRider ||--o{ FactOrders : "rider_key"

    DimDate ||--o{ FactRefunds : "refund_date_key / original_order_date_key"
    DimTime ||--o{ FactRefunds : "refund_time_key"
    DimCity ||--o{ FactRefunds : "city_key"
    DimCustomer ||--o{ FactRefunds : "customer_key"
    DimStore ||--o{ FactRefunds : "store_key"

    DimDate ||--o{ FactCancelledOrders : "date_key"
    DimTime ||--o{ FactCancelledOrders : "time_key"
    DimCity ||--o{ FactCancelledOrders : "city_key"
    DimCustomer ||--o{ FactCancelledOrders : "customer_key"
    DimStore ||--o{ FactCancelledOrders : "store_key"
    DimRider ||--o{ FactCancelledOrders : "rider_key"

    DimCustomer ||--|| FactExperimentUsers : "customer_key"
    DimExperimentGroup ||--o{ FactExperimentUsers : "experiment_group_key"
    DimExperimentGroup ||--o{ FactExperimentUserWeek : "experiment_group_key"
    DimStore ||--o{ FactStoreNightCosts : "store_key"
    DimDate ||--o{ FactStoreNightCosts : "date_key"
```

## Fact Grains & Responsibilities

- `FactOrders` (`316,981` rows): 1 row per analytics-eligible, non-test `DELIVERED` base order with pre-aggregated refunds and variable unit economics.
- `FactRefunds` (`10,005` rows): 1 row per analytics-eligible linked refund transaction with separate refund and original-order date roles.
- `FactCancelledOrders` (`8,661` rows): 1 row per analytics-eligible, non-test `CANCELLED` order.
- `FactExperimentUsers` (`42,000` rows): 1 row per assigned customer (including zero-order users), separating pre-assignment and post-assignment outcomes.
- `FactExperimentUserWeek` (`336,000` rows): 1 row per assigned customer per experiment week (`W9`–`W16`).
- `FactStoreNightCosts` (`896` rows): 1 row per night-enabled store (`16`) per operational night (`56`: `2026-09-28` to `2026-11-22`).
