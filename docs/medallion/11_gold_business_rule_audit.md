# 11. Gold Business Rule Audit

## Verified Canonical Definitions & Provenance

| # | Concept | Canonical Definition | Provenance |
|---:|---|---|---|
| 1 | **Delivered orders** | `status == 'DELIVERED'`, `is_test == False`, `is_analytics_eligible == True` (`316,981` rows) | `src/data_cleaning.py`, `sql/03_business_questions.sql` (Q1) |
| 2 | **Cancelled orders** | `status == 'CANCELLED'`, `is_test == False`, `is_analytics_eligible == True` (`8,661` rows) | `src/data_cleaning.py` |
| 3 | **Refund transactions** | `status == 'REFUNDED'`, linked `1:1` via `original_order_id` (`10,005` rows) | `data/silver/refunds/refunds.parquet`, `outputs/pre_gold_financial_audit/` |
| 4 | **Night vs. Day** | Based on order `created_at_ist` hour: Night `0 <= hour < 4`; Day `4 <= hour < 24` | `src/data_cleaning.py`, `src/prepare_powerbi.py` |
| 5 | **Launch date** | `2026-09-28 00:00:00+05:30` (`Asia/Kolkata`) | `src/data_cleaning.py`, `sql/03_business_questions.sql` (Q2) |
| 6 | **Since-launch population** | Base orders with `created_at_ist >= 2026-09-28 00:00:00+05:30` | `src/data_cleaning.py`, `src/unit_economics.py` |
| 7 | **GMV** | Positive `gmv` on delivered base orders | `src/data_cleaning.py` |
| 8 | **Net GMV** | `gmv - refund_amount` (refunds aggregated by `original_order_id`) | `src/data_cleaning.py`, `sql/03_business_questions.sql` (Q2) |
| 9 | **Discount** | Non-negative order-level `discount` | `src/data_cleaning.py` |
| 10 | **Delivery fee** | Non-negative order-level `delivery_fee` | `src/data_cleaning.py` |
| 11 | **Net revenue** | `gross_margin_on_goods * (net_gmv - discount) + delivery_fee` (`0.22` margin from `cost_sheet`) | `cost_sheet.json`, `src/data_cleaning.py` |
| 12 | **Rider cost** | Hourly `rider_cost_per_order` joined by `order_hour` (`0..23`) | `cost_rider_by_hour.csv`, `src/data_cleaning.py` |
| 13 | **Packaging cost** | `packaging_cost_per_order` (`₹7.0`) from `cost_sheet` | `cost_sheet.json`, `src/data_cleaning.py` |
| 14 | **Variable contribution margin** | `net_revenue - rider_cost - packaging_cost` | `src/data_cleaning.py`, `src/unit_economics.py` |
| 15 | **Fixed store-night cost** | `₹2,300` per night-enabled store (`16`) per operational night (`56` nights: `2026-09-28` to `2026-11-22`) = `₹2,060,800` | `src/data_cleaning.py`, `tests/test_business_rules.py` |
| 16 | **Operational contribution margin** | Aggregated `SUM(variable_contribution_margin) - SUM(fixed_store_night_cost)` | `src/unit_economics.py`, `sql/03_business_questions.sql` (Q6–Q7) |
| 17 | **On-time delivery** | `delivered_minutes <= promised_minutes` (false/null if `delivered_minutes` is null) | `src/data_cleaning.py`, `sql/03_business_questions.sql` (Q5) |
| 18 | **Experiment assignment** | `42,000` assigned users (`free_delivery`: `21,098`, `control`: `20,902`) at `2026-09-28 00:00:00+05:30` | `src/experiment_analysis.py`, `tests/test_business_rules.py` |
| 19 | **Pre-assignment period** | `created_at_ist < assigned_at_ist` (Weeks 1–8: `2026-08-03` to `2026-09-27`) | `src/experiment_analysis.py` |
| 20 | **Post-assignment period** | `created_at_ist >= assigned_at_ist` (Weeks 9–16: `2026-09-28` to `2026-11-22`) | `src/experiment_analysis.py` |
| 21 | **Weekly numbering** | `week_number = ((date - 2026-08-03).days // 7) + 1`; W1–W8 pre-launch, W9–W16 experiment | `src/data_cleaning.py`, `src/experiment_analysis.py` |
| 22 | **Repeat customer** | Customer with `>= 2` eligible delivered orders in the relevant window | `sql/03_business_questions.sql` (Q8) |

## Resolved Ambiguities

- **Order date vs. Refund date**: `FactOrders` aggregates refunds by `original_order_id` (attributing refunds to the original order's date, city, and daypart per `src/unit_economics.py`), while `FactRefunds` retains both `refund_date_key` and `original_order_date_key` as separate date roles.
- **Max date boundary (`2026-11-22` vs `2026-11-23`)**: Orders span `2026-08-03` through `2026-11-22` (exactly 16 complete 7-day weeks; 56 operational nights from `2026-09-28` to `2026-11-22`), while 1 refund event occurred on `2026-11-23 05:03:47+05:30`. `DimDate` covers `2026-08-03` to `2026-11-23` (`113` days), with `is_experiment_period = True` for `2026-09-28`..`2026-11-22` (`56` days / `W9`–`W16`).
- **Cancelled orders denominator**: Excluded from `FactOrders` and all unit-economics/experiment-order denominators; preserved separately in `FactCancelledOrders`.
