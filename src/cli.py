"""Command-line interface for the synthetic public project."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .common.config import PROJECT_ROOT, SAMPLE_OUTPUT_DIR, SYNTHETIC_DATA_DIR
from .common.privacy import scan_repository, write_scan_report
from .common.synthetic import generate_demo_data
from .reporting.excel import build_excel_report
from .workflows.bank_tax_evidence_reconciliation import run_bank_tax_evidence_reconciliation
from .workflows.transaction_pattern_analysis import run_transaction_pattern_analysis


WORKFLOWS = {
    "transaction-pattern-analysis": run_transaction_pattern_analysis,
    "bank-tax-evidence-reconciliation": run_bank_tax_evidence_reconciliation,
}


def _ensure_demo_data() -> None:
    if not (SYNTHETIC_DATA_DIR / "bank_transactions.csv").exists():
        generate_demo_data()


def _run_workflow(name: str, *, excel: bool = True) -> None:
    _ensure_demo_data()
    WORKFLOWS[name]()
    if excel:
        build_excel_report(name)
    print(f"Completed workflow: {name}")


def _scan(english_only: bool) -> int:
    scan_name = "english_only" if english_only else "privacy"
    report_path = SAMPLE_OUTPUT_DIR / "validation" / f"{scan_name}_scan_report.json"
    findings = scan_repository(PROJECT_ROOT, english_only=english_only)
    write_scan_report(report_path, PROJECT_ROOT, findings, scan_name)
    if findings:
        print(f"{scan_name} scan failed with {len(findings)} possible issue(s).")
        for finding in findings:
            print(f"- {finding.path}: {finding.rule}")
        return 1
    print(f"{scan_name} scan passed with no findings.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Synthetic financial reconciliation workflows")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("generate-demo-data", help="Generate deterministic synthetic CSV inputs")
    run_parser = subparsers.add_parser("run", help="Run one workflow")
    run_parser.add_argument("--workflow", choices=sorted(WORKFLOWS), required=True)
    run_parser.add_argument("--skip-excel", action="store_true", help="Skip Excel output generation")
    run_all_parser = subparsers.add_parser("run-all", help="Generate data and run both workflows")
    run_all_parser.add_argument("--skip-excel", action="store_true", help="Skip Excel output generation")
    subparsers.add_parser("privacy-scan", help="Run the blocking privacy scanner")
    subparsers.add_parser("english-scan", help="Run the blocking English-only scanner")
    subparsers.add_parser("list-publication-files", help="List files proposed for publication")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "generate-demo-data":
        paths = generate_demo_data()
        print(f"Generated {len(paths)} deterministic synthetic datasets.")
        return 0
    if args.command == "run":
        _run_workflow(args.workflow, excel=not args.skip_excel)
        return 0
    if args.command == "run-all":
        generate_demo_data()
        for workflow in WORKFLOWS:
            _run_workflow(workflow, excel=not args.skip_excel)
        return 0
    if args.command == "privacy-scan":
        return _scan(False)
    if args.command == "english-scan":
        return _scan(True)
    if args.command == "list-publication-files":
        for path in sorted(PROJECT_ROOT.rglob("*")):
            excluded_parts = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", "work"}
            excluded_names = {"report_data.json", "run_manifest.json", "normalized_transactions.csv", "evidence_matching_summary.csv"}
            if path.is_file() and path.name not in excluded_names and not any(part in excluded_parts for part in path.parts):
                print(path.relative_to(PROJECT_ROOT).as_posix())
        return 0
    raise AssertionError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    sys.exit(main())
