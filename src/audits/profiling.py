"""
Independent column-level profiling across all Silver tables.
"""

from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd

from src.audits import AuditCheck


def profile_silver_tables(
    silver_dfs: Dict[str, pd.DataFrame],
) -> Tuple[List[Dict[str, Any]], List[AuditCheck]]:
    """Compute column-level statistics and inspect nullable/numerical/categorical fields."""
    rows: List[Dict[str, Any]] = []
    checks: List[AuditCheck] = []

    non_finite_issues: List[str] = []

    for table_name, df in silver_dfs.items():
        total_rows = int(len(df))
        for col in df.columns:
            s = df[col]
            null_count = int(s.isna().sum())
            non_null_count = total_rows - null_count
            null_pct = round((null_count / total_rows * 100.0), 4) if total_rows > 0 else 0.0
            distinct_count = int(s.nunique(dropna=True))

            empty_str = 0
            ws_only = 0
            if pd.api.types.is_string_dtype(s) or s.dtype == object:
                nn = s.dropna().astype(str)
                empty_str = int((nn == "").sum())
                ws_only = int(((nn.str.strip() == "") & (nn != "")).sum())

            min_val: Any = None
            max_val: Any = None
            mean_val: Any = None
            median_val: Any = None
            std_val: Any = None
            q25_val: Any = None
            q75_val: Any = None
            neg_count = 0
            zero_count = 0
            inf_count = 0
            top_values = ""

            if pd.api.types.is_bool_dtype(s):
                vc = s.value_counts(dropna=False).to_dict()
                top_values = "; ".join(f"{k}:{v}" for k, v in vc.items())
            elif pd.api.types.is_numeric_dtype(s):
                nn_num = s.dropna()
                if not nn_num.empty:
                    inf_count = int(np.isinf(nn_num).sum())
                    if inf_count > 0:
                        non_finite_issues.append(f"{table_name}.{col}: {inf_count} inf")
                    min_val = float(nn_num.min())
                    max_val = float(nn_num.max())
                    mean_val = round(float(nn_num.mean()), 4)
                    median_val = round(float(nn_num.median()), 4)
                    std_val = round(float(nn_num.std()), 4) if len(nn_num) > 1 else 0.0
                    q25_val = round(float(nn_num.quantile(0.25)), 4)
                    q75_val = round(float(nn_num.quantile(0.75)), 4)
                    neg_count = int((nn_num < 0).sum())
                    zero_count = int((nn_num == 0).sum())
            elif pd.api.types.is_datetime64_any_dtype(s):
                nn_dt = s.dropna()
                if not nn_dt.empty:
                    min_val = str(nn_dt.min())
                    max_val = str(nn_dt.max())
            else:
                nn_obj = s.dropna()
                if not nn_obj.empty:
                    vc = nn_obj.astype(str).value_counts().head(5).to_dict()
                    top_values = "; ".join(f"{k}:{v}" for k, v in vc.items())
                    try:
                        min_val = str(nn_obj.min())
                        max_val = str(nn_obj.max())
                    except TypeError:
                        pass

            rows.append(
                {
                    "table": table_name,
                    "column": str(col),
                    "dtype": str(s.dtype),
                    "total_rows": total_rows,
                    "non_null": non_null_count,
                    "nulls": null_count,
                    "null_pct": null_pct,
                    "empty_strings": empty_str,
                    "whitespace_only": ws_only,
                    "distinct_count": distinct_count,
                    "min": min_val,
                    "max": max_val,
                    "mean": mean_val,
                    "median": median_val,
                    "std": std_val,
                    "q25": q25_val,
                    "q75": q75_val,
                    "negative_count": neg_count,
                    "zero_count": zero_count,
                    "inf_count": inf_count,
                    "top_values": top_values,
                }
            )

    checks.append(
        AuditCheck(
            check_id="PROF-001",
            category="Profiling",
            description="No infinite (Inf/-Inf) values in any Silver numeric column",
            severity="HIGH",
            status="PASS" if not non_finite_issues else "FAIL",
            actual_value=f"{len(non_finite_issues)} columns with Inf" if non_finite_issues else "0 Inf values",
            expected_condition="0 infinite values across all numeric columns",
            discrepancy_count=len(non_finite_issues),
            evidence=", ".join(non_finite_issues) if non_finite_issues else "All Silver numeric columns",
            recommended_action="None" if not non_finite_issues else "Investigate and fix non-finite numeric values",
        )
    )

    # Specific nullable checks on orders.delivered_minutes by status
    if "orders" in silver_dfs:
        ord_df = silver_dfs["orders"]
        deliv_null_delivered = int(((ord_df["status"] == "DELIVERED") & ord_df["delivered_minutes"].isna()).sum())
        deliv_nonnull_cancelled = int(((ord_df["status"] == "CANCELLED") & ord_df["delivered_minutes"].notna()).sum())
        checks.append(
            AuditCheck(
                check_id="PROF-002",
                category="Profiling",
                description="DELIVERED base orders have non-null delivered_minutes; CANCELLED orders have null delivered_minutes",
                severity="MEDIUM",
                status="PASS" if (deliv_null_delivered == 0 and deliv_nonnull_cancelled == 0) else "WARNING",
                actual_value=f"delivered_null={deliv_null_delivered}, cancelled_nonnull={deliv_nonnull_cancelled}",
                expected_condition="delivered_null=0 and cancelled_nonnull=0",
                discrepancy_count=deliv_null_delivered + deliv_nonnull_cancelled,
                evidence="silver.orders[status, delivered_minutes]",
                recommended_action="None" if (deliv_null_delivered + deliv_nonnull_cancelled == 0) else "Review SLA duration nulls/non-nulls by status",
            )
        )

    return rows, checks
