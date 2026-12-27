"""
Main CLI runner for the Independent Silver Forensic Data Audit.

Usage:
    python -m src.audits.silver_forensic_audit --root E:\\Accio
"""

import argparse
from pathlib import Path
import sys
from typing import Any, Dict, List

from src.audits import AuditCheck
from src.audits.city_checks import audit_cities
from src.audits.duplicate_checks import audit_duplicates
from src.audits.experiment_checks import audit_experiment_readiness
from src.audits.financial_checks import audit_financials
from src.audits.integrity_checks import audit_integrity
from src.audits.inventory import build_inventory, snapshot_input_hashes
from src.audits.lineage_checks import verify_lineage
from src.audits.profiling import profile_silver_tables
from src.audits.reconciliation import build_row_reconciliation
from src.audits.refund_checks import audit_refunds
from src.audits.report_generator import generate_all_reports
from src.audits.timestamp_checks import audit_timestamps


def run_forensic_audit(
    project_root: Path,
    out_dir: Path | None = None,
) -> Dict[str, Any]:
    """Execute the full independent read-only Silver forensic audit."""
    project_root = Path(project_root)
    audit_out = Path(out_dir) if out_dir is not None else project_root / "outputs" / "silver_deep_audit"

    before_hashes = snapshot_input_hashes(project_root)

    inventory_rows, bronze_dfs, silver_dfs, quarantine_dfs, inv_checks = build_inventory(project_root)
    all_checks: List[AuditCheck] = list(inv_checks)

    if any(c.status == "FAIL" for c in inv_checks):
        after_hashes = snapshot_input_hashes(project_root)
        hash_rows = [
            {
                "file": k,
                "sha256_before": before_hashes.get(k),
                "sha256_after": after_hashes.get(k),
                "unchanged": before_hashes.get(k) == after_hashes.get(k),
            }
            for k in sorted(set(before_hashes) | set(after_hashes))
        ]
        return {
            "verdict": "NOT READY FOR GOLD",
            "exit_code": 1,
            "checks": [c.to_dict() for c in all_checks],
            "hash_rows": hash_rows,
        }

    profiling_rows, prof_checks = profile_silver_tables(silver_dfs)
    all_checks.extend(prof_checks)

    lineage_summary, lin_checks = verify_lineage(bronze_dfs, silver_dfs)
    all_checks.extend(lin_checks)

    dedup_audit_path = project_root / "data" / "silver" / "audit" / "deduplication_audit.csv"
    dup_summary, dup_checks = audit_duplicates(
        bronze_dfs["orders"],
        silver_dfs["orders"],
        silver_dfs["refunds"],
        quarantine_dfs["conflicting_order_ids"],
        dedup_audit_path=dedup_audit_path,
    )
    all_checks.extend(dup_checks)

    ts_summary, ts_checks = audit_timestamps(
        bronze_dfs["orders"],
        silver_dfs["orders"],
        silver_dfs["refunds"],
        silver_dfs["experiment_assignment"],
        silver_dfs["customers"],
    )
    all_checks.extend(ts_checks)

    city_summary, city_checks = audit_cities(silver_dfs)
    all_checks.extend(city_checks)

    refund_summary, ref_checks = audit_refunds(
        bronze_dfs["orders"],
        silver_dfs["orders"],
        silver_dfs["refunds"],
        quarantine_dfs["referential_integrity_exceptions"],
    )
    all_checks.extend(ref_checks)

    integrity_summary, int_checks = audit_integrity(silver_dfs, quarantine_dfs)
    all_checks.extend(int_checks)

    financial_summary, fin_checks = audit_financials(bronze_dfs, silver_dfs)
    all_checks.extend(fin_checks)

    experiment_summary, exp_checks = audit_experiment_readiness(silver_dfs)
    all_checks.extend(exp_checks)

    recon_df, recon_summary, rec_checks = build_row_reconciliation(
        bronze_dfs["orders"],
        silver_dfs["orders"],
        silver_dfs["refunds"],
        quarantine_dfs,
        dedup_audit_path=dedup_audit_path,
    )
    all_checks.extend(rec_checks)

    after_hashes = snapshot_input_hashes(project_root)
    hash_rows = [
        {
            "file": k,
            "sha256_before": before_hashes.get(k),
            "sha256_after": after_hashes.get(k),
            "unchanged": before_hashes.get(k) == after_hashes.get(k),
        }
        for k in sorted(set(before_hashes) | set(after_hashes))
    ]
    hash_mismatches = sum(1 for r in hash_rows if not r["unchanged"])
    all_checks.append(
        AuditCheck(
            check_id="IMM-001",
            category="Immutability",
            description="All Bronze and Silver input files remained byte-for-byte unchanged during the audit",
            severity="CRITICAL",
            status="PASS" if hash_mismatches == 0 else "FAIL",
            actual_value=f"{len(hash_rows) - hash_mismatches}/{len(hash_rows)} unchanged",
            expected_condition="0 SHA-256 changes before vs after audit",
            discrepancy_count=hash_mismatches,
            evidence="14_SHA256_BEFORE_AFTER.csv",
            recommended_action="None" if hash_mismatches == 0 else "Investigate unexpected file modification during audit",
        )
    )

    has_crit_fail = any(c.status == "FAIL" and c.severity in ("CRITICAL", "HIGH") for c in all_checks)
    has_warnings_or_minor = any(c.status in ("WARNING", "FAIL") for c in all_checks)

    if has_crit_fail:
        verdict = "NOT READY FOR GOLD"
        exit_code = 1
    elif has_warnings_or_minor:
        verdict = "READY FOR GOLD WITH CONDITIONS"
        exit_code = 0
    else:
        verdict = "READY FOR GOLD"
        exit_code = 0

    generate_all_reports(
        out_dir=audit_out,
        verdict=verdict,
        checks=all_checks,
        inventory_rows=inventory_rows,
        profiling_rows=profiling_rows,
        lineage_summary=lineage_summary,
        dup_summary=dup_summary,
        ts_summary=ts_summary,
        city_summary=city_summary,
        refund_summary=refund_summary,
        integrity_summary=integrity_summary,
        financial_summary=financial_summary,
        experiment_summary=experiment_summary,
        recon_df=recon_df,
        recon_summary=recon_summary,
        hash_rows=hash_rows,
    )

    return {
        "verdict": verdict,
        "exit_code": exit_code,
        "checks": [c.to_dict() for c in all_checks],
        "out_dir": str(audit_out),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Zippto Night Owl — Independent Silver Forensic Audit")
    parser.add_argument("--root", type=Path, default=Path(r"e:\Accio"))
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()
    res = run_forensic_audit(project_root=args.root, out_dir=args.out_dir)
    print(f"Audit Verdict: {res['verdict']} | Reports: {res.get('out_dir')}")
    return int(res["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
