"""
Zippto Night Owl — Stage 6 Redesign: PBIP + TMDL + 6-Page Executive Report Generator.

Fixes empty visual placeholders by generating full `prototypeQuery` definitions
alongside `projections`, applies the Purple/Violet Zippto Night Owl design system
with a 18% left-hand sidebar + 82% main canvas, and builds all 6 pages.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple
import uuid
import pandas as pd


DEFAULT_ROOT = Path(r"e:\Accio")


def _det_guid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"zippto.nightowl.{seed}"))


def _pandas_to_tmdl_type(dtype_str: str) -> Tuple[str, str]:
    s = dtype_str.lower()
    if "int" in s:
        return "int64", "0"
    if "float" in s:
        return "double", "#,##0.00"
    if "bool" in s:
        return "boolean", ""
    if "datetime" in s:
        return "dateTime", "General Date"
    return "string", ""


def _build_table_tmdl(
    table_name: str,
    df: pd.DataFrame,
    param_name: str,
    rel_parquet_path: str,
) -> str:
    lines: List[str] = [
        f"table {table_name}",
        f"\tlineageTag: {_det_guid('table.' + table_name)}",
        "",
    ]
    m_type_map = {
        "int64": "Int64.Type",
        "double": "type number",
        "boolean": "type logical",
        "dateTime": "type datetime",
        "string": "type text",
    }
    col_transforms = []

    sort_by_map = {
        ("DimDate", "week_label"): "week_number",
        ("DimDate", "month_name"): "month_number",
        ("DimDate", "day_name"): "day_of_week",
        ("DimTime", "hour_label"): "hour",
        ("Stage5WeeklyResults", "week_label"): "week_number",
    }

    for col in df.columns:
        cname = str(col)
        tmdl_type, fmt = _pandas_to_tmdl_type(str(df[col].dtype))
        if cname.endswith("_date") or cname in ("date", "signup_date"):
            tmdl_type = "dateTime"
            fmt = "Short Date"
        lines.extend([
            f"\tcolumn '{cname}'",
            f"\t\tdataType: {tmdl_type}",
        ])
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        if (table_name, cname) in sort_by_map:
            lines.append(f"\t\tsortByColumn: {sort_by_map[(table_name, cname)]}")
        lines.extend([
            f"\t\tlineageTag: {_det_guid(f'col.{table_name}.{cname}')}",
            "\t\tsummarizeBy: none",
            f"\t\tsourceColumn: {cname}",
            "",
            "\t\tannotation SummarizationSetBy = Automatic",
            "",
        ])
        col_transforms.append(f'{{"{cname}", {m_type_map[tmdl_type]}}}')

    if table_name == "Stage5SecondaryResults":
        lines.extend([
            "\tcolumn 'ci_95' = \"[\" & FORMAT(Stage5SecondaryResults[ci_low], \"0.0000\") & \", \" & FORMAT(Stage5SecondaryResults[ci_high], \"0.0000\") & \"]\"",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.Stage5SecondaryResults.ci_95')}",
            "\t\tsummarizeBy: none",
            "",
            "\tcolumn 'Metric Name' = Stage5SecondaryResults[metric]",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.Stage5SecondaryResults.Metric_Name')}",
            "\t\tsummarizeBy: none",
            "",
            "\tcolumn 'Effect' = FORMAT(Stage5SecondaryResults[absolute_diff], \"0.0000;-0.0000;0.0000\")",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.Stage5SecondaryResults.Effect')}",
            "\t\tsummarizeBy: none",
            "",
            "\tcolumn '95% CI' = \"[\" & FORMAT(Stage5SecondaryResults[ci_low], \"0.0000\") & \", \" & FORMAT(Stage5SecondaryResults[ci_high], \"0.0000\") & \"]\"",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.Stage5SecondaryResults.95_CI')}",
            "\t\tsummarizeBy: none",
            "",
            "\tcolumn 'Holm-Adjusted p' = IF(Stage5SecondaryResults[holm_adjusted_p_value] < 0.001, \"<0.001\", FORMAT(Stage5SecondaryResults[holm_adjusted_p_value], \"0.0000\"))",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.Stage5SecondaryResults.Holm_p')}",
            "\t\tsummarizeBy: none",
            "",
        ])
    if table_name == "Stage5EconomicResults":
        lines.extend([
            "\tcolumn 'Metric' = SUBSTITUTE(Stage5EconomicResults[metric_label], \" (INR)\", \"\")",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.Stage5EconomicResults.Metric')}",
            "\t\tsummarizeBy: none",
            "",
            "\tcolumn 'Impact/User' = IF(Stage5EconomicResults[unit] = \"INR\", FORMAT(Stage5EconomicResults[per_user_ate], \"₹#,##0.00;-₹#,##0.00;₹0.00\"), FORMAT(Stage5EconomicResults[per_user_ate], \"0.00\"))",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.Stage5EconomicResults.Impact_User')}",
            "\t\tsummarizeBy: none",
            "",
            "\tcolumn 'Estimated Total Impact' = IF(Stage5EconomicResults[unit] = \"INR\", FORMAT(Stage5EconomicResults[estimated_treatment_population_impact], \"₹#,##0;-₹#,##0;₹0\"), FORMAT(Stage5EconomicResults[estimated_treatment_population_impact], \"#,##0\"))",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.Stage5EconomicResults.Est_Total_Impact')}",
            "\t\tsummarizeBy: none",
            "",
        ])
    if table_name == "DimTime":
        lines.extend([
            "\tcolumn 'Period' = DimTime[day_part]",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.DimTime.Period')}",
            "\t\tsummarizeBy: none",
            "",
        ])
    if table_name == "FactExperimentUserWeek":
        lines.extend([
            "\tcolumn 'week_label' = \"W\" & FactExperimentUserWeek[week_number]",
            "\t\tdataType: string",
            "\t\tsortByColumn: week_number",
            f"\t\tlineageTag: {_det_guid('col.FactExperimentUserWeek.week_label')}",
            "\t\tsummarizeBy: none",
            "",
        ])
    if table_name == "DimExperimentGroup":
        lines.extend([
            "\tcolumn 'experiment_group_label' = IF(DimExperimentGroup[experiment_group] = \"free_delivery\", \"Free Delivery\", \"Control\")",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.DimExperimentGroup.experiment_group_label')}",
            "\t\tsummarizeBy: none",
            "",
            "\tcolumn 'Arm' = IF(DimExperimentGroup[experiment_group] = \"free_delivery\", \"Free Delivery\", \"Control\")",
            "\t\tdataType: string",
            f"\t\tlineageTag: {_det_guid('col.DimExperimentGroup.Arm')}",
            "\t\tsummarizeBy: none",
            "",
        ])

    lines.extend([
        f"\tpartition '{table_name}' = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\tlet",
        f'\t\t\t\tSource = Parquet.Document(File.Contents({param_name} & "\\{rel_parquet_path}"), [Compression=null, LegacyColumnNameEncoding=false, MaxDepth=null]),',
        f'\t\t\t\tTyped = Table.TransformColumnTypes(Source, {{{", ".join(col_transforms)}}})',
        "\t\t\tin",
        "\t\t\t\tTyped",
        "",
    ])
    return "\n".join(lines)


def _build_measures_tmdl() -> str:
    measures: List[Tuple[str, str, str]] = [
        # Core Order Volume & Value
        ("Delivered Orders", "COUNTROWS(FactOrders)", "#,##0"),
        ("Pre-Launch Delivered Orders", "CALCULATE([Delivered Orders], KEEPFILTERS(FactOrders[is_since_launch] = FALSE()))", "#,##0"),
        ("Delivered Orders Since Launch", "CALCULATE([Delivered Orders], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "#,##0"),
        ("Delivered Orders Since Launch (All Hours)", "COALESCE([Delivered Orders Since Launch], 0)", "#,##0"),
        ("Cancelled Orders", "COUNTROWS(FactCancelledOrders)", "#,##0"),
        ("Total GMV", "SUM(FactOrders[gmv])", "₹#,##0.00"),
        ("Total GMV Since Launch", "CALCULATE([Total GMV], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00"),
        ("Total GMV Since Launch (₹M)", "[Total GMV Since Launch] / 1000000.0", "₹#,##0.00\"M\""),
        ("GMV (₹M)", "[Total GMV Since Launch (₹M)]", "₹#,##0.00\"M\""),
        ("Refunded GMV", "SUM(FactOrders[refund_amount])", "₹#,##0.00"),
        ("Refunded GMV Since Launch", "CALCULATE([Refunded GMV], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00"),
        ("Refunded GMV Since Launch (₹M)", "[Refunded GMV Since Launch] / 1000000.0", "₹#,##0.00\"M\""),
        ("Refunds (₹M)", "[Refunded GMV Since Launch (₹M)]", "₹#,##0.00\"M\""),
        ("Net GMV", "SUM(FactOrders[net_gmv])", "₹#,##0.00"),
        ("Net GMV Since Launch", "CALCULATE([Net GMV], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00"),
        ("Net GMV Since Launch (₹M)", "[Net GMV Since Launch] / 1000000.0", "₹#,##0.00\"M\""),
        ("Net GMV (₹M)", "[Net GMV Since Launch (₹M)]", "₹#,##0.00\"M\""),
        ("Total Discounts", "SUM(FactOrders[discount])", "₹#,##0.00"),
        ("Total Discounts Since Launch", "CALCULATE([Total Discounts], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00"),
        ("Commission Component (22%)", "0.22 * ([Net GMV Since Launch] - [Total Discounts Since Launch])", "₹#,##0.00"),
        ("Delivery Fee Revenue", "SUM(FactOrders[delivery_fee])", "₹#,##0.00"),
        ("Delivery Fee Since Launch", "CALCULATE([Delivery Fee Revenue], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00"),
        ("Net Revenue", "SUM(FactOrders[net_revenue])", "₹#,##0.00"),
        ("Net Revenue Since Launch", "CALCULATE([Net Revenue], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00"),
        ("Net Revenue Since Launch (₹M)", "[Net Revenue Since Launch] / 1000000.0", "₹#,##0.00\"M\""),
        ("Net Revenue (₹M)", "[Net Revenue Since Launch (₹M)]", "₹#,##0.00\"M\""),
        ("Net Revenue per Order", "DIVIDE([Net Revenue], [Delivered Orders])", "₹#,##0.00"),
        ("Rider Cost", "SUM(FactOrders[rider_cost])", "₹#,##0.00"),
        ("Rider Cost Since Launch", "CALCULATE([Rider Cost], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00"),
        ("Packaging Cost", "SUM(FactOrders[packaging_cost])", "₹#,##0.00"),
        ("Packaging Cost Since Launch", "CALCULATE([Packaging Cost], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00"),
        ("Variable Contribution Margin", "SUM(FactOrders[variable_contribution_margin])", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Variable CM Since Launch", "CALCULATE([Variable Contribution Margin], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Variable CM per Order", "DIVIDE([Variable Contribution Margin], [Delivered Orders])", "₹#,##0.00;-₹#,##0.00;₹0.00"),

        # Day / Night Operational Metrics (Since Launch)
        ("Night Orders", "CALCULATE([Delivered Orders], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = TRUE()))", "#,##0"),
        ("Day Orders", "CALCULATE([Delivered Orders], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = FALSE()))", "#,##0"),
        ("Night Order Share", "DIVIDE([Night Orders], [Delivered Orders Since Launch])", "0.0000%"),
        ("AOV", "DIVIDE([Total GMV], [Delivered Orders])", "₹#,##0.00"),
        ("Night AOV", "CALCULATE([AOV], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = TRUE()))", "₹#,##0.00"),
        ("Day AOV", "CALCULATE([AOV], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = FALSE()))", "₹#,##0.00"),
        ("On-Time Orders", "CALCULATE([Delivered Orders], KEEPFILTERS(FactOrders[on_time_flag] = TRUE()))", "#,##0"),
        ("On-Time Rate", "DIVIDE([On-Time Orders], [Delivered Orders])", "0.00%"),
        ("On-Time Rate Since Launch", "CALCULATE([On-Time Rate], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()))", "0.0%"),
        ("Night On-Time Rate", "CALCULATE([On-Time Rate], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = TRUE()))", "0.00%"),
        ("Day On-Time Rate", "CALCULATE([On-Time Rate], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = FALSE()))", "0.00%"),
        ("Refund Rate", "DIVIDE([Refunded GMV], [Total GMV])", "0.00%"),
        ("Night Refund Rate", "CALCULATE([Refund Rate], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = TRUE()))", "0.00%"),
        ("Day Refund Rate", "CALCULATE([Refund Rate], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = FALSE()))", "0.00%"),

        # City & Store Dimensions
        ("Total Cities", "COUNTROWS(DimCity)", "0"),
        ("Active Stores", "COUNTROWS(DimStore)", "0"),
        ("Night-Enabled Stores", "CALCULATE(COUNTROWS(DimStore), KEEPFILTERS(DimStore[night_enabled] = TRUE()))", "0"),

        # Fixed Store-Night Cost & Operational Contribution Margin
        ("Fixed Store-Night Cost", "VAR HasNight = COUNTROWS(CALCULATETABLE(VALUES(DimTime[day_part]), KEEPFILTERS(DimTime[day_part] = \"Night\"))) > 0 RETURN IF(HasNight, SUM(FactStoreNightCosts[fixed_store_night_cost]), BLANK())", "₹#,##0.00"),
        ("Operating Cost Component (Since Launch)", "SWITCH(SELECTEDVALUE(CostComponentDim[Cost Component]), \"Rider Cost\", [Rider Cost Since Launch], \"Packaging Cost\", [Packaging Cost Since Launch], \"Fixed Night Store Cost\", [Fixed Store-Night Cost], [Rider Cost Since Launch] + [Packaging Cost Since Launch] + COALESCE([Fixed Store-Night Cost], 0))", "₹#,##0.00"),
        ("Night Variable CM", "CALCULATE([Variable Contribution Margin], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = TRUE()))", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Day Variable CM", "CALCULATE([Variable Contribution Margin], KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = FALSE()))", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Night Operational CM (Portfolio)", "[Night Variable CM] - SUM(FactStoreNightCosts[fixed_store_night_cost])", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Night Variable CM (₹L)", "[Night Variable CM] / 100000.0", "₹#,##0.00\"L\";-₹#,##0.00\"L\";₹0.00\"L\""),
        ("Fixed Store-Night Cost (₹L)", "[Fixed Store-Night Cost] / 100000.0", "₹#,##0.00\"L\""),
        ("Night Operational CM (₹L)", "[Night Operational CM (Portfolio)] / 100000.0", "₹#,##0.00\"L\";-₹#,##0.00\"L\";₹0.00\"L\""),
        ("Night CM per Order (Fully Loaded)", "DIVIDE([Night Operational CM (Portfolio)], [Night Orders])", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Day CM per Order", "DIVIDE([Day Variable CM], [Day Orders])", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Operational CM (Since Launch)", "[Variable CM Since Launch] - [Fixed Store-Night Cost]", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Operational CM per Order", "DIVIDE([Operational CM (Since Launch)], [Delivered Orders Since Launch])", "₹#,##0.00;-₹#,##0.00;₹0.00"),
        ("Executive Insight Summary", "\"Night orders represent \" & FORMAT(COALESCE([Night Order Share], 0), \"0.00%\") & \" of since-launch delivered volume (\" & FORMAT(COALESCE([Night Orders], 0), \"#,##0\") & \" / \" & FORMAT(COALESCE([Delivered Orders Since Launch], 0), \"#,##0\") & \").\" & UNICHAR(10) & \"Night Operational CM: \" & FORMAT(COALESCE([Night Operational CM (Portfolio)], 0), \"₹#,##0.00;-₹#,##0.00;₹0.00\") & \" | Night CM/order: \" & FORMAT(COALESCE([Night CM per Order (Fully Loaded)], 0), \"₹#,##0.00;-₹#,##0.00;₹0.00\") & \" | Day CM/order: \" & FORMAT(COALESCE([Day CM per Order], 0), \"+₹#,##0.00;-₹#,##0.00;₹0.00\") & \".\"", ""),
        ("Executive Insight Line 1", "\"Night represents \" & FORMAT(COALESCE([Night Order Share], 0), \"0.00%\") & \" of since-launch delivered volume (\" & FORMAT(COALESCE([Night Orders], 0), \"#,##0\") & \" / \" & FORMAT(COALESCE([Delivered Orders Since Launch], 0), \"#,##0\") & \").\"", ""),
        ("Executive Insight Line 2", "\"Night Operational CM: \" & FORMAT(COALESCE([Night Operational CM (Portfolio)], 0), \"₹#,##0.00;-₹#,##0.00;₹0.00\") & \" | Night CM/order: \" & FORMAT(COALESCE([Night CM per Order (Fully Loaded)], 0), \"₹#,##0.00;-₹#,##0.00;₹0.00\") & \" | Day CM/order: \" & FORMAT(COALESCE([Day CM per Order], 0), \"+₹#,##0.00;-₹#,##0.00;₹0.00\") & \".\"", ""),

        # Repeat Customer Rate (Night Since Launch)
        ("Night Customers", "CALCULATE(DISTINCTCOUNT(FactOrders[customer_id]), KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = TRUE()))", "#,##0"),
        ("Night Repeat Customers", "VAR CustTbl = CALCULATETABLE(ADDCOLUMNS(VALUES(FactOrders[customer_id]), \"@N\", CALCULATE(COUNTROWS(FactOrders))), KEEPFILTERS(FactOrders[is_since_launch] = TRUE()), KEEPFILTERS(FactOrders[is_night_order] = TRUE())) RETURN COUNTROWS(FILTER(CustTbl, [@N] >= 2))", "#,##0"),
        ("Night Repeat Rate", "DIVIDE([Night Repeat Customers], [Night Customers])", "0.00%"),

        # Transaction-Level FactRefunds
        ("Refund Transaction Count (FactRefunds)", "COUNTROWS(FactRefunds)", "#,##0"),
        ("Refund Amount (By Refund Date)", "SUM(FactRefunds[refund_amount])", "₹#,##0.00"),
        ("Refund Amount (By Original Order Date)", "CALCULATE(SUM(FactRefunds[refund_amount]), USERELATIONSHIP(FactRefunds[original_order_date_key], DimDate[date_key]))", "₹#,##0.00"),

        # Experiment Measures (From FactExperimentUsers & FactExperimentUserWeek)
        ("Assigned Users (ITT)", "COUNTROWS(FactExperimentUsers)", "#,##0"),
        ("Assigned Users", "[Assigned Users (ITT)]", "#,##0"),
        ("Treatment Users", "CALCULATE([Assigned Users (ITT)], REMOVEFILTERS(DimExperimentGroup), DimExperimentGroup[experiment_group] = \"free_delivery\")", "#,##0"),
        ("Control Users", "CALCULATE([Assigned Users (ITT)], REMOVEFILTERS(DimExperimentGroup), DimExperimentGroup[experiment_group] = \"control\")", "#,##0"),
        ("Exp Post Night Orders", "SUM(FactExperimentUsers[post_assignment_night_orders])", "#,##0"),
        ("Exp Post Night Orders per User", "DIVIDE([Exp Post Night Orders], [Assigned Users (ITT)])", "0.000000"),
        ("Arm Night Orders per User", "IF(HASONEVALUE(DimExperimentGroup[experiment_group]), [Exp Post Night Orders per User], BLANK())", "0.0000"),
        ("Orders/User", "[Arm Night Orders per User]", "0.0000"),
        ("Treatment Night Orders per User", "CALCULATE([Exp Post Night Orders per User], REMOVEFILTERS(DimExperimentGroup), DimExperimentGroup[experiment_group] = \"free_delivery\")", "0.0000"),
        ("Control Night Orders per User", "CALCULATE([Exp Post Night Orders per User], REMOVEFILTERS(DimExperimentGroup), DimExperimentGroup[experiment_group] = \"control\")", "0.0000"),
        ("Exp Night Orders Lift % (Descriptive)", "DIVIDE([Treatment Night Orders per User] - [Control Night Orders per User], [Control Night Orders per User])", "0.00%"),
        ("Exp Night Conversion Rate", "DIVIDE(CALCULATE(COUNTROWS(FactExperimentUsers), KEEPFILTERS(FactExperimentUsers[night_customer_converted] = TRUE())), [Assigned Users (ITT)])", "0.00%"),
        ("Exp Overall Conversion Rate", "DIVIDE(CALCULATE(COUNTROWS(FactExperimentUsers), KEEPFILTERS(FactExperimentUsers[has_any_post_assignment_delivered_order] = TRUE())), [Assigned Users (ITT)])", "0.00%"),
        ("Weekly Night Orders per User", "DIVIDE(SUM(FactExperimentUserWeek[weekly_night_orders]), DISTINCTCOUNT(FactExperimentUserWeek[customer_id]))", "0.0000"),

        # Stage 5 Inferential Reference Measures (Slicer-Independent)
        ("Stage 5 Primary ATE", "MAX(Stage5PrimaryResult[ate_absolute_diff])", "+0.0000;-0.0000;0.0000"),
        ("Stage 5 Primary Lift %", "MAX(Stage5PrimaryResult[relative_lift_pct]) / 100.0", "+0.00%;-0.00%;0.00%"),
        ("Stage 5 Net Revenue Effect / User", "CALCULATE(MAX(Stage5EconomicResults[per_user_ate]), Stage5EconomicResults[metric_column] = \"post_assignment_total_net_revenue\")", "₹#,##0.0000"),
        ("Stage 5 Total Var CM Effect / User", "CALCULATE(MAX(Stage5EconomicResults[per_user_ate]), Stage5EconomicResults[metric_column] = \"post_assignment_total_variable_cm\")", "₹#,##0.0000"),
        ("Stage 5 Night Var CM Effect / User", "CALCULATE(MAX(Stage5EconomicResults[per_user_ate]), Stage5EconomicResults[metric_column] = \"post_assignment_night_variable_cm\")", "₹#,##0.00"),

        # Data Quality & Governance Anchors (Page 6)
        ("Total Source Tables", "17", "0"),
        ("Duplicate Order Records Removed", "3702", "#,##0"),
        ("Raw UTC Records", "102224", "#,##0"),
        ("Automated Tests Passed", "65", "0"),
        ("Cancelled-Only Post Users", "CALCULATE(COUNTROWS(FactExperimentUsers), KEEPFILTERS(FactExperimentUsers[has_any_post_assignment_order] = TRUE()), KEEPFILTERS(FactExperimentUsers[has_any_post_assignment_delivered_order] = FALSE()))", "#,##0"),
        ("Weekly Free Delivery Orders/User", "SELECTEDVALUE(Stage5WeeklyResults[treat_night_orders_per_user])", "0.0000"),
        ("Weekly Control Orders/User", "SELECTEDVALUE(Stage5WeeklyResults[control_night_orders_per_user])", "0.0000"),
        ("Weekly Relative Lift", "DIVIDE(SELECTEDVALUE(Stage5WeeklyResults[rel_lift_pct]), 100)", "+0.00%;-0.00%;0.00%"),
    ]

    lines = [
        "table _Measures",
        f"\tlineageTag: {_det_guid('table._Measures')}",
        "",
    ]
    for name, expr, fmt in measures:
        lines.append(f"\tmeasure '{name}' = {expr}")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tlineageTag: {_det_guid('measure.' + name)}")
        lines.append("")

    lines.extend([
        "\tcolumn Value",
        "\t\tdataType: int64",
        "\t\tisHidden",
        "\t\tlineageTag: " + _det_guid("col._Measures.Value"),
        "\t\tsummarizeBy: sum",
        "\t\tsourceColumn: [Value]",
        "",
        "\tpartition '_Measures' = calculated",
        "\t\tmode: import",
        "\t\tsource = { (1) }",
        "",
    ])
    return "\n".join(lines)


def _build_relationships_tmdl() -> str:
    rels = [
        ("FactOrders", "date_key", "DimDate", "date_key", True),
        ("FactOrders", "time_key", "DimTime", "time_key", True),
        ("FactOrders", "city_key", "DimCity", "city_key", True),
        ("FactOrders", "customer_key", "DimCustomer", "customer_key", True),
        ("FactOrders", "store_key", "DimStore", "store_key", True),
        ("FactOrders", "rider_key", "DimRider", "rider_key", True),
        ("FactRefunds", "refund_date_key", "DimDate", "date_key", True),
        ("FactRefunds", "original_order_date_key", "DimDate", "date_key", False),
        ("FactRefunds", "refund_time_key", "DimTime", "time_key", True),
        ("FactRefunds", "city_key", "DimCity", "city_key", True),
        ("FactRefunds", "customer_key", "DimCustomer", "customer_key", True),
        ("FactRefunds", "store_key", "DimStore", "store_key", True),
        ("FactCancelledOrders", "date_key", "DimDate", "date_key", True),
        ("FactCancelledOrders", "time_key", "DimTime", "time_key", True),
        ("FactCancelledOrders", "city_key", "DimCity", "city_key", True),
        ("FactCancelledOrders", "customer_key", "DimCustomer", "customer_key", True),
        ("FactCancelledOrders", "store_key", "DimStore", "store_key", True),
        ("FactCancelledOrders", "rider_key", "DimRider", "rider_key", True),
        ("FactExperimentUsers", "customer_key", "DimCustomer", "customer_key", True),
        ("FactExperimentUsers", "city_key", "DimCity", "city_key", True),
        ("FactExperimentUsers", "experiment_group_key", "DimExperimentGroup", "experiment_group_key", True),
        ("FactExperimentUserWeek", "customer_key", "DimCustomer", "customer_key", True),
        ("FactExperimentUserWeek", "experiment_group_key", "DimExperimentGroup", "experiment_group_key", True),
        ("FactStoreNightCosts", "store_key", "DimStore", "store_key", True),
        ("FactStoreNightCosts", "city_key", "DimCity", "city_key", True),
        ("FactStoreNightCosts", "date_key", "DimDate", "date_key", True),
    ]
    lines: List[str] = []
    for ft, fc, dt, dc, active in rels:
        rid = _det_guid(f"rel.{ft}.{fc}->{dt}.{dc}")
        lines.append(f"relationship {rid}")
        if not active:
            lines.append("\tisActive: false")
        lines.append(f"\tfromColumn: {ft}.{fc}")
        lines.append(f"\ttoColumn: {dt}.{dc}")
        lines.append("")
    return "\n".join(lines)


def _field_ref(table: str, prop: str, is_measure: bool, display_name: str = "") -> Dict[str, Any]:
    ref: Dict[str, Any] = {"queryRef": f"{table}.{prop}", "active": True, "_table": table, "_prop": prop, "_is_measure": is_measure}
    if display_name:
        ref["displayName"] = display_name
    return ref


def _m(name: str, display_name: str = "") -> Dict[str, Any]:
    return _field_ref("_Measures", name, True, display_name=display_name)


def _c(table: str, col: str, display_name: str = "") -> Dict[str, Any]:
    return _field_ref(table, col, False, display_name=display_name)


def _build_prototype_query(all_refs: List[Dict[str, Any]], order_by: List[Tuple[Dict[str, Any], int]] = None) -> Dict[str, Any]:
    entities: Dict[str, str] = {}
    select_items: List[Dict[str, Any]] = []
    seen_names: Set[str] = set()

    for idx, ref in enumerate(all_refs):
        tbl = ref["_table"]
        prop = ref["_prop"]
        qname = ref["queryRef"]
        if qname in seen_names:
            continue
        seen_names.add(qname)

        if tbl not in entities:
            alias = f"t{len(entities)}"
            entities[tbl] = alias
        alias = entities[tbl]

        if ref["_is_measure"]:
            select_items.append({
                "Measure": {
                    "Expression": {"SourceRef": {"Source": alias}},
                    "Property": prop,
                },
                "Name": qname,
            })
        else:
            select_items.append({
                "Column": {
                    "Expression": {"SourceRef": {"Source": alias}},
                    "Property": prop,
                },
                "Name": qname,
            })

    pq: Dict[str, Any] = {
        "Version": 2,
        "From": [{"Name": alias, "Entity": tbl, "Type": 0} for tbl, alias in entities.items()],
        "Select": select_items,
    }
    if order_by:
        ob_list = []
        for ob_ref, direction in order_by:
            alias = entities.get(ob_ref["_table"])
            if not alias:
                continue
            key = "Measure" if ob_ref["_is_measure"] else "Column"
            ob_list.append({
                "Direction": direction,
                "Expression": {
                    key: {
                        "Expression": {"SourceRef": {"Source": alias}},
                        "Property": ob_ref["_prop"],
                    }
                },
            })
        if ob_list:
            pq["OrderBy"] = ob_list
    return pq


def _visual(
    name: str,
    vtype: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    projections_raw: Dict[str, List[Dict[str, Any]]],
    subtitle: str = "",
    order_by: List[Tuple[Dict[str, Any], int]] = None,
    extra_objects: Dict[str, Any] = None,
    column_properties: Dict[str, Dict[str, str]] = None,
) -> Dict[str, Any]:
    all_refs: List[Dict[str, Any]] = []
    clean_projs: Dict[str, List[Dict[str, Any]]] = {}
    for role, items in projections_raw.items():
        proj_list = []
        for it in items:
            entry: Dict[str, Any] = {"queryRef": it["queryRef"], "active": True}
            if "displayName" in it:
                entry["displayName"] = it["displayName"]
            proj_list.append(entry)
        clean_projs[role] = proj_list
        all_refs.extend(items)

    vc_objects: Dict[str, Any] = {
        "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true" if title else "false"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}]
    }
    if subtitle:
        vc_objects["subTitle"] = [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{subtitle}'"}}}}}]

    objects: Dict[str, Any] = {}
    if vtype == "slicer":
        objects["data"] = [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}]
        objects["header"] = [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}]
    if vtype == "card":
        objects["labels"] = [{"properties": {"labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]
        objects["categoryLabels"] = [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}]
    if extra_objects:
        objects.update(extra_objects)

    single_visual: Dict[str, Any] = {
        "visualType": vtype,
        "projections": clean_projs,
        "prototypeQuery": _build_prototype_query(all_refs, order_by=order_by),
        "drillFilterOtherVisuals": True,
        "objects": objects,
        "vcObjects": vc_objects,
    }
    if column_properties:
        single_visual["columnProperties"] = column_properties

    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}],
        "singleVisual": single_visual,
    }
    return {"x": x, "y": y, "z": 0, "width": w, "height": h, "config": json.dumps(cfg)}


def _textbox(name: str, x: int, y: int, w: int, h: int, text: str, font_size: str = "11pt", color: str = "#F5F1EC", bg_color: str = "#202020", bold: bool = True, font_family: str = "Segoe UI") -> Dict[str, Any]:
    cfg = {
        "name": name,
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}],
        "singleVisual": {
            "visualType": "textbox",
            "drillFilterOtherVisuals": True,
            "objects": {
                "general": [{
                    "properties": {
                        "paragraphs": [{
                            "textRuns": [{
                                "value": text,
                                "textStyle": {
                                    "fontFamily": font_family,
                                    "fontWeight": "bold" if bold else "normal",
                                    "fontSize": font_size,
                                    "color": color,
                                },
                            }]
                        }]
                    }
                }]
            },
            "vcObjects": {
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": bg_color}}, "transparency": {"expr": {"Literal": {"Value": "0D"}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": 0, "width": w, "height": h, "config": json.dumps(cfg)}


def _sidebar(prefix: str, page_title: str, slicers: List[Tuple[str, str, str]]) -> List[Dict[str, Any]]:
    """Build the 18% (230px) left-hand dark charcoal (#202020) navigation & filter sidebar."""
    items: List[Dict[str, Any]] = [
        _textbox(f"{prefix}_brand", 0, 0, 230, 82, "ZIPTTO\nNIGHT OWL", font_size="17pt", color="#F5F1EC", bg_color="#202020", bold=True, font_family="Georgia"),
        _textbox(f"{prefix}_accent", 0, 82, 230, 4, "", font_size="4pt", color="#F04455", bg_color="#F04455", bold=False),
        _textbox(f"{prefix}_pg_lbl", 0, 86, 230, 38, page_title, font_size="11.5pt", color="#EFA5A8", bg_color="#202020", bold=True, font_family="Georgia"),
        _textbox(f"{prefix}_bg_pad", 0, 124, 230, 596, "", font_size="10pt", color="#A5A5A5", bg_color="#202020", bold=False),
    ]
    y_pos = 140
    for idx, (lbl, tbl, col) in enumerate(slicers):
        items.append(_visual(f"{prefix}_slc_{idx}", "slicer", 14, y_pos, 202, 74, lbl, {"Values": [_c(tbl, col)]}))
        y_pos += 86
    return items


CANVAS_WIDTH = 1280
CANVAS_HEIGHT = 720
OUTER_MARGIN_X = 10
OUTER_MARGIN_Y = 8
SIDEBAR_X = OUTER_MARGIN_X
SIDEBAR_Y = OUTER_MARGIN_Y
SIDEBAR_WIDTH = 184
SIDEBAR_HEIGHT = CANVAS_HEIGHT - 2 * OUTER_MARGIN_Y
MAIN_START_X = 206
MAIN_RIGHT_X = CANVAS_WIDTH - OUTER_MARGIN_X
MAIN_WIDTH = MAIN_RIGHT_X - MAIN_START_X


def _normalize_pages_to_1280x720(pages: List[Dict[str, Any]]) -> None:
    """Normalize pages to canonical 1280x720 using shared outer-frame constants."""
    sb_scale_x = float(SIDEBAR_WIDTH) / 230.0
    sb_scale_y = float(SIDEBAR_HEIGHT) / 720.0
    main_scale_x = float(MAIN_WIDTH) / 1018.0
    main_scale_y = float(SIDEBAR_HEIGHT) / 692.0

    for page in pages:
        page["width"] = CANVAS_WIDTH
        page["height"] = CANVAS_HEIGHT
        for vc in page.get("visualContainers", []):
            x, y, w, h = vc["x"], vc["y"], vc["width"], vc["height"]
            if x < 240:
                nx = round(SIDEBAR_X + x * sb_scale_x)
                nright = round(SIDEBAR_X + (x + w) * sb_scale_x)
                ny = round(SIDEBAR_Y + y * sb_scale_y)
                nbottom = round(SIDEBAR_Y + (y + h) * sb_scale_y)
            else:
                nx = round(MAIN_START_X + (x - 246.0) * main_scale_x)
                nright = round(MAIN_START_X + (x + w - 246.0) * main_scale_x)
                ny = round(OUTER_MARGIN_Y + (y - 16.0) * main_scale_y)
                nbottom = round(OUTER_MARGIN_Y + (y + h - 16.0) * main_scale_y)
            nw = max(1, nright - nx)
            nh = max(1, nbottom - ny)

            vc["x"], vc["y"], vc["width"], vc["height"] = nx, ny, nw, nh
            cfg = json.loads(vc["config"])
            pos = cfg["layouts"][0]["position"]
            pos["x"], pos["y"], pos["width"], pos["height"] = nx, ny, nw, nh
            vc["config"] = json.dumps(cfg)


def _build_report_json() -> Dict[str, Any]:
    pages = [
        {
            "name": "ExecutiveOverview",
            "displayName": "1. Executive Overview",
            "width": 1280, "height": 720,
            "visualContainers": [
                *_sidebar("p1", "Executive Overview", [
                    ("Experiment Week", "DimDate", "week_label"),
                    ("City", "DimCity", "city"),
                    ("Day / Night", "DimTime", "day_part"),
                ]),
                _visual("p1_kpi1", "card", 246, 16, 194, 94, "Delivered Orders", {"Values": [_m("Delivered Orders")]}, subtitle="All Dates (16W Default)", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p1_kpi2", "card", 452, 16, 194, 94, "Net Revenue", {"Values": [_m("Net Revenue")]}, subtitle="All Dates (16W Default)", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p1_kpi3", "card", 658, 16, 194, 94, "Variable CM", {"Values": [_m("Variable Contribution Margin")]}, subtitle="All Dates (16W Default)", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p1_kpi4", "card", 864, 16, 194, 94, "Night Operational CM", {"Values": [_m("Night Operational CM (Portfolio)")]}, subtitle="Since Launch (Portfolio)", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p1_kpi5", "card", 1070, 16, 194, 94, "Night Order Share", {"Values": [_m("Night Order Share")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p1_insight", "card", 246, 122, 1018, 62, "", {"Values": [_m("Executive Insight Summary")]}, extra_objects={
                    "labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "12D"}}}, "wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": "#F5F1EC"}}}}],
                }),
                _visual("p1_trend", "lineClusteredColumnComboChart", 246, 196, 604, 276, "Weekly Orders & Net Revenue Trend", {
                    "Category": [_c("DimDate", "week_label")],
                    "Y": [_m("Delivered Orders")],
                    "Y2": [_m("Net Revenue")],
                }, subtitle="All-Period (W1–W16, Chronological)", extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "preferredCategoryWidth": {"expr": {"Literal": {"Value": "10D"}}}, "innerPadding": {"expr": {"Literal": {"Value": "25L"}}}, "maxMarginFactor": {"expr": {"Literal": {"Value": "5L"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#B5B5B5"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "y2Axis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "1D"}}}, "labelColor": {"solid": {"color": "#C0C0C0"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "legend": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
                _visual("p1_city_gmv", "clusteredBarChart", 862, 196, 402, 276, "City Net GMV & Variable CM (Since Launch)", {
                    "Category": [_c("DimCity", "city")],
                    "Y": [_m("Net GMV Since Launch"), _m("Variable CM Since Launch")],
                }, order_by=[(_m("Net GMV Since Launch"), 2)], extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "preferredCategoryWidth": {"expr": {"Literal": {"Value": "12D"}}}, "innerPadding": {"expr": {"Literal": {"Value": "0L"}}}, "fontSize": {"expr": {"Literal": {"Value": "11D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#B5B5B5"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "legend": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "showTitle": {"expr": {"Literal": {"Value": "false"}}}, "position": {"expr": {"Literal": {"Value": "'Top'"}}}, "labelColor": {"solid": {"color": "#FFFFFF"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "labels": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "color": {"solid": {"color": "#F5F1EC"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
                _visual("p1_dp_cmp", "tableEx", 246, 484, 624, 220, "Day vs Night Profitability (Since Launch)", {
                    "Values": [
                        _c("DimTime", "day_part", "Day/Night"),
                        _m("Delivered Orders Since Launch", "Delivered Orders"),
                        _m("AOV", "AOV"),
                        _m("On-Time Rate", "On-Time Rate"),
                        _m("Refund Rate", "Refund Rate"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "11D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "6D"}}}}}],
                    "columnWidth": [
                        {"selector": {"metadata": "DimTime.day_part"}, "properties": {"value": {"expr": {"Literal": {"Value": "95D"}}}}},
                        {"selector": {"metadata": "_Measures.Delivered Orders Since Launch"}, "properties": {"value": {"expr": {"Literal": {"Value": "155D"}}}}},
                        {"selector": {"metadata": "_Measures.AOV"}, "properties": {"value": {"expr": {"Literal": {"Value": "95D"}}}}},
                        {"selector": {"metadata": "_Measures.On-Time Rate"}, "properties": {"value": {"expr": {"Literal": {"Value": "120D"}}}}},
                        {"selector": {"metadata": "_Measures.Refund Rate"}, "properties": {"value": {"expr": {"Literal": {"Value": "115D"}}}}},
                    ],
                }, column_properties={
                    "DimTime.day_part": {"displayName": "Day Part"},
                    "_Measures.Delivered Orders Since Launch": {"displayName": "Delivered Orders"},
                    "_Measures.AOV": {"displayName": "AOV"},
                    "_Measures.On-Time Rate": {"displayName": "On-Time Rate"},
                    "_Measures.Refund Rate": {"displayName": "Refund Rate"},
                }),
                _visual("p1_city_cm", "clusteredBarChart", 882, 484, 382, 220, "Night CM per Order by City (Worst to Best)", {
                    "Category": [_c("DimCity", "city")],
                    "Y": [_m("Night CM per Order (Fully Loaded)")],
                }, order_by=[(_m("Night CM per Order (Fully Loaded)"), 1)], extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "preferredCategoryWidth": {"expr": {"Literal": {"Value": "20D"}}}, "innerPadding": {"expr": {"Literal": {"Value": "15L"}}}, "fontSize": {"expr": {"Literal": {"Value": "11D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#B5B5B5"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "labels": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}, "color": {"solid": {"color": "#F5F1EC"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
            ],
        },
        {
            "name": "NightOwlOperations",
            "displayName": "2. Night Owl Operations",
            "width": 1280, "height": 720,
            "visualContainers": [
                *_sidebar("p2", "Night Owl Operations", [
                    ("City", "DimCity", "city"),
                    ("Hour (IST)", "DimTime", "hour_label"),
                    ("Rider", "DimRider", "rider_id"),
                ]),
                _visual("p2_kpi1", "card", 246, 16, 194, 94, "Night Orders", {"Values": [_m("Night Orders")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "1D"}}}}}]}),
                _visual("p2_kpi2", "card", 452, 16, 194, 94, "Night Order Share", {"Values": [_m("Night Order Share")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p2_kpi3", "card", 658, 16, 194, 94, "Night AOV", {"Values": [_m("Night AOV")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p2_kpi4", "card", 864, 16, 194, 94, "Night On-Time Rate", {"Values": [_m("Night On-Time Rate")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p2_kpi5", "card", 1070, 16, 194, 94, "Night Refund Rate", {"Values": [_m("Night Refund Rate")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p2_hr_ord", "clusteredColumnChart", 246, 122, 503, 288, "Delivered Orders by Hour (IST, 00–23)", {
                    "Category": [_c("DimTime", "hour")],
                    "Y": [_m("Delivered Orders Since Launch (All Hours)")],
                }, subtitle="Since Launch (All 24 Hours, Continuous 0–23)", extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "axisType": {"expr": {"Literal": {"Value": "'Continuous'"}}}, "start": {"expr": {"Literal": {"Value": "0D"}}}, "end": {"expr": {"Literal": {"Value": "23D"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#B5B5B5"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
                _visual("p2_hr_sla", "lineChart", 761, 122, 503, 288, "On-Time Rate by Hour (IST, 00–23)", {
                    "Category": [_c("DimTime", "hour")],
                    "Y": [_m("On-Time Rate Since Launch")],
                }, subtitle="All-Day Since Launch | Night Benchmark: 80.31%", extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "axisType": {"expr": {"Literal": {"Value": "'Continuous'"}}}, "start": {"expr": {"Literal": {"Value": "0D"}}}, "end": {"expr": {"Literal": {"Value": "23D"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "start": {"expr": {"Literal": {"Value": "0D"}}}, "end": {"expr": {"Literal": {"Value": "1D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
                _visual("p2_canc_ref", "tableEx", 246, 422, 452, 282, "Delivered, Cancelled & Refunded by City (All-Period)", {
                    "Values": [
                        _c("DimCity", "city", "City"),
                        _m("Delivered Orders", "Delivered Orders"),
                        _m("Cancelled Orders", "Cancelled Orders"),
                        _m("Refund Transaction Count (FactRefunds)", "Refund Transactions"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "4D"}}}}}],
                }),
                _visual("p2_hr_tbl", "tableEx", 710, 422, 554, 282, "Hourly Operations Summary (Since Launch)", {
                    "Values": [
                        _c("DimTime", "hour_label", "Hour (IST)"),
                        _c("DimTime", "day_part", "Period"),
                        _m("Delivered Orders Since Launch (All Hours)", "Delivered Orders"),
                        _m("AOV", "AOV"),
                        _m("On-Time Rate Since Launch", "On-Time Rate"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "3D"}}}}}],
                }),
            ],
        },
        {
            "name": "CityAndStorePerformance",
            "displayName": "3. City and Store Performance",
            "width": 1280, "height": 720,
            "visualContainers": [
                *_sidebar("p3", "City & Store Performance", [
                    ("City", "DimCity", "city"),
                    ("Store", "DimStore", "store_id"),
                    ("Night-Enabled Status", "DimStore", "night_enabled"),
                ]),
                _visual("p3_kpi1", "card", 246, 16, 245, 94, "Total Cities", {"Values": [_m("Total Cities")]}, subtitle="Active Markets", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "25D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p3_kpi2", "card", 503, 16, 245, 94, "Active Stores", {"Values": [_m("Active Stores")]}, subtitle="All-Period Portfolio", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "25D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p3_kpi3", "card", 760, 16, 245, 94, "Night-Enabled Stores", {"Values": [_m("Night-Enabled Stores")]}, subtitle="16 of 28 Active Stores", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "25D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p3_kpi4", "card", 1017, 16, 247, 94, "Night CM / Order (Loaded)", {"Values": [_m("Night CM per Order (Fully Loaded)")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "25D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p3_city_gmv", "clusteredBarChart", 246, 122, 503, 288, "City Net GMV Ranking (Since Launch)", {
                    "Category": [_c("DimCity", "city")],
                    "Y": [_m("Net GMV Since Launch")],
                }, order_by=[(_m("Net GMV Since Launch"), 2)], extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "preferredCategoryWidth": {"expr": {"Literal": {"Value": "20D"}}}, "innerPadding": {"expr": {"Literal": {"Value": "15L"}}}, "fontSize": {"expr": {"Literal": {"Value": "11D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#B5B5B5"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "labels": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "color": {"solid": {"color": "#F5F1EC"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
                _visual("p3_city_cm", "clusteredBarChart", 761, 122, 503, 288, "City Night CM per Order (Worst to Best)", {
                    "Category": [_c("DimCity", "city")],
                    "Y": [_m("Night CM per Order (Fully Loaded)")],
                }, order_by=[(_m("Night CM per Order (Fully Loaded)"), 1)], extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "preferredCategoryWidth": {"expr": {"Literal": {"Value": "20D"}}}, "innerPadding": {"expr": {"Literal": {"Value": "15L"}}}, "fontSize": {"expr": {"Literal": {"Value": "11D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#B5B5B5"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "labels": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}, "color": {"solid": {"color": "#F5F1EC"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
                _visual("p3_city_tbl", "tableEx", 246, 422, 604, 282, "City Profitability & Store-Night Costs (₹L)", {
                    "Values": [
                        _c("DimCity", "city", "City"),
                        _m("Night Orders", "Orders"),
                        _m("Night Variable CM (₹L)", "Variable CM"),
                        _m("Fixed Store-Night Cost (₹L)", "Fixed Cost"),
                        _m("Night Operational CM (₹L)", "Loaded CM"),
                        _m("Night CM per Order (Fully Loaded)", "CM / Order"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "4D"}}}}}],
                }),
                _visual("p3_store_tbl", "tableEx", 862, 422, 402, 282, "Store Night Volume & Variable CM (Before Fixed Costs)", {
                    "Values": [
                        _c("DimStore", "store_id", "Store ID"),
                        _c("DimStore", "city", "City"),
                        _m("Night Orders", "Orders"),
                        _m("Night Variable CM", "Variable CM"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "3D"}}}}}],
                }),
            ],
        },
        {
            "name": "ProfitabilityUnitEconomics",
            "displayName": "4. Profitability & Unit Economics",
            "width": 1280, "height": 720,
            "visualContainers": [
                *_sidebar("p4", "Unit Economics", [
                    ("Day / Night", "DimTime", "day_part"),
                    ("City", "DimCity", "city"),
                    ("Store", "DimStore", "store_id"),
                ]),
                _visual("p4_kpi1", "card", 246, 16, 160, 94, "Net Revenue", {"Values": [_m("Net Revenue Since Launch")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "20D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "2D"}}}}}]}),
                _visual("p4_kpi2", "card", 418, 16, 160, 94, "Rider Cost", {"Values": [_m("Rider Cost Since Launch")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "20D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "2D"}}}}}]}),
                _visual("p4_kpi3", "card", 590, 16, 160, 94, "Packaging Cost", {"Values": [_m("Packaging Cost Since Launch")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "20D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "2D"}}}}}]}),
                _visual("p4_kpi4", "card", 762, 16, 160, 94, "Variable CM", {"Values": [_m("Variable CM Since Launch")]}, subtitle="Since Launch", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "20D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "2D"}}}}}]}),
                _visual("p4_kpi5", "card", 934, 16, 159, 94, "Fixed Night Cost", {"Values": [_m("Fixed Store-Night Cost")]}, subtitle="Night Store-Nights", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "20D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "2D"}}}}}]}),
                _visual("p4_kpi6", "card", 1105, 16, 159, 94, "Operational CM", {"Values": [_m("Operational CM (Since Launch)")]}, subtitle="Day + Night | 16W", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "20D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "2D"}}}}}]}),
                _visual("p4_bridge", "tableEx", 246, 122, 446, 176, "GMV-to-Net-Revenue Reconciliation (Since Launch, ₹M)", {
                    "Values": [
                        _c("DimTime", "Period", "Period"),
                        _m("GMV (₹M)", "GMV"),
                        _m("Refunds (₹M)", "Refunds"),
                        _m("Net GMV (₹M)", "Net GMV"),
                        _m("Net Revenue (₹M)", "Net Revenue"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10D"}}}}}],
                    "values": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "4D"}}}}}],
                }),
                _visual("p4_cost_bar", "clusteredBarChart", 704, 122, 560, 288, "Cost Breakdown (Since Launch, ₹M)", {
                    "Category": [_c("DimTime", "day_part")],
                    "Y": [_m("Rider Cost Since Launch", "Rider"), _m("Packaging Cost Since Launch", "Packaging"), _m("Fixed Store-Night Cost", "Fixed Store Cost")],
                }, subtitle="Operating Costs by Day and Night", extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "11D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#B5B5B5"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "legend": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "showTitle": {"expr": {"Literal": {"Value": "false"}}}, "position": {"expr": {"Literal": {"Value": "'Top'"}}}, "labelColor": {"solid": {"color": "#FFFFFF"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "labels": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "2D"}}}, "color": {"solid": {"color": "#F5F1EC"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
                _visual("p4_per_order", "tableEx", 246, 310, 446, 152, "Per-Order Economics (Since Launch)", {
                    "Values": [
                        _c("DimTime", "Period", "Period"),
                        _m("AOV", "AOV"),
                        _m("Net Revenue per Order", "Net Rev./Order"),
                        _m("Variable CM per Order", "Var. CM/Order"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "4D"}}}}}],
                }),
                _visual("p4_cost_donut", "donutChart", 246, 474, 446, 230, "Portfolio Operating Cost Composition (Since Launch)", {
                    "Category": [_c("CostComponentDim", "Cost Component")],
                    "Y": [_m("Operating Cost Component (Since Launch)")],
                }, subtitle="Rider, Packaging and Fixed Night Store Costs | Total ₹10.01M", extra_objects={
                    "legend": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "showTitle": {"expr": {"Literal": {"Value": "false"}}}, "position": {"expr": {"Literal": {"Value": "'Top'"}}}, "labelColor": {"solid": {"color": "#FFFFFF"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "labels": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelStyle": {"expr": {"Literal": {"Value": "'Data value, percent of total'"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "2D"}}}, "color": {"solid": {"color": "#F5F1EC"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "dataPoint": [
                        {"selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "CostComponentDim"}}, "Property": "Cost Component"}}, "Right": {"Literal": {"Value": "'Rider Cost'"}}}}}]}, "properties": {"fill": {"solid": {"color": "#F04455"}}}},
                        {"selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "CostComponentDim"}}, "Property": "Cost Component"}}, "Right": {"Literal": {"Value": "'Packaging Cost'"}}}}}]}, "properties": {"fill": {"solid": {"color": "#EFA5A8"}}}},
                        {"selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "CostComponentDim"}}, "Property": "Cost Component"}}, "Right": {"Literal": {"Value": "'Fixed Night Store Cost'"}}}}}]}, "properties": {"fill": {"solid": {"color": "#329E68"}}}},
                    ],
                }),
                _visual("p4_refund_roles", "tableEx", 704, 422, 560, 282, "Refund Attribution by City (All-Period: 10,005 | ₹33,74,553.45)", {
                    "Values": [
                        _c("DimCity", "city", "City"),
                        _m("Refund Transaction Count (FactRefunds)", "Refund Transactions"),
                        _m("Refund Amount (By Refund Date)", "Refund-Date Amount"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "11D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "5D"}}}}}],
                }),
            ],
        },
        {
            "name": "FreeDeliveryExperiment",
            "displayName": "5. Free Delivery Experiment",
            "width": 1280, "height": 720,
            "visualContainers": [
                *_sidebar("p5", "Free Delivery Experiment", [
                    ("Experiment Group", "DimExperimentGroup", "experiment_group"),
                    ("Experiment Week", "FactExperimentUserWeek", "week_number"),
                ]),
                _visual("p5_kpi1", "card", 246, 16, 194, 92, "Treatment Users", {"Values": [_m("Treatment Users")]}, subtitle="ITT Free Delivery", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "1D"}}}}}]}),
                _visual("p5_kpi2", "card", 452, 16, 194, 92, "Control Users", {"Values": [_m("Control Users")]}, subtitle="ITT Control", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "1D"}}}}}]}),
                _visual("p5_kpi3", "card", 658, 16, 194, 92, "Treatment Orders/User", {"Values": [_m("Treatment Night Orders per User")]}, subtitle="Post-Assignment", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}}}]}),
                _visual("p5_kpi4", "card", 864, 16, 194, 92, "Control Orders/User", {"Values": [_m("Control Night Orders per User")]}, subtitle="Post-Assignment", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}}}]}),
                _visual("p5_kpi5", "card", 1070, 16, 194, 92, "Relative Lift", {"Values": [_m("Stage 5 Primary Lift %")]}, subtitle="Stage 5 | p < 0.001", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}}}]}),
                _textbox("p5_note_demand", 246, 112, 503, 106, "DEMAND IMPACT — +14.85% Relative Lift\nITT N = 42,000 | ATE: +0.0966 night orders/user\n95% CI for ATE: [0.0671, 0.1265] | Demand p < 0.001", font_size="10.5pt", color="#F5F1EC", bg_color="#292929", bold=True),
                _textbox("p5_note_econ", 761, 112, 503, 106, "ECONOMIC IMPACT (Full Experiment Population)\nNight Var CM/User: -₹12.73 | Total Var CM/User: -₹7.7527 | Net Rev/User: -₹0.1078\nConclusion: Demand lift did not translate into positive incremental contribution.", font_size="10.5pt", color="#F5F1EC", bg_color="#292929", bold=True),
                _visual("p5_arm_tbl", "tableEx", 246, 224, 410, 214, "Treatment vs Control — ITT Comparison", {
                    "Values": [
                        _c("DimExperimentGroup", "Arm", "Arm"),
                        _m("Assigned Users", "Assigned Users"),
                        _m("Exp Post Night Orders", "Night Orders"),
                        _m("Orders/User", "Orders/User"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "4D"}}}}}],
                }),
                _visual("p5_wk_line", "lineChart", 668, 224, 596, 214, "Weekly Night Orders / User (W9–W16)", {
                    "Category": [_c("FactExperimentUserWeek", "week_label", "Week")],
                    "Series": [_c("DimExperimentGroup", "Arm", "Experiment Group")],
                    "Y": [_m("Weekly Night Orders per User")],
                }, subtitle="Night Orders per Assigned User by Week and Experiment Group", extra_objects={
                    "categoryAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "axisType": {"expr": {"Literal": {"Value": "'Categorical'"}}}, "preferredCategoryWidth": {"expr": {"Literal": {"Value": "15D"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}}}],
                    "valueAxis": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "labelColor": {"solid": {"color": "#B5B5B5"}}, "gridlineColor": {"solid": {"color": "#383838"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "legend": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "position": {"expr": {"Literal": {"Value": "'Top'"}}}, "labelColor": {"solid": {"color": "#F5F1EC"}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                }),
                _visual("p5_sec_tbl", "tableEx", 246, 446, 580, 258, "Stage 5 Secondary Results (Holm-Adjusted)", {
                    "Values": [
                        _c("Stage5SecondaryResults", "Metric Name", "Metric Name"),
                        _c("Stage5SecondaryResults", "Effect", "Effect"),
                        _c("Stage5SecondaryResults", "95% CI", "95% CI"),
                        _c("Stage5SecondaryResults", "Holm-Adjusted p", "Holm-Adjusted p"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "values": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "3D"}}}}}],
                }),
                _visual("p5_econ_tbl", "tableEx", 838, 446, 426, 258, "Stage 5 Incremental Economic Impact (ITT)", {
                    "Values": [
                        _c("Stage5EconomicResults", "Metric", "Metric"),
                        _c("Stage5EconomicResults", "Impact/User", "Impact/User"),
                        _c("Stage5EconomicResults", "Estimated Total Impact", "Estimated Total Impact"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10.5D"}}}}}],
                    "values": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10D"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "3D"}}}}}],
                }),
            ],
        },
        {
            "name": "DataQualityAndMethodology",
            "displayName": "6. Data Quality & Methodology",
            "width": 1280, "height": 720,
            "visualContainers": [
                *_sidebar("p6", "Quality & Methodology", [
                    ("City", "DimCity", "city"),
                ]),
                _visual("p6_kpi1", "card", 246, 16, 194, 94, "Source Tables", {"Values": [_m("Total Source Tables")]}, subtitle="Gold & Prep Layers", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p6_kpi2", "card", 452, 16, 194, 94, "Delivered Orders", {"Values": [_m("Delivered Orders")]}, subtitle="All-Period | 16 Weeks", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p6_kpi3", "card", 658, 16, 194, 94, "Refund Transactions", {"Values": [_m("Refund Transaction Count (FactRefunds)")]}, subtitle="Linked Refunds | All-Period", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "1D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p6_kpi4", "card", 864, 16, 194, 94, "Duplicates Removed", {"Values": [_m("Duplicate Order Records Removed")]}, subtitle="Silver Deduplication", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _visual("p6_kpi5", "card", 1070, 16, 194, 94, "Tests Passed", {"Values": [_m("Automated Tests Passed")]}, subtitle="Latest Pytest Run", extra_objects={"labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "23D"}}}, "labelDisplayUnits": {"expr": {"Literal": {"Value": "0D"}}}, "labelPrecision": {"expr": {"Literal": {"Value": "0D"}}}}}]}),
                _textbox("p6_pop_box", 246, 120, 331, 136, "Population Reconciliation\nAll-Period Delivered Orders: 316,981 (100.0%)\nPre-Launch (< 28 Sep 2026): 143,255 (45.2%)\nSince Launch (≥ 28 Sep 2026): 173,726 (54.8%)", font_size="10pt", color="#F5F1EC", bg_color="#292929", bold=False),
                _textbox("p6_proc_box", 589, 120, 332, 136, "Data Processing Reconciliation\nBronze: 340,249 − Duplicates: 3,702 = Retained: 336,547\nSilver Base: 326,542 + Refunds: 10,005 (₹33,74,553.45)\nGrain: Processing records & linked refunds, not unique delivered orders.", font_size="10pt", color="#F5F1EC", bg_color="#292929", bold=False),
                _textbox("p6_exp_box", 933, 120, 331, 136, "Experiment Population Integrity (Full ITT)\nITT Users: 42,000 | Zero Delivered: 4,420\nNo Delivered or Cancelled Orders: 4,272 | Cancelled-Only: 148\n148 users had cancelled-only activity (4,420 − 4,272 = 148).", font_size="10pt", color="#F5F1EC", bg_color="#292929", bold=False),
                _visual("p6_fact_tbl", "tableEx", 246, 268, 604, 352, "Fact & Population Reconciliation", {
                    "Values": [
                        _c("DimCity", "city", "City"),
                        _m("Delivered Orders", "All-Period"),
                        _m("Pre-Launch Delivered Orders", "Pre-Launch"),
                        _m("Delivered Orders Since Launch", "Since Launch"),
                    ],
                }, extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10D"}}}}}],
                    "total": [{"properties": {"totals": {"expr": {"Literal": {"Value": "true"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "3D"}}}}}],
                    "columnWidth": [
                        {"selector": {"metadata": "DimCity.city"}, "properties": {"value": {"expr": {"Literal": {"Value": "95D"}}}}},
                        {"selector": {"metadata": "_Measures.Delivered Orders"}, "properties": {"value": {"expr": {"Literal": {"Value": "105D"}}}}},
                        {"selector": {"metadata": "_Measures.Pre-Launch Delivered Orders"}, "properties": {"value": {"expr": {"Literal": {"Value": "120D"}}}}},
                        {"selector": {"metadata": "_Measures.Delivered Orders Since Launch"}, "properties": {"value": {"expr": {"Literal": {"Value": "125D"}}}}},
                    ],
                }, column_properties={
                    "DimCity.city": {"displayName": "City"},
                    "_Measures.Delivered Orders": {"displayName": "All-Period"},
                    "_Measures.Pre-Launch Delivered Orders": {"displayName": "Pre-Launch"},
                    "_Measures.Delivered Orders Since Launch": {"displayName": "Since Launch"},
                }),
                _visual("p6_wk_tbl", "tableEx", 862, 268, 402, 352, "Stage 5 Weekly Reference (W9–W16 | Full ITT Population)", {
                    "Values": [
                        _c("Stage5WeeklyResults", "week_label", "Week"),
                        _m("Weekly Free Delivery Orders/User", "Free Delivery"),
                        _m("Weekly Control Orders/User", "Control"),
                    ],
                }, order_by=[(_c("Stage5WeeklyResults", "week_label"), 1)], extra_objects={
                    "columnHeaders": [{"properties": {"wordWrap": {"expr": {"Literal": {"Value": "true"}}}, "fontSize": {"expr": {"Literal": {"Value": "10D"}}}}}],
                    "values": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "10D"}}}}}],
                    "total": [{"properties": {"totals": {"expr": {"Literal": {"Value": "false"}}}}}],
                    "grid": [{"properties": {"rowPadding": {"expr": {"Literal": {"Value": "3D"}}}}}],
                    "columnWidth": [
                        {"selector": {"metadata": "Stage5WeeklyResults.week_label"}, "properties": {"value": {"expr": {"Literal": {"Value": "75D"}}}}},
                        {"selector": {"metadata": "_Measures.Weekly Free Delivery Orders/User"}, "properties": {"value": {"expr": {"Literal": {"Value": "145D"}}}}},
                        {"selector": {"metadata": "_Measures.Weekly Control Orders/User"}, "properties": {"value": {"expr": {"Literal": {"Value": "125D"}}}}},
                    ],
                }, column_properties={
                    "Stage5WeeklyResults.week_label": {"displayName": "Week"},
                    "_Measures.Weekly Free Delivery Orders/User": {"displayName": "Free Delivery"},
                    "_Measures.Weekly Control Orders/User": {"displayName": "Control"},
                }),
                _textbox("p6_footer", 246, 632, 1018, 76, "Reporting Population: Pre-Launch before 28 September 2026 | Since Launch on or after 28 September 2026.\nExperiment Methodology: Night Orders/User = Post-Assignment Night Delivered Orders / Assigned ITT Users, including zero-order users. Stage 5 reference is independent of City slicer selection.", font_size="9.5pt", color="#A5A5A5", bg_color="#292929", bold=False),
            ],
        },
    ]

    _normalize_pages_to_1280x720(pages)

    return {
        "config": json.dumps({
            "version": "5.59",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU10", "version": "5.59", "type": 2},
                "customTheme": {"name": "ZipptoTheme.json", "version": "5.59", "type": 1},
            },
        }),
        "layoutOptimization": 0,
        "resourcePackages": [{
            "resourcePackage": {
                "name": "RegisteredResources",
                "type": 1,
                "items": [{"name": "ZipptoTheme.json", "path": "ZipptoTheme.json", "type": 202}],
            }
        }],
        "sections": pages,
    }


def _build_purple_theme() -> Dict[str, Any]:
    return {
        "name": "Zippto Night Owl Dark Executive",
        "dataColors": ["#F04455", "#EFA5A8", "#2E9E5B", "#D97706", "#8B949E", "#C084FC", "#38BDF8", "#A5A5A5"],
        "background": "#171717",
        "foreground": "#F5F1EC",
        "tableAccent": "#F04455",
        "good": "#2E9E5B",
        "neutral": "#D97706",
        "bad": "#F04455",
        "maximum": "#2E9E5B",
        "center": "#EFA5A8",
        "minimum": "#F04455",
        "visualStyles": {
            "*": {
                "*": {
                    "title": [{"show": True, "fontFace": "Segoe UI", "fontSize": 14, "fontColor": {"solid": {"color": "#F5F1EC"}}}],
                    "subTitle": [{"show": True, "fontFace": "Segoe UI", "fontSize": 10.5, "fontColor": {"solid": {"color": "#A5A5A5"}}}],
                    "background": [{"show": True, "color": {"solid": {"color": "#292929"}}, "transparency": 0}],
                    "border": [{"show": True, "color": {"solid": {"color": "#383838"}}, "radius": 8}],
                    "dropShadow": [{"show": False}],
                }
            },
            "card": {
                "*": {
                    "labels": [{"color": {"solid": {"color": "#F5F1EC"}}, "fontFace": "Segoe UI Semibold", "fontSize": 25}],
                    "categoryLabels": [{"show": False}],
                }
            },
            "slicer": {
                "*": {
                    "header": [{"fontColor": {"solid": {"color": "#EFA5A8"}}, "fontFace": "Segoe UI Semibold", "fontSize": 11.5}],
                    "items": [{"fontColor": {"solid": {"color": "#F5F1EC"}}, "background": {"solid": {"color": "#202020"}}, "textSize": 11}],
                }
            },
            "tableEx": {
                "*": {
                    "columnHeaders": [{"fontColor": {"solid": {"color": "#EFA5A8"}}, "backColor": {"solid": {"color": "#202020"}}, "fontFace": "Segoe UI Semibold", "fontSize": 11}],
                    "values": [{"fontColor": {"solid": {"color": "#F5F1EC"}}, "backColorPrimary": {"solid": {"color": "#292929"}}, "backColorSecondary": {"solid": {"color": "#242424"}}, "fontFace": "Segoe UI", "fontSize": 11}],
                    "total": [{"fontColor": {"solid": {"color": "#F5F1EC"}}, "backColor": {"solid": {"color": "#202020"}}, "fontFace": "Segoe UI Semibold"}],
                    "grid": [{"gridVertical": False, "gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": "#383838"}}}],
                }
            },
            "page": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#171717"}}, "transparency": 0}],
                    "outspace": [{"color": {"solid": {"color": "#171717"}}}],
                }
            },
        },
    }


