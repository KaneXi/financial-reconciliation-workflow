# Financial Reconciliation Workflow

[![CI](https://github.com/KaneXi/financial-reconciliation-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/KaneXi/financial-reconciliation-workflow/actions/workflows/ci.yml)

This repository is a synthetic public reconstruction inspired by a confidential professional workflow. It demonstrates a privacy-conscious architecture for transaction pattern analysis, bank-to-evidence reconciliation, manual review routing, and report generation without reusing confidential files, values, names, rules, or report text.

## Problem statement

Financial review projects often combine differently structured transaction, evidence, and period-reference datasets. The practical challenge is to normalize those inputs, identify neutral review candidates, preserve the distinction between automated observations and professional judgment, and produce outputs that a human reviewer can trace.

## My role

I translated the audited workflow architecture into an English-only public implementation, designed deterministic synthetic scenarios, implemented both processing pipelines and report generators, and added automated privacy, schema, publication, and output-validation safeguards. The reconstruction preserves reusable engineering patterns while intentionally excluding engagement-specific data, thresholds, conclusions, and historical artifacts.

## Version 1 scope

- Transaction Pattern Analysis
- Bank-Tax Evidence Reconciliation
  - Baseline Reconciliation
  - Supplemental Evidence Review
- Transaction Pattern Report in HTML and Excel
- Bank-Tax Evidence Review Report in HTML and Excel
- Deterministic synthetic datasets
- Command-line interface
- Automated tests and continuous integration
- Privacy, English-only, and publication scanners

Version 1 intentionally excludes notebooks, interactive applications, file-upload services, cloud deployment, and historical reports.

## Workflow architecture

```mermaid
flowchart LR
    A["Deterministic synthetic inputs"] --> B["Schema validation and normalization"]
    B --> C["Transaction Pattern Analysis"]
    B --> D["Bank-Tax Evidence Reconciliation"]
    C --> E["Neutral pattern candidates"]
    D --> F["Baseline evidence states"]
    F --> G["Supplemental Evidence Review appendix"]
    E --> H["Manual review queue"]
    F --> H
    G --> H
    E --> I["Transaction Pattern Report"]
    F --> J["Bank-Tax Evidence Review Report"]
    G --> J
```

The two workflows run independently from shared synthetic inputs and common schema, I/O, privacy, and reporting utilities. Neither workflow consumes the other workflow's outputs.

### Transaction Pattern Analysis

This workflow normalizes synthetic transactions, identifies configured duplicate and paired-flow candidates, applies neutral demonstration labels, and routes ambiguous records to a manual-review queue. Its outputs describe observable patterns only; they are not professional conclusions.

### Bank-Tax Evidence Reconciliation

This workflow compares synthetic transaction records with synthetic evidence records, summarizes neutral evidence states, and performs a separate period comparison against a manually prepared synthetic reference. Baseline findings remain the authoritative public output of this workflow.

### Supplemental Evidence Review

The supplemental stage adds appendix-only review context for a selected synthetic subset. It does not overwrite, revise, or silently replace baseline reconciliation findings.

## Privacy by design

- All demonstration records are independently generated and deterministic.
- Synthetic identifiers use explicit prefixes and dates use a fictional future scenario year.
- Thresholds are public, fictional configuration values rather than copied professional rules.
- Scanners block personal-data patterns, private paths, non-English content, hidden worksheets, Office personal metadata, embedded media, and remote HTML resources.
- Automated outputs use neutral candidate, evidence, and review labels.
- Conflicts and insufficient evidence are routed to human review.

## Synthetic data

The files in `data/synthetic/` are compact scenarios created solely for this public project. They are designed to exercise duplicate detection, paired-flow analysis, evidence matching, period comparison, conflict routing, and supplemental review. They do not model any identifiable person, organization, account, transaction population, or engagement.

## Quick start

Requirements: Python 3.11 or newer, Node.js 22 or 24, and npm 10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
npm ci
python -m src.cli generate-demo-data
python -m src.cli run-all
```

The commands create required output directories automatically and generate both HTML and Excel reports under `sample_outputs/`.

Run either workflow independently:

```bash
python -m src.cli run --workflow transaction-pattern-analysis
python -m src.cli run --workflow bank-tax-evidence-reconciliation
```

## Example outputs

- `sample_outputs/transaction_pattern_analysis/transaction_pattern_report.html`
- `sample_outputs/transaction_pattern_analysis/transaction_pattern_report.xlsx`
- `sample_outputs/transaction_pattern_analysis/manual_review_queue.csv`
- `sample_outputs/bank_tax_evidence_reconciliation/bank_tax_evidence_review_report.html`
- `sample_outputs/bank_tax_evidence_reconciliation/bank_tax_evidence_review_report.xlsx`
- `sample_outputs/bank_tax_evidence_reconciliation/baseline_reconciliation_results.csv`
- `sample_outputs/bank_tax_evidence_reconciliation/supplemental_evidence_review.csv`
- `sample_outputs/bank_tax_evidence_reconciliation/period_reconciliation_results.csv`

## Testing and validation

```bash
pytest -v
python -m src.cli privacy-scan
python -m src.cli english-scan
python scripts/validate_outputs.py
python scripts/create_publication_inventory.py
python scripts/audit_publication.py
```

The validation suite checks Python behavior, schema contracts, deterministic generation, privacy controls, English-only content, synthetic-data invariants, HTML structure, Excel workbook structure, and the intended publication inventory.

## Configuration

Every demonstration threshold is defined in `config/demo_rules.json`. These values are fictional demonstration parameters and are not professional standards. Canonical public fields and labels are defined in `config/canonical_schema.json`.

## Limitations

- Compact synthetic scenarios cannot establish production-scale behavior.
- Exact-name, date-window, and amount-window matching are intentionally simplified demonstrations.
- The project does not ingest arbitrary bank exports or evidence formats.
- Automated rules produce review candidates and evidence states, not professional, compliance, or regulatory determinations.
- Any real-world adaptation requires independent data governance, control design, validation, and qualified human review.

## Disclaimer

This project is for software-engineering and portfolio demonstration purposes only. The project does not provide tax, legal, accounting, regulatory, financial, or compliance advice. See `DISCLAIMER.md`, `docs/privacy_design.md`, and `docs/limitations.md` before adapting any part of the project.

## Documentation

- `docs/architecture.md`
- `docs/methodology.md`
- `docs/data_dictionary.md`
- `docs/reporting.md`
- `docs/privacy_design.md`
- `docs/workflow_comparison.md`
