# 05. Business Question Catalog (Q01–Q12)

All 12 questions in `questions.md` are implemented as standalone views (`mart.vw_q01_...` .. `mart.vw_q12_...`) and exported to `outputs/stage4_sql/query_results/Q01_...csv` .. `Q12_...csv`:
- **Q01**: `316,981` delivered orders (16 weeks).
- **Q02**: Bengaluru `₹32,123,771.74`, Mumbai `₹29,164,027.49`, Gurugram `₹17,017,372.66`, Hyderabad `₹16,815,852.52`.
- **Q03**: `16.89%` (`29,343` / `173,726`).
- **Q04**: Night `₹475.08` | Day `₹575.30`.
- **Q05**: Night `80.31%` | Day `66.58%`.
- **Q06**: Night `-₹24.36`/order | Day `₹94.88`/order.
- **Q07**: Hyderabad (`-₹54.67`/night order).
- **Q08**: `85.72%` (`7,687` / `8,968`).
- **Q09**: Night `2.72%` | Day `1.81%`.
- **Q10**: `3,702` duplicate order rows removed (`1,133` exact + `2,569` normalized).
- **Q11**: `102,224` raw UTC `'Z'` rows.
- **Q12**: Free Delivery `0.746706` vs Control `0.650129` (`+14.85%` lift).
