"""
Row-level terminal classification & Bronze-to-Silver reconciliation audit.
"""

from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd

from src.audits import AuditCheck


def build_row_reconciliation(
    bronze_orders: pd.DataFrame,
    silver_orders: pd.DataFrame,
    silver_refunds: pd.DataFrame,
    quarantine_dfs: Dict[str, pd.DataFrame],
    dedup_audit_path: Path | None = None,
) -> Tuple[pd.DataFrame, Dict[str, Any], List[AuditCheck]]:
    """
    Build a terminal classification for every Bronze orders row (0..N-1).

    Verifies that every original row is classified exactly once with zero
    unclassified rows and zero overlapping classifications.
    """
    n_bronze = int(len(bronze_orders))
    row_class: Dict[int, str] = {}
    overlaps: List[int] = []

    def _assign(row_nums: pd.Series, label: str) -> None:
        for rn in row_nums.astype(int).tolist():
            if rn in row_class:
                overlaps.append(rn)
            else:
                row_class[rn] = label

    _assign(silver_orders["_bronze_row_number"], "RETAINED_SILVER_BASE_ORDER")
    _assign(silver_refunds["_bronze_row_number"], "RETAINED_SILVER_REFUND")

    for qname, label in [
        ("conflicting_order_ids", "QUARANTINED_CONFLICTING_ORDER_ID"),
        ("invalid_timestamps", "QUARANTINED_INVALID_TIMESTAMP"),
        ("unknown_city_values", "QUARANTINED_UNKNOWN_CITY"),
        ("referential_integrity_exceptions", "QUARANTINED_REFERENTIAL_INTEGRITY"),
    ]:
        qdf = quarantine_dfs.get(qname)
        if qdf is not None and not qdf.empty and "_bronze_row_number" in qdf.columns:
            if qname == "unknown_city_values" and "_source_table" in qdf.columns:
                qdf = qdf[qdf["_source_table"] == "orders"]
            if not qdf.empty:
                _assign(qdf["_bronze_row_number"], label)

    if dedup_audit_path is not None and dedup_audit_path.is_file():
        da = pd.read_csv(dedup_audit_path)
        if not da.empty:
            sa = da[da["stage"] == "STAGE_A_EXACT_DUPLICATE"]
            sb = da[da["stage"] == "STAGE_B_NORMALIZED_EQUIVALENT"]
            if not sa.empty:
                _assign(sa["bronze_row_number"], "REMOVED_EXACT_DUPLICATE")
            if not sb.empty:
                _assign(sb["bronze_row_number"], "REMOVED_NORMALIZED_DUPLICATE")

    unclassified = n_bronze - len(row_class)
    overlap_count = len(overlaps)

    counts_by_class: Dict[str, int] = {}
    for lbl in row_class.values():
        counts_by_class[lbl] = counts_by_class.get(lbl, 0) + 1

    recon_rows = [
        {"classification": k, "row_count": v, "pct_of_bronze": round(v / n_bronze * 100.0, 4) if n_bronze else 0.0}
        for k, v in sorted(counts_by_class.items())
    ]
    recon_df = pd.DataFrame(recon_rows)

    checks = [
        AuditCheck(
            check_id="REC-001",
            category="Reconciliation",
            description="Every Bronze orders row has exactly one terminal classification (0 unclassified, 0 overlaps)",
            severity="CRITICAL",
            status="PASS" if (unclassified == 0 and overlap_count == 0) else "FAIL",
            actual_value=f"classified={len(row_class)}/{n_bronze}, unclassified={unclassified}, overlaps={overlap_count}",
            expected_condition="unclassified=0 and overlaps=0",
            discrepancy_count=unclassified + overlap_count,
            evidence="11_ROW_RECONCILIATION.csv",
            recommended_action="None" if (unclassified == 0 and overlap_count == 0) else "Resolve unclassified or overlapping Bronze rows",
        )
    ]

    summary = {
        "bronze_orders_total": n_bronze,
        "classified_total": len(row_class),
        "unclassified_count": unclassified,
        "overlap_count": overlap_count,
        "counts_by_classification": counts_by_class,
    }
    return recon_df, summary, checks
