# 15. Gold Reconciliation

## Silver-to-Gold Row Counts
- `silver.orders` (`326,542`) = `FactOrders` (`316,981`) + `FactCancelledOrders` (`8,661`) + excluded test orders (`900`).
- `silver.refunds` (`10,005`) = `FactRefunds` (`10,005`).

## Financial Reconciliation (All 16 Weeks)
| Metric | Silver / Expected | Gold | Difference |
|---|---:|---:|---:|
| Delivered GMV | ₹179,631,206.20 | ₹179,631,206.20 | ₹0.00 |
| Refund Amount (`FactOrders` & `FactRefunds`) | ₹3,374,553.45 | ₹3,374,553.45 | ₹0.00 |
| Net GMV | ₹176,256,652.75 | ₹176,256,652.75 | ₹0.00 |
| Discount | ₹3,707,360.81 | ₹3,707,360.81 | ₹0.00 |
| Delivery Fee | ₹4,654,295.00 | ₹4,654,295.00 | ₹0.00 |
| Net Revenue | ₹42,615,139.23 | ₹42,615,139.23 | ₹0.00 |
| Rider Cost | ₹11,714,970.00 | ₹11,714,970.00 | ₹0.00 |
| Packaging Cost | ₹2,218,867.00 | ₹2,218,867.00 | ₹0.00 |
| Variable CM | ₹28,681,302.23 | ₹28,681,302.23 | ₹0.00 |
| Fixed Store-Night Cost (`896 × ₹2,300`) | ₹2,060,800.00 | ₹2,060,800.00 | ₹0.00 |
| **Operational CM** | **₹26,620,502.23** | **₹26,620,502.23** | **₹0.00** |

## Experiment & Fixed-Cost Reconciliation
- `FactExperimentUsers`: `42,000` (`free_delivery`: `21,098`, `control`: `20,902`), `143,255` pre-assignment orders, `173,726` post-assignment orders (`29,343` Night + `144,383` Day), `4,420` zero-post-order users.
- `FactExperimentUserWeek`: `336,000` rows (`42,000 × 8` weeks `W9`–`W16`), summing to `173,726` post-assignment orders.
