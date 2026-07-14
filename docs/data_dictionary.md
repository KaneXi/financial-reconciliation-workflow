# Data Dictionary

The machine-readable authority is `config/canonical_schema.json`.

## Core transaction fields

| Field | Meaning |
|---|---|
| `record_id` | Synthetic record identifier. |
| `source_file_id` | Synthetic input-file identifier. |
| `source_row_id` | Synthetic row reference. |
| `account_id` | Synthetic account identifier. |
| `transaction_date` | Normalized fictional date. |
| `period` | Canonical `YYYY-MM` period. |
| `direction` | `inflow`, `outflow`, or `unknown`. |
| `transaction_amount` | Fictional nonnegative decimal amount. |
| `counterparty_id` | Synthetic counterparty identifier. |
| `description` | Synthetic transaction description. |
| `reference_key` | Synthetic structured comparison key. |

## Evidence fields

| Field | Meaning |
|---|---|
| `evidence_id` | Synthetic evidence identifier. |
| `evidence_date` | Fictional evidence date. |
| `evidence_amount` | Fictional evidence amount. |
| `evidence_type` | Neutral synthetic evidence category. |
| `evidence_source` | Explicitly synthetic evidence source label. |

## Manual period reference

`period_reconciliation_reference.csv` represents a manually prepared reference input. Its values are independently invented and do not originate from another dataset.

## Supplemental review input

`reviewed_transactions.csv` is generated directly by the synthetic scenario generator. It documents neutral review labels, evidence states, notes, and reviewer roles without referring to private lineage.

## Neutral states

- Evidence: `supporting_evidence_found`, `partial_evidence`, `insufficient_evidence`, `conflicting_evidence`, `manual_review_required`, `unclassified`.
- Review: `not_reviewed`, `in_review`, `manual_review_required`, `review_completed`, `escalated`.
- Pattern candidates: `pattern_match_candidate`, `duplicate_candidate`, `internal_transfer_candidate`, `loan_or_repayment_candidate`, `operating_receipt_candidate`, `unclassified`.

