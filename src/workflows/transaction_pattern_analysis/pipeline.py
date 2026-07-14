"""Transaction Pattern Analysis using neutral candidate labels."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from ...common.config import SAMPLE_OUTPUT_DIR, SYNTHETIC_DATA_DIR, load_rules
from ...common.io import write_csv_rows, write_json
from ...common.schema import PATTERN_LABELS, validate_csv
from ...reporting.html import write_transaction_pattern_report


def _normalize(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    for row in rows:
        result = dict(row)
        result["transaction_date"] = date.fromisoformat(row["transaction_date"]).isoformat()
        result["period"] = date.fromisoformat(row["transaction_date"]).strftime("%Y-%m")
        result["direction"] = row["direction"].strip().lower()
        result["transaction_amount"] = f"{Decimal(row['transaction_amount']):.2f}"
        result["normalized_description"] = " ".join(row["description"].strip().lower().split())
        normalized.append(result)
    return normalized


def _duplicate_ids(rows: list[dict[str, str]], key_fields: list[str]) -> set[str]:
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for row in rows:
        groups[tuple(row[field] for field in key_fields)].append(row["record_id"])
    return {record_id for values in groups.values() if len(values) > 1 for record_id in values}


def _internal_transfer_ids(rows: list[dict[str, str]]) -> set[str]:
    candidates: set[str] = set()
    for index, left in enumerate(rows):
        for right in rows[index + 1 :]:
            if (
                left["transaction_date"] == right["transaction_date"]
                and left["transaction_amount"] == right["transaction_amount"]
                and left["direction"] != right["direction"]
                and left["account_id"] != right["account_id"]
                and left["counterparty_id"] == right["account_id"]
                and right["counterparty_id"] == left["account_id"]
            ):
                candidates.update({left["record_id"], right["record_id"]})
    return candidates


def run_transaction_pattern_analysis(
    data_dir: Path = SYNTHETIC_DATA_DIR,
    output_dir: Path = SAMPLE_OUTPUT_DIR / "transaction_pattern_analysis",
) -> dict[str, object]:
    """Run the public workflow and write CSV, JSON, and HTML outputs."""
    rules = load_rules()
    raw_rows = validate_csv("bank_transactions", data_dir / "bank_transactions.csv")
    rows = _normalize(raw_rows)
    duplicate_ids = _duplicate_ids(rows, rules["deduplication"]["key_fields"])
    internal_ids = _internal_transfer_ids(rows)
    recurrence = Counter(row["counterparty_id"] for row in rows if row["direction"] == "inflow")
    loan_markers = tuple(rules["classification"]["synthetic_loan_markers"])
    minimum_count = int(rules["recurrence"]["minimum_count"])

    results: list[dict[str, str]] = []
    for row in rows:
        record_id = row["record_id"]
        description = row["normalized_description"]
        if record_id in duplicate_ids:
            label = "duplicate_candidate"
            reason = "Configured identity fields repeat across synthetic records."
        elif record_id in internal_ids:
            label = "internal_transfer_candidate"
            reason = "Opposite directions, equal amounts, and synthetic account pairing align."
        elif any(marker in description for marker in loan_markers):
            label = "loan_or_repayment_candidate"
            reason = "A fictional configured description marker is present."
        elif row["direction"] == "inflow" and recurrence[row["counterparty_id"]] >= minimum_count:
            label = "operating_receipt_candidate"
            reason = "A recurring synthetic inflow pattern meets the demonstration count."
        elif row["reference_key"]:
            label = "pattern_match_candidate"
            reason = "A structured synthetic reference key is available for comparison."
        else:
            label = "unclassified"
            reason = "No demonstration candidate rule fired."
        if label not in PATTERN_LABELS:
            raise AssertionError(f"Unexpected pattern label: {label}")
        review_status = (
            "manual_review_required"
            if label in {"duplicate_candidate", "internal_transfer_candidate", "loan_or_repayment_candidate", "unclassified"}
            else "not_reviewed"
        )
        results.append(
            {
                "record_id": record_id,
                "pattern_label": label,
                "pattern_reason": reason,
                "review_status": review_status,
                "period": row["period"],
                "direction": row["direction"],
                "transaction_amount": row["transaction_amount"],
                "counterparty_id": row["counterparty_id"],
            }
        )

    summary_counts = Counter(result["pattern_label"] for result in results)
    summary = [
        {"pattern_label": label, "record_count": str(summary_counts[label])}
        for label in sorted(PATTERN_LABELS)
    ]
    review_queue = [result for result in results if result["review_status"] == "manual_review_required"]
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv_rows(output_dir / "normalized_transactions.csv", rows)
    write_csv_rows(output_dir / "transaction_pattern_results.csv", results)
    write_csv_rows(output_dir / "transaction_pattern_summary.csv", summary)
    write_csv_rows(
        output_dir / "manual_review_queue.csv",
        review_queue,
        list(results[0]),
    )
    report_data: dict[str, object] = {
        "report_name": "Transaction Pattern Report",
        "workflow_name": "Transaction Pattern Analysis",
        "notice": "Synthetic demonstration only; automated labels are review candidates.",
        "metrics": {
            "transaction_count": len(rows),
            "candidate_count": sum(1 for row in results if row["pattern_label"] != "unclassified"),
            "manual_review_count": len(review_queue),
            "period_count": len({row["period"] for row in rows}),
        },
        "pattern_summary": summary,
        "review_queue": review_queue,
        "sections": [
            "Executive Summary",
            "Scope and Input Overview",
            "Transaction Pattern Findings",
            "Reconciliation Results",
            "Manual Review Queue",
            "Methodology",
            "Limitations",
            "Disclaimer",
        ],
    }
    write_json(output_dir / "report_data.json", report_data)
    write_transaction_pattern_report(output_dir / "transaction_pattern_report.html", report_data)
    write_json(
        output_dir / "run_manifest.json",
        {
            "workflow": "transaction_pattern_analysis",
            "configuration_version": rules["configuration_version"],
            "synthetic_input": True,
            "outputs": sorted(path.name for path in output_dir.iterdir() if path.is_file()),
        },
    )
    return report_data

