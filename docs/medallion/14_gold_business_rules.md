# 14. Gold Business Rules

- **Timezone**: All timestamps are `Asia/Kolkata` (`+05:30`).
- **Launch & Observation**: Launch timestamp is `2026-09-28 00:00:00+05:30` (start of W9). Experiment period covers W9–W16 (`2026-09-28` to `2026-11-22`, 56 days/nights).
- **Night vs. Day**: Night is `0 <= hour < 4`; Day is `4 <= hour < 24`, evaluated on `created_at_ist`.
- **On-Time SLA**: `delivered_minutes <= promised_minutes` (false if `delivered_minutes` is null).
- **Refund Aggregation**: Linked eligible refunds are summed by `original_order_id` before joining to `FactOrders` (`0` grain multiplication).
- **Unit Economics**:
  - `net_gmv = gmv - refund_amount`
  - `net_revenue = 0.22 * (net_gmv - discount) + delivery_fee`
  - `variable_contribution_margin = net_revenue - rider_cost - packaging_cost` (`packaging_cost = ₹7.0`, `rider_cost` joined by `order_hour`).
- **Fixed Store-Night Cost**: `₹2,300` per night-enabled store per operational night in `FactStoreNightCosts` (never duplicated onto `FactOrders`).
- **Experiment Attribution**: Pre-assignment (`created_at_ist < assigned_at_ist`) is strictly separated from post-assignment (`created_at_ist >= assigned_at_ist`), retaining all `42,000` assigned users including zero-order users.
