"""Bank-Tax Evidence Reconciliation with a separate supplemental appendix."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from ...common.config import SAMPLE_OUTPUT_DIR, SYNTHETIC_DATA_DIR, load_rules
from ...common.io import write_csv_rows, write_json
from ...common.schema import validate_csv
from ...reporting.html import write_bank_tax_evidence_report
from .baseline import reconcile_baseline, reconcile_periods
from .supplemental import assemble_supplemental_review


def run_bank_tax_evidence_reconciliation(
    data_dir: Path = SYNTHETIC_DATA_DIR,
    output_dir: Path = SAMPLE_OUTPUT_DIR / "bank_tax_evidence_reconciliation",
) -> dict[str, object]:
    """Run baseline reconciliation and the non-replacing supplemental review stage."""
    rules = load_rules()
    transactions = validate_csv("bank_transactions", data_dir / "bank_transactions.csv")
    evidence = validate_csv("evidence_records", data_dir / "evidence_records.csv")
    period_reference = validate_csv(
        "period_reconciliation_reference",
        data_dir / "period_reconciliation_reference.csv",
    )
    reviewed = validate_csv("reviewed_transactions", data_dir / "reviewed_transactions.csv")
    baseline_results = reconcile_baseline(transactions, evidence, rules)
    period_results = reconcile_periods(transactions, period_reference, rules)
    supplemental_results = assemble_supplemental_review(baseline_results, reviewed)
    review_queue = [row for row in baseline_results if row["review_status"] == "manual_review_required"]
    evidence_summary = Counter(row["evidence_status"] for row in baseline_results)

    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv_rows(output_dir / "baseline_reconciliation_results.csv", baseline_results)
    write_csv_rows(output_dir / "period_reconciliation_results.csv", period_results)
    write_csv_rows(output_dir / "manual_review_queue.csv", review_queue, list(baseline_results[0]))
    write_csv_rows(output_dir / "supplemental_evidence_review.csv", supplemental_results)
    summary_rows = [
        {"evidence_status": status, "record_count": str(count)}
        for status, count in sorted(evidence_summary.items())
    ]
    write_csv_rows(output_dir / "evidence_matching_summary.csv", summary_rows)

    report_data: dict[str, object] = {
        "report_name": "Bank-Tax Evidence Review Report",
        "workflow_name": "Bank-Tax Evidence Reconciliation",
        "baseline_stage": "Baseline Reconciliation",
        "supplemental_stage": "Supplemental Evidence Review",
        "notice": "Synthetic demonstration only; the supplemental stage does not replace baseline findings.",
        "metrics": {
            "transaction_count": len(transactions),
            "evidence_record_count": len(evidence),
            "supporting_evidence_count": evidence_summary["supporting_evidence_found"],
            "manual_review_count": len(review_queue),
            "supplemental_record_count": len(supplemental_results),
        },
        "evidence_summary": summary_rows,
        "period_results": period_results,
        "review_queue": review_queue,
        "supplemental_results": supplemental_results,
        "sections": [
            "Executive Summary",
            "Scope and Input Overview",
            "Baseline Reconciliation Findings",
            "Evidence Matching Results",
            "Discrepancy Summary",
            "Manual Review Queue",
            "Supplemental Evidence Review Appendix",
            "Methodology",
            "Limitations",
            "Disclaimer",
        ],
    }
    write_json(output_dir / "report_data.json", report_data)
    write_bank_tax_evidence_report(output_dir / "bank_tax_evidence_review_report.html", report_data)
    write_json(
        output_dir / "run_manifest.json",
        {
            "workflow": "bank_tax_evidence_reconciliation",
            "baseline_authority": "baseline_reconciliation",
            "supplemental_role": "appendix_only",
            "configuration_version": rules["configuration_version"],
            "synthetic_input": True,
            "outputs": sorted(path.name for path in output_dir.iterdir() if path.is_file()),
        },
    )
    return report_data

