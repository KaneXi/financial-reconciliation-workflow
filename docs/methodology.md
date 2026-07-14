# Methodology

## Common preparation

The generator creates deterministic fictional records from explicit scenario formulas. Workflow inputs are validated against `config/canonical_schema.json`. Dates, amounts, directions, and descriptions are normalized before comparison.

## Transaction Pattern Analysis

1. Validate and normalize synthetic transaction exports.
2. Detect configured duplicate candidates.
3. Detect paired-flow internal transfer candidates.
4. Apply fictional description markers from configuration.
5. Identify recurring synthetic inflow candidates.
6. Preserve all unmatched records as `unclassified`.
7. Route ambiguous candidates to manual review.

## Bank-Tax Evidence Reconciliation

### Baseline Reconciliation

1. Validate transactions, evidence records, and the manually prepared period reference.
2. Match structured reference keys.
3. Apply configured date and amount tolerances.
4. Route multiple competing evidence records to `manual_review_required`.
5. Compare period inflows with the synthetic period reference.
6. Preserve baseline results as their own dataset.

### Supplemental Evidence Review

1. Read baseline findings without modifying them.
2. Read independently generated `reviewed_transactions.csv`.
3. Combine neutral baseline and review states.
4. Route evidence conflicts to `manual_review_required`.
5. Produce appendix-only rows for the single Bank-Tax Evidence Review Report.

## Rule boundary

Every automated output is a neutral candidate, evidence state, or review status. Human review remains required for interpretation.

