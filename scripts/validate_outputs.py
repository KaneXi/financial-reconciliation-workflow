"""Validate synthetic data, HTML reports, and Office publication controls."""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree


CJK_PATTERN = re.compile(r"[\u3400-\u9fff]")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def validate_synthetic_data(root: Path) -> list[str]:
    issues: list[str] = []
    data_dir = root / "data" / "synthetic"
    manifest = json.loads((data_dir / "synthetic_data_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("confidential_source_dependency") is not False:
        issues.append("Synthetic manifest does not explicitly reject confidential source dependency.")
    transactions = read_csv(data_dir / "bank_transactions.csv")
    if len(transactions) != 30:
        issues.append("Unexpected synthetic transaction count.")
    if len({row["record_id"] for row in transactions}) != len(transactions):
        issues.append("Synthetic transaction identifiers are not unique.")
    if not all(row["record_id"].startswith("SYN-") for row in transactions):
        issues.append("A transaction identifier lacks the synthetic prefix.")
    if not all(row["transaction_date"].startswith("2032-") for row in transactions):
        issues.append("A transaction date is outside the fictional demonstration year.")
    if len(read_csv(data_dir / "period_reconciliation_reference.csv")) != 6:
        issues.append("Unexpected period-reference row count.")
    if len(read_csv(data_dir / "reviewed_transactions.csv")) != 10:
        issues.append("Unexpected reviewed-transaction row count.")
    return issues


def validate_html(root: Path) -> list[str]:
    issues: list[str] = []
    reports = {
        root / "sample_outputs" / "transaction_pattern_analysis" / "transaction_pattern_report.html": [
            "Executive Summary", "Scope and Input Overview", "Transaction Pattern Findings", "Manual Review Queue", "Disclaimer"
        ],
        root / "sample_outputs" / "bank_tax_evidence_reconciliation" / "bank_tax_evidence_review_report.html": [
            "Executive Summary", "Scope and Input Overview", "Baseline Reconciliation Findings", "Evidence Matching Results",
            "Discrepancy Summary", "Manual Review Queue", "Supplemental Evidence Review Appendix", "Methodology", "Limitations", "Disclaimer"
        ],
    }
    for path, sections in reports.items():
        text = path.read_text(encoding="utf-8")
        if CJK_PATTERN.search(text):
            issues.append(f"Non-English character detected in {path.name}.")
        if re.search(r"https?://", text):
            issues.append(f"Remote asset or link detected in {path.name}.")
        if not all(section in text for section in sections):
            issues.append(f"Required section missing from {path.name}.")
    return issues


def validate_workbooks(root: Path) -> list[str]:
    issues: list[str] = []
    workbooks = [
        root / "sample_outputs" / "transaction_pattern_analysis" / "transaction_pattern_report.xlsx",
        root / "sample_outputs" / "bank_tax_evidence_reconciliation" / "bank_tax_evidence_review_report.xlsx",
    ]
    namespace = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    for path in workbooks:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            if any(name.startswith("xl/media/") for name in names):
                issues.append(f"Embedded media detected in {path.name}.")
            workbook_root = ElementTree.fromstring(archive.read("xl/workbook.xml"))
            sheets = workbook_root.findall(f".//{namespace}sheet")
            if any(sheet.attrib.get("state", "visible") != "visible" for sheet in sheets):
                issues.append(f"Hidden worksheet detected in {path.name}.")
            if any(CJK_PATTERN.search(sheet.attrib.get("name", "")) for sheet in sheets):
                issues.append(f"Non-English worksheet name detected in {path.name}.")
            if "docProps/core.xml" in names:
                metadata = archive.read("docProps/core.xml").decode("utf-8", errors="ignore")
                if re.search(r"<(?:dc:creator|cp:lastModifiedBy)>\s*[^<\s]", metadata):
                    issues.append(f"Personal Office metadata detected in {path.name}.")
            if "xl/sharedStrings.xml" in names:
                shared = archive.read("xl/sharedStrings.xml").decode("utf-8", errors="ignore")
                if CJK_PATTERN.search(shared):
                    issues.append(f"Non-English workbook content detected in {path.name}.")
    return issues


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    categories = {
        "synthetic_data": validate_synthetic_data(root),
        "html_reports": validate_html(root),
        "excel_workbooks": validate_workbooks(root),
    }
    issues = [issue for values in categories.values() for issue in values]
    payload = {
        "status": "pass" if not issues else "fail",
        "checks": {name: "pass" if not values else "fail" for name, values in categories.items()},
        "issue_count": len(issues),
        "issues": issues,
    }
    output = root / "sample_outputs" / "validation_summary.json"
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())

