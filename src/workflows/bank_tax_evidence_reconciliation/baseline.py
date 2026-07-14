"""Baseline Reconciliation for synthetic transaction and evidence records."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal

from ...common.schema import EVIDENCE_STATES


def reconcile_baseline(
    transactions: list[dict[str, str]],
    evidence_records: list[dict[str, str]],
    rules: dict[str, object],
) -> list[dict[str, str]]:
    """Match synthetic records and produce neutral evidence states."""
    by_reference: dict[str, list[dict[str, str]]] = defaultdict(list)
    for evidence in evidence_records:
        by_reference[evidence["reference_key"]].append(evidence)
    matching = rules["matching"]
    absolute_tolerance = Decimal(str(matching["absolute_amount_tolerance"]))
    relative_tolerance = Decimal(str(matching["relative_amount_tolerance"]))
    date_window = int(matching["date_window_days"])
    results: list[dict[str, str]] = []

    for transaction in transactions:
        candidates = by_reference.get(transaction["reference_key"], [])
        amount = Decimal(transaction["transaction_amount"])
        if not candidates:
            status = "insufficient_evidence"
            evidence_id = ""
            reason = "No synthetic evidence record shares the structured reference key."
        elif len(candidates) > 1:
            status = "conflicting_evidence"
            evidence_id = "|".join(sorted(item["evidence_id"] for item in candidates))
            reason = "Multiple synthetic evidence records compete for the same reference key."
        else:
            evidence = candidates[0]
            evidence_id = evidence["evidence_id"]
            amount_difference = abs(amount - Decimal(evidence["evidence_amount"]))
            allowed_difference = max(absolute_tolerance, amount * relative_tolerance)
            date_difference = abs(
                (date.fromisoformat(transaction["transaction_date"]) - date.fromisoformat(evidence["evidence_date"])).days
            )
            if amount_difference <= allowed_difference and date_difference <= date_window:
                status = "supporting_evidence_found"
                reason = "Reference, amount tolerance, and date window align."
            else:
                status = "partial_evidence"
                reason = "Reference aligns, but one or more configured comparison fields differ."
        if status not in EVIDENCE_STATES:
            raise AssertionError(f"Unexpected evidence state: {status}")
        review_status = (
            "manual_review_required"
            if status in {"conflicting_evidence", "partial_evidence", "insufficient_evidence"}
            else "not_reviewed"
        )
        results.append(
            {
                "record_id": transaction["record_id"],
                "period": transaction["period"],
                "direction": transaction["direction"],
                "transaction_amount": transaction["transaction_amount"],
                "reference_key": transaction["reference_key"],
                "evidence_id": evidence_id,
                "evidence_status": status,
                "match_reason": reason,
                "review_status": review_status,
            }
        )
    return results


def reconcile_periods(
    transactions: list[dict[str, str]],
    reference_rows: list[dict[str, str]],
    rules: dict[str, object],
) -> list[dict[str, str]]:
    """Compare synthetic period inflows with a manually prepared reference input."""
    transaction_totals: dict[str, Decimal] = defaultdict(Decimal)
    transaction_counts: dict[str, int] = defaultdict(int)
    for row in transactions:
        if row["direction"] == "inflow":
            transaction_totals[row["period"]] += Decimal(row["transaction_amount"])
            transaction_counts[row["period"]] += 1
    absolute_tolerance = Decimal(str(rules["matching"]["absolute_amount_tolerance"]))
    results: list[dict[str, str]] = []
    for reference in reference_rows:
        period = reference["period"]
        observed_amount = transaction_totals[period]
        reference_amount = Decimal(reference["reference_amount"])
        difference = observed_amount - reference_amount
        status = "supporting_evidence_found" if abs(difference) <= absolute_tolerance else "manual_review_required"
        results.append(
            {
                "period": period,
                "observed_count": str(transaction_counts[period]),
                "reference_count": reference["reference_count"],
                "observed_amount": f"{observed_amount:.2f}",
                "reference_amount": f"{reference_amount:.2f}",
                "amount_difference": f"{difference:.2f}",
                "discrepancy_status": status,
            }
        )
    return results

