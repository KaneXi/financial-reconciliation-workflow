import unittest

from src.common.config import load_schema
from src.common.schema import EVIDENCE_STATES, PATTERN_LABELS, REVIEW_STATES


class SchemaTests(unittest.TestCase):
    def test_canonical_schema_uses_neutral_states(self) -> None:
        schema = load_schema()
        labels = schema["neutral_labels"]
        self.assertEqual(set(labels["evidence_states"]), EVIDENCE_STATES)
        self.assertEqual(set(labels["review_states"]), REVIEW_STATES)
        self.assertEqual(set(labels["candidate_labels"]), PATTERN_LABELS)

    def test_supplemental_inputs_are_explicit(self) -> None:
        schema = load_schema()
        self.assertEqual(schema["datasets"]["reviewed_transactions"]["filename"], "reviewed_transactions.csv")
        self.assertEqual(schema["datasets"]["period_reconciliation_reference"]["filename"], "period_reconciliation_reference.csv")


if __name__ == "__main__":
    unittest.main()

