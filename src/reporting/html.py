"""Self-contained English HTML report generation."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any


STYLE = """
:root { color-scheme: light; --ink: #172033; --muted: #5f6b7a; --accent: #0f766e; --soft: #e9f5f3; --line: #d8dee8; }
* { box-sizing: border-box; }
body { margin: 0; background: #f4f6f9; color: var(--ink); font-family: Arial, Helvetica, sans-serif; line-height: 1.5; }
main { width: min(1120px, calc(100% - 40px)); margin: 32px auto; background: white; padding: 40px; box-shadow: 0 10px 30px rgba(23,32,51,.08); }
h1 { margin: 0 0 8px; font-size: 32px; letter-spacing: -.02em; }
h2 { margin-top: 38px; padding-bottom: 8px; border-bottom: 2px solid var(--accent); font-size: 22px; }
p, li { color: var(--muted); }
.notice { margin: 20px 0; padding: 14px 16px; background: var(--soft); border-left: 4px solid var(--accent); color: var(--ink); }
.metrics { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin: 24px 0; }
.metric { padding: 18px; border: 1px solid var(--line); border-radius: 8px; }
.metric strong { display: block; margin-top: 8px; font-size: 26px; color: var(--accent); }
table { width: 100%; border-collapse: collapse; margin: 16px 0 28px; font-size: 14px; }
th { background: #1d2a44; color: white; text-align: left; padding: 10px; }
td { padding: 9px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
tbody tr:nth-child(even) { background: #f8fafc; }
.footer { margin-top: 40px; padding-top: 18px; border-top: 1px solid var(--line); font-size: 13px; color: var(--muted); }
@media print { body { background: white; } main { width: 100%; margin: 0; box-shadow: none; } }
"""


def _title_case(value: str) -> str:
    return value.replace("_", " ").title()


def _table(rows: list[dict[str, Any]], columns: list[str], empty_message: str) -> str:
    if not rows:
        return f"<p>{escape(empty_message)}</p>"
    header = "".join(f"<th>{escape(_title_case(column))}</th>" for column in columns)
    body = []
    for row in rows:
        cells = "".join(f"<td>{escape(str(row.get(column, '')))}</td>" for column in columns)
        body.append(f"<tr>{cells}</tr>")
    return f"<table><thead><tr>{header}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def _metrics(metrics: dict[str, Any]) -> str:
    return '<div class="metrics">' + "".join(
        f'<div class="metric">{escape(_title_case(name))}<strong>{escape(str(value))}</strong></div>'
        for name, value in metrics.items()
    ) + "</div>"


def _document(title: str, subtitle: str, notice: str, content: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><style>{STYLE}</style></head>
<body><main><h1>{escape(title)}</h1><p>{escape(subtitle)}</p><div class="notice">{escape(notice)}</div>{content}<div class="footer">Generated from independently created synthetic data. Automated outputs are review candidates only.</div></main></body>
</html>
"""


def write_transaction_pattern_report(path: Path, data: dict[str, Any]) -> None:
    """Write the Transaction Pattern Report with synthetic tables."""
    content = (
        "<h2>Executive Summary</h2>"
        + _metrics(data["metrics"])
        + "<p>The workflow identifies repeatable transaction patterns and routes ambiguous records for manual review.</p>"
        + "<h2>Scope and Input Overview</h2><p>The report uses deterministic synthetic bank transaction exports only.</p>"
        + "<h2>Transaction Pattern Findings</h2>"
        + _table(data["pattern_summary"], ["pattern_label", "record_count"], "No pattern candidates were generated.")
        + "<h2>Reconciliation Results</h2><p>Structured references and paired-flow logic generate neutral candidates without producing professional conclusions.</p>"
        + "<h2>Manual Review Queue</h2>"
        + _table(data["review_queue"], ["record_id", "pattern_label", "pattern_reason", "review_status"], "No records require manual review.")
        + "<h2>Methodology</h2><p>Normalization, duplicate detection, paired-flow checks, configured markers, and recurrence counts are applied in a fixed order.</p>"
        + "<h2>Limitations</h2><p>Fictional thresholds and compact scenarios are designed for demonstration, not production inference.</p>"
        + "<h2>Disclaimer</h2><p>The project does not provide tax, legal, accounting, regulatory, financial, or compliance advice.</p>"
    )
    path.write_text(_document(data["report_name"], data["workflow_name"], data["notice"], content), encoding="utf-8")


def write_bank_tax_evidence_report(path: Path, data: dict[str, Any]) -> None:
    """Write the single approved report with a supplemental appendix."""
    content = (
        "<h2>Executive Summary</h2>"
        + _metrics(data["metrics"])
        + "<p>Baseline reconciliation remains the primary finding set. Supplemental review is presented only in the appendix.</p>"
        + "<h2>Scope and Input Overview</h2><p>Inputs include synthetic transactions, synthetic evidence records, a manually prepared synthetic period reference, and synthetic reviewed transactions.</p>"
        + "<h2>Baseline Reconciliation Findings</h2><p>Structured references, date windows, and amount tolerances produce neutral evidence states.</p>"
        + "<h2>Evidence Matching Results</h2>"
        + _table(data["evidence_summary"], ["evidence_status", "record_count"], "No evidence matching results were generated.")
        + "<h2>Discrepancy Summary</h2>"
        + _table(data["period_results"], ["period", "observed_count", "reference_count", "observed_amount", "reference_amount", "amount_difference", "discrepancy_status"], "No period discrepancies were generated.")
        + "<h2>Manual Review Queue</h2>"
        + _table(data["review_queue"], ["record_id", "evidence_status", "match_reason", "review_status"], "No records require manual review.")
        + "<h2>Supplemental Evidence Review Appendix</h2><p>This appendix does not replace or revise baseline reconciliation findings.</p>"
        + _table(data["supplemental_results"], ["record_id", "baseline_evidence_status", "supplemental_evidence_status", "review_label", "review_status", "appendix_note"], "No supplemental review records were generated.")
        + "<h2>Methodology</h2><p>Baseline matching and period comparison run first. Supplemental assembly reads baseline outputs and separate synthetic review inputs without overwriting baseline results.</p>"
        + "<h2>Limitations</h2><p>Fictional scenarios do not represent a production population, professional standard, or decision framework.</p>"
        + "<h2>Disclaimer</h2><p>The project does not provide tax, legal, accounting, regulatory, financial, or compliance advice.</p>"
    )
    path.write_text(_document(data["report_name"], data["workflow_name"], data["notice"], content), encoding="utf-8")
