import tempfile
import unittest
from pathlib import Path

from src.common.schema import validate_csv
from src.common.synthetic import generate_demo_data


class SyntheticDataTests(unittest.TestCase):
    def test_generation_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "first"
            second = root / "second"
            generate_demo_data(first)
            generate_demo_data(second)
            first_files = {path.name: path.read_bytes() for path in first.iterdir()}
            second_files = {path.name: path.read_bytes() for path in second.iterdir()}
            self.assertEqual(first_files, second_files)

    def test_inputs_match_canonical_schema(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generate_demo_data(root)
            datasets = {
                "bank_transactions": "bank_transactions.csv",
                "evidence_records": "evidence_records.csv",
                "period_reconciliation_reference": "period_reconciliation_reference.csv",
                "reviewed_transactions": "reviewed_transactions.csv",
            }
            for dataset, filename in datasets.items():
                self.assertTrue(validate_csv(dataset, root / filename))

    def test_identifiers_are_explicit(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generate_demo_data(root)
            rows = validate_csv("bank_transactions", root / "bank_transactions.csv")
            self.assertTrue(all(row["record_id"].startswith("SYN-") for row in rows))
            self.assertTrue(all(row["account_id"].startswith("SYN-") for row in rows))
            self.assertTrue(all(row["counterparty_name"].startswith("Synthetic ") for row in rows))


if __name__ == "__main__":
    unittest.main()

