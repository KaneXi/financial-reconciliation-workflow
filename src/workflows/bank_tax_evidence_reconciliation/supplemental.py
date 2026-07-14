"""Supplemental Evidence Review appendix assembly."""

from __future__ import annotations

from ...common.schema import EVIDENCE_STATES, PATTERN_LABELS, REVIEW_STATES


def assemble_supplemental_review(
    baseline_results: list[dict[str, str]],
    reviewed_transactions: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Assemble appendix rows without modifying baseline findings."""
    baseline_by_id = {row["record_id"]: row for row in baseline_results}
    results: list[dict[str, str]] = []
    for review in reviewed_transactions:
        baseline = baseline_by_id.get(review["record_id"])
        baseline_status = baseline["evidence_status"] if baseline else "unclassified"
        review_evidence_status = review["evidence_status"]
        if baseline_status == "conflicting_evidence" or review_evidence_status == "conflicting_evidence":
            supplemental_status = "manual_review_required"
            note = "Conflicting evidence is routed to manual review."
        elif review_evidence_status in EVIDENCE_STATES:
            supplemental_status = review_evidence_status
            note = "Synthetic review input is shown in the supplemental appendix only."
        else:
            supplemental_status = "unclassified"
            note = "Synthetic review input contains no recognized neutral state."
        review_status = review["review_status"]
        review_label = review["review_label"]
        if review_status not in REVIEW_STATES:
            review_status = "manual_review_required"
        if (
            baseline_status == "conflicting_evidence"
            or review_evidence_status == "conflicting_evidence"
            or supplemental_status == "manual_review_required"
        ):
            review_status = "manual_review_required"
        if review_label not in PATTERN_LABELS:
            review_label = "unclassified"
        results.append(
            {
                "record_id": review["record_id"],
                "baseline_evidence_status": baseline_status,
                "supplemental_evidence_status": supplemental_status,
                "review_label": review_label,
                "review_status": review_status,
                "appendix_note": note,
            }
        )
    return results