def build_pbip_project(project_root: Path = DEFAULT_ROOT) -> Path:
    project_root = Path(project_root)
    gold_dir = project_root / "data" / "gold"
    prep_dir = project_root / "data" / "powerbi_prep"
    pbip_root = project_root / "powerbi" / "Zippto_Night_Owl"
    sm_dir = pbip_root / "Zippto_Night_Owl.SemanticModel"
    def_dir = sm_dir / "definition"
    tbl_dir = def_dir / "tables"
    rep_dir = pbip_root / "Zippto_Night_Owl.Report"
    res_dir = rep_dir / "StaticResources" / "RegisteredResources"

    for d in (tbl_dir, res_dir):
        d.mkdir(parents=True, exist_ok=True)

    (pbip_root / "Zippto_Night_Owl.pbip").write_text(
        json.dumps({"version": "1.0", "artifacts": [{"report": {"path": "Zippto_Night_Owl.Report"}}], "settings": {"enableAutoRecovery": True}}, indent=2),
        encoding="utf-8",
    )
    (sm_dir / "definition.pbism").write_text(json.dumps({"version": "4.0", "settings": {}}, indent=2), encoding="utf-8")
    (rep_dir / "definition.pbir").write_text(
        json.dumps({"version": "4.0", "datasetReference": {"byPath": {"path": "../Zippto_Night_Owl.SemanticModel"}}}, indent=2),
        encoding="utf-8",
    )
    (def_dir / "database.tmdl").write_text("database Zippto_Night_Owl\n\tcompatibilityLevel: 1567\n", encoding="utf-8")

    table_sources: List[Tuple[str, Path, str, str]] = [
        ("DimDate", gold_dir / "dimensions" / "DimDate.parquet", "GoldRootDir", r"dimensions\DimDate.parquet"),
        ("DimTime", gold_dir / "dimensions" / "DimTime.parquet", "GoldRootDir", r"dimensions\DimTime.parquet"),
        ("DimCity", gold_dir / "dimensions" / "DimCity.parquet", "GoldRootDir", r"dimensions\DimCity.parquet"),
        ("DimCustomer", gold_dir / "dimensions" / "DimCustomer.parquet", "GoldRootDir", r"dimensions\DimCustomer.parquet"),
        ("DimStore", gold_dir / "dimensions" / "DimStore.parquet", "GoldRootDir", r"dimensions\DimStore.parquet"),
        ("DimRider", gold_dir / "dimensions" / "DimRider.parquet", "GoldRootDir", r"dimensions\DimRider.parquet"),
        ("DimExperimentGroup", gold_dir / "dimensions" / "DimExperimentGroup.parquet", "GoldRootDir", r"dimensions\DimExperimentGroup.parquet"),
        ("FactOrders", gold_dir / "facts" / "FactOrders.parquet", "GoldRootDir", r"facts\FactOrders.parquet"),
        ("FactRefunds", gold_dir / "facts" / "FactRefunds.parquet", "GoldRootDir", r"facts\FactRefunds.parquet"),
        ("FactCancelledOrders", gold_dir / "facts" / "FactCancelledOrders.parquet", "GoldRootDir", r"facts\FactCancelledOrders.parquet"),
        ("FactStoreNightCosts", gold_dir / "facts" / "FactStoreNightCosts.parquet", "GoldRootDir", r"facts\FactStoreNightCosts.parquet"),
        ("FactExperimentUsers", prep_dir / "FactExperimentUsers.parquet", "PrepRootDir", "FactExperimentUsers.parquet"),
        ("FactExperimentUserWeek", prep_dir / "FactExperimentUserWeek.parquet", "PrepRootDir", "FactExperimentUserWeek.parquet"),
        ("Stage5PrimaryResult", prep_dir / "Stage5PrimaryResult.parquet", "PrepRootDir", "Stage5PrimaryResult.parquet"),
        ("Stage5SecondaryResults", prep_dir / "Stage5SecondaryResults.parquet", "PrepRootDir", "Stage5SecondaryResults.parquet"),
        ("Stage5EconomicResults", prep_dir / "Stage5EconomicResults.parquet", "PrepRootDir", "Stage5EconomicResults.parquet"),
        ("Stage5WeeklyResults", prep_dir / "Stage5WeeklyResults.parquet", "PrepRootDir", "Stage5WeeklyResults.parquet"),
    ]

    all_table_names = [t[0] for t in table_sources] + ["CostComponentDim", "_Measures"]
    (def_dir / "model.tmdl").write_text(
        "\n".join([
            "model Model",
            "\tculture: en-IN",
            "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
            "\tsourceQueryCulture: en-IN",
            "\tdataAccessOptions",
            "\t\tlegacyRedirects",
            "\t\treturnErrorValuesAsNull",
            "",
            *[f"ref table {t}" for t in all_table_names],
            "",
            "ref cultureInfo en-IN",
            "",
        ]),
        encoding="utf-8",
    )

    (def_dir / "expressions.tmdl").write_text(
        "\n".join([
            f'expression GoldRootDir = "{str(gold_dir)}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
            f"\tlineageTag: {_det_guid('param.GoldRootDir')}",
            "",
            f'expression PrepRootDir = "{str(prep_dir)}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
            f"\tlineageTag: {_det_guid('param.PrepRootDir')}",
            "",
        ]),
        encoding="utf-8",
    )
    (def_dir / "relationships.tmdl").write_text(_build_relationships_tmdl(), encoding="utf-8")

    for tname, pq_path, param, rel_path in table_sources:
        df = pd.read_parquet(pq_path)
        (tbl_dir / f"{tname}.tmdl").write_text(_build_table_tmdl(tname, df, param, rel_path), encoding="utf-8")

    (tbl_dir / "_Measures.tmdl").write_text(_build_measures_tmdl(), encoding="utf-8")
    (tbl_dir / "CostComponentDim.tmdl").write_text(
        "\n".join([
            "table CostComponentDim",
            f"\tlineageTag: {_det_guid('table.CostComponentDim')}",
            "",
            "\tcolumn 'Cost Component'",
            "\t\tdataType: string",
            "\t\tsortByColumn: SortOrder",
            f"\t\tlineageTag: {_det_guid('col.CostComponentDim.CostComponent')}",
            "\t\tsummarizeBy: none",
            "\t\tsourceColumn: [Cost Component]",
            "",
            "\tcolumn SortOrder",
            "\t\tdataType: int64",
            "\t\tisHidden",
            f"\t\tlineageTag: {_det_guid('col.CostComponentDim.SortOrder')}",
            "\t\tsummarizeBy: sum",
            "\t\tsourceColumn: [SortOrder]",
            "",
            "\tpartition 'CostComponentDim' = calculated",
            "\t\tmode: import",
            '\t\tsource = DATATABLE("Cost Component", STRING, "SortOrder", INTEGER, { {"Rider Cost", 1}, {"Packaging Cost", 2}, {"Fixed Night Store Cost", 3} })',
            "",
        ]),
        encoding="utf-8",
    )

    (res_dir / "ZipptoTheme.json").write_text(json.dumps(_build_purple_theme(), indent=2), encoding="utf-8")
    report_payload = _build_report_json()

    # Sync Enhanced PBIR page.json & visual.json positions if definition/pages exists;
    # otherwise write PBIR-Legacy report.json (never both, as Power BI Desktop rejects mixed PBIR).
    pbir_pages_dir = rep_dir / "definition" / "pages"
    if (pbir_pages_dir / "pages.json").is_file():
        (rep_dir / "report.json").unlink(missing_ok=True)
        for page in report_payload["sections"]:
            pdir = pbir_pages_dir / page["name"]
            pjson_path = pdir / "page.json"
            if pjson_path.is_file():
                pobj = json.loads(pjson_path.read_text(encoding="utf-8"))
                pobj["displayOption"] = "FitToPage"
                pobj["width"] = int(page["width"])
                pobj["height"] = int(page["height"])
                pjson_path.write_text(json.dumps(pobj, indent=2), encoding="utf-8")
            vc_by_id = {
                json.loads(vc["config"])["name"]: (vc, json.loads(vc["config"])["singleVisual"])
                for vc in page.get("visualContainers", [])
            }
            for vf in (pdir / "visuals").glob("*/visual.json"):
                vobj = json.loads(vf.read_text(encoding="utf-8"))
                vid = vobj.get("name")
                if vid in vc_by_id:
                    vc, sv = vc_by_id[vid]
                    vobj["position"]["x"] = vc["x"]
                    vobj["position"]["y"] = vc["y"]
                    vobj["position"]["width"] = vc["width"]
                    vobj["position"]["height"] = vc["height"]
                    if "visual" in vobj:
                        if sv.get("objects"):
                            vobj["visual"]["objects"] = sv["objects"]
                        if sv.get("vcObjects"):
                            vobj["visual"].setdefault("visualContainerObjects", {}).update(sv["vcObjects"])
                    vf.write_text(json.dumps(vobj, indent=2), encoding="utf-8")
    else:
        (rep_dir / "report.json").write_text(json.dumps(report_payload, indent=2), encoding="utf-8")

    (pbip_root / "README.md").write_text(
        "\n".join([
            "# Zippto Night Owl — Power BI Project (PBIP / TMDL / PBIR-Legacy)",
            "",
            "## Opening & Refreshing in Power BI Desktop",
            "1. Launch Power BI Desktop (`2.159.883.0` x64 or later).",
            "2. Select **File -> Open -> Browse this device** and open `E:\\Accio\\powerbi\\Zippto_Night_Owl\\Zippto_Night_Owl.pbip`.",
            "3. Click **Refresh** on the Home ribbon to load all 17 Parquet tables natively from `data/gold/` and `data/powerbi_prep/`.",
            "4. Visually inspect all 6 pages (Purple Executive Theme, `prototypeQuery`-bound visuals) and save/publish as `.pbix`.",
        ]) + "\n",
        encoding="utf-8",
    )
    return pbip_root


if __name__ == "__main__":
    print("Regenerated PBIP project at:", build_pbip_project())
