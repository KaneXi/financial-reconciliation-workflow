import csv
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from src.common.config import load_rules
from src.common.synthetic import generate_demo_data
from src.workflows.bank_tax_evidence_reconciliation.baseline import reconcile_baseline
from src.workflows.bank_tax_evidence_reconciliation.pipeline import run_bank_tax_evidence_reconciliation
from src.workflows.bank_tax_evidence_reconciliation.supplemental import assemble_supplemental_review
from src.workflows.transaction_pattern_analysis.pipeline import run_transaction_pattern_analysis


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class WorkflowTests(unittest.TestCase):
    def test_transaction_pattern_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data_dir = root / "data"
            output_dir = root / "output"
            generate_demo_data(data_dir)
            report = run_transaction_pattern_analysis(data_dir, output_dir)
            results = read_rows(output_dir / "transaction_pattern_results.csv")
            labels = {row["pattern_label"] for row in results}
            self.assertEqual(report["metrics"]["transaction_count"], 30)
            self.assertIn("duplicate_candidate", labels)
            self.assertIn("internal_transfer_candidate", labels)
            self.assertTrue((output_dir / "transaction_pattern_report.html").exists())
            html = (output_dir / "transaction_pattern_report.html").read_text(encoding="utf-8")
            self.assertIn(
                "The project does not provide tax, legal, accounting, regulatory, financial, or compliance advice.",
                html,
            )

    def test_baseline_conflict_routes_to_manual_review(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            generate_demo_data(data_dir)
            transactions = read_rows(data_dir / "bank_transactions.csv")
            evidence = read_rows(data_dir / "evidence_records.csv")
            results = reconcile_baseline(transactions, evidence, load_rules())
            conflicts = [row for row in results if row["evidence_status"] == "conflicting_evidence"]
            self.assertTrue(conflicts)
            self.assertTrue(all(row["review_status"] == "manual_review_required" for row in conflicts))

    def test_supplemental_review_does_not_mutate_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data_dir = root / "data"
            output_dir = root / "output"
            generate_demo_data(data_dir)
            run_bank_tax_evidence_reconciliation(data_dir, output_dir)
            baseline = read_rows(output_dir / "baseline_reconciliation_results.csv")
            reviewed = read_rows(data_dir / "reviewed_transactions.csv")
            before = deepcopy(baseline)
            supplemental = assemble_supplemental_review(baseline, reviewed)
            self.assertEqual(baseline, before)
            self.assertTrue(supplemental)
            self.assertTrue(all("appendix_note" in row for row in supplemental))
            self.assertTrue(
                all(
                    row["review_status"] == "manual_review_required"
                    for row in supplemental
                    if row["baseline_evidence_status"] == "conflicting_evidence"
                    or row["supplemental_evidence_status"] == "manual_review_required"
                )
            )
            corrected_demo = next(row for row in supplemental if row["record_id"] == "SYN-TXN-007")
            self.assertEqual(corrected_demo["review_status"], "manual_review_required")

    def test_bank_tax_report_has_approved_sections(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data_dir = root / "data"
            output_dir = root / "output"
            generate_demo_data(data_dir)
            run_bank_tax_evidence_reconciliation(data_dir, output_dir)
            html = (output_dir / "bank_tax_evidence_review_report.html").read_text(encoding="utf-8")
            required = [
                "Executive Summary",
                "Scope and Input Overview",
                "Baseline Reconciliation Findings",
                "Evidence Matching Results",
                "Discrepancy Summary",
                "Manual Review Queue",
                "Supplemental Evidence Review Appendix",
                "Methodology",
                "Limitations",
                "Disclaimer",
            ]
            self.assertTrue(all(section in html for section in required))
            self.assertIn(
                "The project does not provide tax, legal, accounting, regulatory, financial, or compliance advice.",
                html,
            )


if __name__ == "__main__":
    unittest.main()
