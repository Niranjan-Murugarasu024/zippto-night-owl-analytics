# Zippto Night Owl — Power BI Dashboard Build Pack

This pack is a build specification for a native Power BI Desktop report. It is based on the schema, metric definitions, and analytical results supplied in the Zippto Night Owl analysis notes.

## Important limitation

This is **not a `.pbix` file**. The conversation currently contains analysis-report text, not the actual cleaned CSV/Parquet exports or the Power BI project. A real `.pbix` must be assembled and refreshed in Power BI Desktop against the actual tables. Do not present this pack as a published dashboard.

## Recommended build order

1. Open Power BI Desktop and load the ten analytical exports from `data/analytical/powerbi/` (see `02_DATA_MODEL_AND_LOADING.md`). Use cleaned analytical tables, not raw duplicated/refund-event rows.
2. Create the relationships exactly as listed in the model guide. Set all relationships to single direction, one-to-many.
3. Add measures from `03_DAX_MEASURES.dax` (Modeling → New measure). Review the notes for fixed store-night costs and experiment reporting.
4. Build the five report pages (plus the recommended data-quality appendix) in `04_REPORT_PAGE_DESIGN.md`.
5. Add the two drill-through pages and configure synchronized slicers.
6. Run the acceptance checks in `05_VALIDATION_AND_PUBLISHING.md` against the actual model.
7. Save as `Zippto_Night_Owl.pbix`, publish to Power BI Service, then create a Publish to web link only if the tenant permits it and the dataset is safe for public access.

## Critical metric design choices

- The operational Contribution Margin measure deducts store-night costs once at the store × night grain.
- For a group-filtered operations view, the fixed store-night cost is allocated in proportion to that group's night-order share in the same selected city/date/hour context. Label this as an allocation, not a causal experiment result.
- The experiment page compares **variable contribution margin per assigned user**. Do not assign the entire fixed store-night cost to both treatment and control groups.
- The assigned-user denominator is based on all assigned users, including those with zero orders. The denominator ignores week/hour filters but retains City and Experiment Group filters.
- The 04–05 hour band has no orders in the supplied analysis. AOV and CM/order are undefined there; show blank / N.A., not ₹0.00.
