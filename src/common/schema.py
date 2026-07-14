"""Canonical schema validation and neutral status constants."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from .config import load_schema
from .io import read_csv_rows


EVIDENCE_STATES = {
    "supporting_evidence_found",
    "partial_evidence",
    "insufficient_evidence",
    "conflicting_evidence",
    "manual_review_required",
    "unclassified",
}

REVIEW_STATES = {
    "not_reviewed",
    "in_review",
    "manual_review_required",
    "review_completed",
    "escalated",
}

PATTERN_LABELS = {
    "pattern_match_candidate",
    "duplicate_candidate",
    "internal_transfer_candidate",
    "loan_or_repayment_candidate",
    "operating_receipt_candidate",
    "unclassified",
}


def expected_columns(dataset_name: str) -> list[str]:
    """Return ordered input columns for a canonical dataset."""
    schema = load_schema()
    try:
        columns = schema["datasets"][dataset_name]["columns"]
    except KeyError as exc:
        raise KeyError(f"Unknown canonical dataset: {dataset_name}") from exc
    return list(columns)


def validate_columns(dataset_name: str, rows: Iterable[dict[str, str]]) -> None:
    """Require every canonical column and reject unknown columns."""
    materialized = list(rows)
    if not materialized:
        raise ValueError(f"Dataset {dataset_name} is empty.")
    expected = expected_columns(dataset_name)
    actual = list(materialized[0])
    missing = [column for column in expected if column not in actual]
    unexpected = [column for column in actual if column not in expected]
    if missing or unexpected:
        raise ValueError(
            f"Schema mismatch for {dataset_name}; missing={missing}, unexpected={unexpected}."
        )


def validate_csv(dataset_name: str, path: Path) -> list[dict[str, str]]:
    """Read and validate a canonical CSV input."""
    rows = read_csv_rows(path)
    validate_columns(dataset_name, rows)
    return rows

