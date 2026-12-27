# Validation, acceptance testing and public publishing

## Numeric acceptance checks

Check the actual Power BI model against the source SQL/Python outputs. The values below are the reported reference numbers supplied in the analysis notes; they are acceptance targets, not a substitute for refreshing and testing the data.

| Check | Reported reference |
|---|---:|
| Cleaned delivered orders, all 16 weeks | 316,981 |
| Duplicate order rows removed | 3,702 |
| Raw UTC timestamp rows | 102,224 |
| Delivered orders since launch | 173,726 |
| Night delivered orders since launch | 29,343 |
| Night order share | 16.89% |
| Night AOV | ₹475.08 |
| Day AOV | ₹575.30 |
| Night on-time % | 80.31% |
| Day on-time % | 66.58% |
| Night refund rate | 2.72% |
| Day refund rate | 1.81% |
| Night CM/order | -₹24.36 |
| Day CM/order | +₹94.88 |
| Night repeat rate | 85.72% |
| Night store-night costs | ₹2,060,800 (896 × ₹2,300) |
| Free-delivery assigned users | 21,098 |
| Control assigned users | 20,902 |
| Free delivery night orders/user | 0.746706 |
| Control night orders/user | 0.650129 |
| Night-order frequency lift | +14.85% (rounding may display +14.86%) |

## Mandatory interaction tests

1. City slicer changes `FactOrders`, `FactStoreNightCosts` and `FactExperimentUsers` in sync.
2. Hour-band slicer changes order metrics and only includes store cost when a Night band is in context.
3. Week slicer filters both orders and store-night costs by date.
4. Experiment group slicer filters both `FactOrders` and `FactExperimentUsers`.
5. The assigned-user denominator includes users with zero orders; do not use an inner join or count only ordering users.
6. Night store cost appears once per selected store-night and does not multiply by order count.
7. In the Experiment page, fixed costs are not charged independently to both experiment arms; show variable CM/user.
8. Drill-through from City and Store pages returns the selected entity and has a working Back button.
9. `04–05` AOV and CM/order return blank when there are zero orders.
10. Report totals reconcile when no slicers are applied and when city/week/hour filters are combined.

## Refresh and performance

- Prefer Import mode for a static assessment dataset.
- Disable load for intermediate Power Query staging queries.
- Remove unused high-cardinality text columns from the model, but retain keys required for drill-through.
- Hide technical keys from report view where they are not useful.
- Set currency and percentage formats centrally in the model.
- Use explicit measures; avoid implicit aggregations in visuals.
- Refresh the model after changes and rerun acceptance checks.

## Public, no-login link

The assignment specifically requires a dashboard that opens without a login. In Power BI Service, use **File/Report → Embed report → Publish to web (public)** only if the option is enabled for your tenant.

Before publishing:
- Confirm the assessment dataset is safe for public exposure.
- Do not include real customer PII, private credentials, or confidential business data.
- Test the generated public link in a private/incognito browser window while signed out.
- Confirm every page renders, all slicers work, and the link does not require authentication.

Microsoft documents that Publish to web makes the report available to anyone on the internet without authentication and warns that the underlying semantic-model data is exposed. The feature can be disabled by tenant administrators. It also has limitations, including restrictions on RLS, DirectQuery and certain visual/report features. If Publish to web is disabled, ask the tenant admin; if it cannot be enabled in time, use the assignment's permitted no-login alternative (such as a public Streamlit dashboard) rather than sharing a login-gated Power BI link.

## Final submission checklist

- [ ] `.pbix` saved and opens locally.
- [ ] All five main pages and both drill-through pages work.
- [ ] SQL/notebook repository is public and was created after the permitted date.
- [ ] Dashboard link opens in a signed-out browser.
- [ ] Public report PDF/Doc link opens without a login and includes the CFO memo.
- [ ] The three-line project description is below the 600-character limit.
- [ ] Keep the public data/model free of real personal or confidential information.
