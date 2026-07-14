"""Independent deterministic synthetic data generation."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from .config import SYNTHETIC_DATA_DIR
from .io import write_csv_rows, write_json
from .schema import expected_columns


SYNTHETIC_SEED = 20260714


def _amount(index: int) -> Decimal:
    return Decimal(800 + ((index * 137) % 1900)) + Decimal(index % 4) / Decimal(4)


def _transaction_rows() -> list[dict[str, str]]:
    start = date(2032, 1, 5)
    rows: list[dict[str, str]] = []
    for index in range(1, 31):
        transaction_date = start + timedelta(days=(index - 1) * 6)
        direction = "inflow" if index % 3 else "outflow"
        counterparty_number = ((index - 1) % 7) + 1
        description = "Synthetic routine activity"
        if index in {5, 12, 19, 26}:
            description = "Synthetic repayment pattern"
        if index in {10, 11}:
            description = "Synthetic internal movement"
        row = {
            "record_id": f"SYN-TXN-{index:03d}",
            "source_file_id": f"SYN-FILE-{((index - 1) % 3) + 1:02d}",
            "source_row_id": f"SYN-ROW-{index:04d}",
            "source_format": f"synthetic_format_{((index - 1) % 3) + 1}",
            "source_bank": f"Synthetic Bank {((index - 1) % 3) + 1}",
            "account_id": f"SYN-ACCT-{((index - 1) % 3) + 1:02d}",
            "account_name": f"Synthetic Account {((index - 1) % 3) + 1}",
            "transaction_date": transaction_date.isoformat(),
            "period": transaction_date.strftime("%Y-%m"),
            "direction": direction,
            "transaction_amount": f"{_amount(index):.2f}",
            "counterparty_id": f"SYN-PARTY-{counterparty_number:02d}",
            "counterparty_name": f"Synthetic Partner {counterparty_number:02d}",
            "description": description,
            "reference_key": f"SYN-REF-{((index - 1) % 18) + 1:03d}",
        }
        rows.append(row)

    rows[9]["direction"] = "outflow"
    rows[9]["transaction_amount"] = "2450.00"
    rows[9]["account_id"] = "SYN-ACCT-01"
    rows[9]["counterparty_id"] = "SYN-ACCT-02"
    rows[10]["direction"] = "inflow"
    rows[10]["transaction_amount"] = "2450.00"
    rows[10]["account_id"] = "SYN-ACCT-02"
    rows[10]["counterparty_id"] = "SYN-ACCT-01"
    rows[10]["transaction_date"] = rows[9]["transaction_date"]
    rows[10]["period"] = rows[9]["period"]

    for target, source in ((28, 3), (29, 7)):
        duplicate = dict(rows[source])
        duplicate["record_id"] = f"SYN-TXN-{target + 1:03d}"
        duplicate["source_row_id"] = f"SYN-ROW-{target + 1:04d}"
        rows[target] = duplicate
    return rows


def _evidence_rows(transactions: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for index in range(1, 16):
        transaction = transactions[index - 1]
        amount = Decimal(transaction["transaction_amount"])
        if index in {4, 9, 14}:
            amount += Decimal("7.50")
        rows.append(
            {
                "evidence_id": f"SYN-EVD-{index:03d}",
                "evidence_date": transaction["transaction_date"],
                "period": transaction["period"],
                "evidence_amount": f"{amount:.2f}",
                "reference_key": transaction["reference_key"],
                "evidence_type": "synthetic_support_record",
                "evidence_source": f"Synthetic Evidence Source {((index - 1) % 3) + 1}",
                "evidence_note": "Fictional evidence created for deterministic testing",
            }
        )
    conflict = dict(rows[6])
    conflict["evidence_id"] = "SYN-EVD-016"
    conflict["evidence_amount"] = f"{Decimal(conflict['evidence_amount']) + Decimal('19.00'):.2f}"
    rows.append(conflict)
    return rows


def _period_reference_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for month in range(1, 7):
        rows.append(
            {
                "period": f"2032-{month:02d}",
                "reference_category": "synthetic_period_receipts",
                "reference_count": str(3 + (month % 3)),
                "reference_amount": f"{Decimal(5200 + month * 425):.2f}",
                "evidence_status": "unclassified",
                "review_status": "not_reviewed",
                "source_record_id": f"SYN-PERIOD-REF-{month:02d}",
            }
        )
    return rows


def _reviewed_transaction_rows() -> list[dict[str, str]]:
    states = [
        "supporting_evidence_found",
        "partial_evidence",
        "manual_review_required",
        "conflicting_evidence",
        "insufficient_evidence",
    ]
    labels = [
        "operating_receipt_candidate",
        "loan_or_repayment_candidate",
        "internal_transfer_candidate",
        "pattern_match_candidate",
        "unclassified",
    ]
    rows: list[dict[str, str]] = []
    for index in range(1, 11):
        evidence_status = states[(index - 1) % len(states)]
        review_status = "manual_review_required" if evidence_status in {
            "conflicting_evidence",
            "manual_review_required",
            "insufficient_evidence",
        } else "review_completed"
        rows.append(
            {
                "record_id": f"SYN-TXN-{index:03d}",
                "review_status": review_status,
                "review_label": labels[(index - 1) % len(labels)],
                "evidence_status": evidence_status,
                "review_note": "Synthetic reviewer note for demonstration",
                "reviewer_role": "Synthetic Reviewer",
            }
        )
    return rows


def generate_demo_data(output_dir: Path = SYNTHETIC_DATA_DIR) -> dict[str, Path]:
    """Create deterministic datasets that have no confidential source dependency."""
    output_dir.mkdir(parents=True, exist_ok=True)
    transactions = _transaction_rows()
    evidence = _evidence_rows(transactions)
    period_reference = _period_reference_rows()
    reviewed = _reviewed_transaction_rows()
    datasets = {
        "bank_transactions": transactions,
        "evidence_records": evidence,
        "period_reconciliation_reference": period_reference,
        "reviewed_transactions": reviewed,
    }
    paths: dict[str, Path] = {}
    for name, rows in datasets.items():
        filename = {
            "bank_transactions": "bank_transactions.csv",
            "evidence_records": "evidence_records.csv",
            "period_reconciliation_reference": "period_reconciliation_reference.csv",
            "reviewed_transactions": "reviewed_transactions.csv",
        }[name]
        path = output_dir / filename
        write_csv_rows(path, rows, expected_columns(name))
        paths[name] = path
    counts = defaultdict(int)
    for row in transactions:
        counts[row["period"]] += 1
    write_json(
        output_dir / "synthetic_data_manifest.json",
        {
            "generator": "independent_deterministic_scenarios",
            "seed": SYNTHETIC_SEED,
            "datasets": {name: {"filename": path.name, "row_count": len(datasets[name])} for name, path in paths.items()},
            "transaction_period_counts": dict(sorted(counts.items())),
            "confidential_source_dependency": False,
        },
    )
    return paths

