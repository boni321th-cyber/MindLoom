import json
import unittest
from pathlib import Path

from benchmarks.dataset_validation import validate_dataset


DATASET = json.loads(Path(__file__).resolve().parents[1].joinpath("benchmarks", "complex_topics.json").read_text(encoding="utf-8"))


class ComplexBenchmarkDatasetTests(unittest.TestCase):
    def test_live_dataset_has_100_unique_cases_and_expected_subject_coverage(self):
        result = validate_dataset(DATASET)
        self.assertEqual(result["case_count"], 100)
        self.assertEqual(result["duplicate_prompts"], 0)
        self.assertEqual(result["subject_distribution"], {
            "mathematics": 34,
            "physics": 33,
            "chemistry": 33,
        })

    def test_duplicate_prompt_is_rejected(self):
        cases = [dict(item) for item in DATASET]
        cases[1]["prompt"] = cases[0]["prompt"]
        with self.assertRaisesRegex(ValueError, "Duplicate prompts"):
            validate_dataset(cases)

    def test_missing_required_concept_is_rejected(self):
        cases = [dict(item) for item in DATASET]
        cases[0]["required"] = []
        with self.assertRaisesRegex(ValueError, "required concept"):
            validate_dataset(cases)

    def test_wrong_subject_distribution_is_rejected(self):
        cases = [dict(item) for item in DATASET]
        cases[0]["subject"] = "biology"
        with self.assertRaisesRegex(ValueError, "unsupported benchmark subject|distribution mismatch"):
            validate_dataset(cases)


if __name__ == "__main__":
    unittest.main()
