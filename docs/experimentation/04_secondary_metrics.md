# 04. Secondary Metrics (Holm-Bonferroni Adjusted)

From `secondary_metrics_report.csv` (17 pre-specified secondary tests):
- **Significant after Holm correction (`p_adj < 0.05`)**:
  - Overall delivered orders/user: `4.2006` vs `4.0714` (`+0.1292`, `+3.17%`, Holm `p = 0.0014`).
  - Users with `>= 2` night orders: `18.97%` vs `17.63%` (`+1.34 pp`, Holm `p = 0.0035`).
  - Night share of delivered orders: `17.78%` vs `15.97%` (`+1.81 pp`, Holm `p < 0.001`).
  - Gross & Net GMV/user: `+₹73.97` & `+₹72.66` (Holm `p = 0.0015`).
  - Night variable CM/user: `₹25.71` vs `₹38.44` (`-₹12.73`, `-33.13%`, Holm `p < 0.001`).
  - Night variable CM/order: `₹34.43` vs `₹59.13` (`-₹24.70`, `-41.77%`, Holm `p < 0.001`).
  - Overall variable CM/order: `₹84.36` vs `₹88.94` (`-₹4.58`, `-5.15%`, Holm `p < 0.001`).
- **Non-significant after Holm correction**: Night conversion (`21.53%` vs `21.18%`, Holm `p = 1.0`), Overall conversion (`89.50%` vs `89.46%`, Holm `p = 1.0`), Day orders/user (`3.45` vs `3.42`, Holm `p = 1.0`), Net revenue/user (`-₹0.11`, Holm `p = 1.0`), Total variable CM/user (`-₹7.75`, raw `p = 0.0140`, Holm `p = 0.1117`), Night/Overall AOV (`p = 1.0`).
