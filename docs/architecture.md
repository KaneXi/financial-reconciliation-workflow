# Architecture

## Design goals

- Keep synthetic inputs, workflow logic, report models, and publication checks separate.
- Preserve independent Workflow A and Workflow B entry points.
- Preserve Workflow B baseline findings when supplemental review runs.
- Make every threshold visible in configuration.
- Generate self-contained outputs without network access.

## Component flow

```mermaid
flowchart TD
    C[Canonical schema and fictional configuration] --> G[Deterministic synthetic generator]
    G --> T[Bank transactions]
    G --> E[Evidence records]
    G --> P[Manual period reference]
    G --> R[Reviewed transactions]
    T --> A[Transaction Pattern Analysis]
    A --> RA[Transaction Pattern Report]
    T --> B[Baseline Reconciliation]
    E --> B
    P --> B
    B --> SB[Baseline findings]
    SB --> S[Supplemental Evidence Review]
    R --> S
    S --> AP[Supplemental appendix]
    SB --> RB[Bank-Tax Evidence Review Report]
    AP --> RB
    RA --> Q[Publication validation]
    RB --> Q
```

## Package boundaries

- `src/common`: schema validation, deterministic I/O, synthetic generation, privacy scanning.
- `src/workflows/transaction_pattern_analysis`: pattern candidates and manual-review routing.
- `src/workflows/bank_tax_evidence_reconciliation`: baseline reconciliation and supplemental appendix assembly.
- `src/reporting`: HTML generation and Excel-builder invocation.
- `scripts`: Excel workbook builder and output validation.
- `tests`: deterministic, workflow, reporting, and scanner tests.

The public package contains no connector to a confidential directory and no source-specific adapter.

