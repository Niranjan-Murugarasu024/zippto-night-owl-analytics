# Power BI report design — five main pages + two drill-through pages

Build at 16:9 canvas (1920 × 1080 recommended). Use consistent top navigation, report title, page title, last-refresh timestamp, and synced slicers.

## Global slicers

- City: `DimCity[city]`
- Hour band: `DimTime[hour_band]`
- Week: `DimDate[week_label]`
- Experiment group: `DimExperimentGroup[experiment_group]`

Use **View → Sync slicers** so the filters are consistent across the main pages. Default the operational pages to the launch period (Weeks 9–16); the experiment page can expose Weeks 1–16 for pre-launch balance context. On the experiment page, make clear that the group-comparison measures explicitly compare both arms even if the ordinary experiment-group slicer is set; alternatively hide the group slicer on that page.

## Page 1 — Executive Overview

Purpose: answer the CFO's question in 10 seconds.

**KPI cards:** Delivered Orders Since Launch; Net GMV Since Launch; Night Order Share; Night CM per Order; Day CM per Order; Night Repeat Rate.

**Visuals:**
1. Clustered column: Night vs Day CM/order.
2. Horizontal bar: City-wise Night CM/order (sort worst first).
3. Line chart: Weekly night orders and night CM/order (Weeks 9–16).
4. Waterfall: Net revenue → rider cost → packaging → night store costs → contribution margin.
5. Small decision text: selective continuation; stop blanket free delivery; Bengaluru retain, Mumbai probation, Gurugram/Hyderabad exit (subject to management validation).

## Page 2 — Night Operations & Service

Purpose: understand when and where late-night operations perform.

**Visuals:**
1. Column chart: Delivered orders by hour band.
2. Line chart: Night orders by week.
3. Matrix: City × hour band with Orders, AOV, On-Time %, Refund Rate, CM/order.
4. Bar chart: On-Time % by city and day/night.
5. Store table: Store, city, night orders, store-nights, orders/store-night, fixed cost, CM/order.

Use the hour-band × city matrix for drill-down. The 04–05 band has no orders in the supplied result; display blank AOV and CM/order, not zero.

## Page 3 — Unit Economics & Cost Bridge

Purpose: show exactly where margin is generated or lost.

**Visuals:**
1. Waterfall: Gross GMV → refunds → net GMV → discounts → gross margin on goods + delivery fees → rider → packaging → night-store cost → CM.
2. Bar chart: CM/order by hour band.
3. Matrix: CM/order by hour band × city.
4. Scatter: Orders/store-night vs contribution per store-night; add a constant reference line at the calculated break-even volume, only after reconciling the chosen variable CM assumption.
5. Decomposition tree: CM by City → Store → Week.

Important: keep `FactStoreNightCosts` separate. The operational CM measure allocates fixed cost proportionally under experiment-group slicing. Label that measure as an allocation; the experiment page uses variable CM/user instead.

## Page 4 — Customer Behaviour & Quality

Purpose: determine whether night demand reflects repeat habit and whether service quality is weaker.

**Visuals:**
1. KPI cards: Night Customers, Night Repeat Rate, Repeat Night Customers, Night Refund Rate.
2. Column chart: Night orders per customer distribution (create a customer-grain summary table or bins upstream; do not approximate using order counts).
3. Clustered bars: Night vs Day AOV and refund rate.
4. Bar chart: Repeat rate by city.
5. Trend: Weekly night repeat rate and refund rate.
6. Table: city, customers, repeat customers, repeat rate, refund GMV, gross GMV.

## Page 5 — Free Delivery Experiment

Purpose: separate incremental demand from economic impact.

**Visuals:**
1. KPI cards: Assigned Users, Free Delivery Night Orders/User, Control Night Orders/User, Relative Lift, Night Variable CM/User difference.
2. Line chart: Week 9–16 orders per assigned user by group (group legend).
3. Line/column: Weekly treatment lift; annotate Week 9 and Week 16 estimates and confidence intervals in a companion table.
4. Clustered bar: Night conversion, overall conversion, day orders/user by group.
5. AOV comparison: Night AOV by group.
6. Variable CM: Night variable CM per assigned user and per night order by group.
7. Balance table: pre-launch city mix, tenure, pre-orders/user and pre-GMV/user.

Never use full night-store fixed cost as if it were separately incurred by each experimental arm. Compare variable CM in causal experiment visuals; fixed store-night cost is shared overhead.

## Drill-through page A — City Detail

Drill-through field: `DimCity[city]`.

Include city KPIs, night CM/order, weekly trends, hour-band economics, orders/store-night vs break-even, service and refund performance, and store-level ranking. Add a Back button.

## Drill-through page B — Store Detail

Drill-through field: `DimStore[store_id]`.

Include store name/ID, city, night-enabled status, orders by night date, store-night cost, CM by night, orders/store-night, on-time %, refund rate, and trend. Add a Back button.

## Tooltips and navigation

- Create a report-page tooltip for City and Store visuals with GMV, orders, AOV, refund rate, on-time %, variable CM and fixed costs.
- Use buttons with page navigation for the five main pages.
- Add a reset-filters bookmark.
- Enable drill-through from city and store visuals.
- Use descriptive visual titles with units (₹, %, orders, orders/user).


## Optional Page 6 — Data Quality & Definitions (recommended appendix)

Purpose: make M1 auditable from the dashboard itself.

Load a small `DataQualityAudit` summary table from the cleaning pipeline with one row per issue and fields such as `issue`, `raw_rows_affected`, `rows_removed`, `rows_standardized`, `final_rows`, and `treatment`. Include these source-backed checks:

- Raw orders: 340,249.
- Duplicate order rows removed: 3,702.
- UTC rows normalized to IST: 102,224.
- Non-canonical city strings standardized: 102,359.
- Raw test rows: 917 (900 unique test records after deduplication).
- Unique refund rows extracted: 10,005.
- Unique cancelled non-test orders excluded: 8,661.
- Final delivered analytical population: 316,981.

Use KPI cards for raw rows, duplicate rows removed, UTC rows converted and final delivered orders. Add a table with issue, affected rows, action and validation evidence. Retain the full reconciliation in the report/repository; dashboard summaries are not a substitute for the audit log.
