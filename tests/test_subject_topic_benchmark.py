"""Offline integrity tests for the 25-subject live teaching benchmark."""
import unittest

from tests.subject_topic_benchmark import (
    ADDITIONAL_SUBJECT_CASES,
    TOPIC_CASES,
    assess_lesson_structure,
    human_review_template,
    validate_benchmark_coverage,
)
from src.engines.global_core import GlobalCore


class SubjectTopicBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.core = GlobalCore()
        self.cases = {**TOPIC_CASES, **ADDITIONAL_SUBJECT_CASES}

    def test_prompt_bank_covers_every_registered_engine(self):
        self.assertEqual(set(self.cases), set(self.core.subjects))
        self.assertEqual(len(self.cases), 25)
        self.assertEqual(sum(map(len, self.cases.values())), 190)
        self.assertEqual(validate_benchmark_coverage(self.core.subjects, self.cases), [])

    def test_coverage_validator_reports_missing_and_unregistered_subjects(self):
        result = validate_benchmark_coverage(
            ["biology", "physics"],
            {"biology": ["q1", "q2", "q3", "q4", "q5", "q6"],
             "music": ["q1", "q2", "q3", "q4", "q5", "q6"]},
        )
        self.assertIn("missing_subject:physics", result)
        self.assertIn("unregistered_subject:music", result)

    def test_coverage_validator_rejects_short_prompt_sets(self):
        result = validate_benchmark_coverage(
            ["biology"],
            {"biology": ["one", "two", "three", "four", "five"]},
        )
        self.assertIn("insufficient_prompt_coverage:biology", result)

    def test_coverage_validator_rejects_non_list_prompt_collection(self):
        result = validate_benchmark_coverage(["biology"], {"biology": "abcdef"})
        self.assertIn("invalid_prompt_collection:biology", result)

    def test_coverage_validator_rejects_oversized_prompt_text(self):
        prompts = ["x" * 1001, "q2", "q3", "q4", "q5", "q6"]
        result = validate_benchmark_coverage(["biology"], {"biology": prompts})
        self.assertIn("invalid_prompt_text:biology", result)

    def test_coverage_validator_rejects_empty_and_duplicate_prompts(self):
        result = validate_benchmark_coverage(
            ["biology"],
            {"biology": ["Explain cells", " explain CELLS ", "", "q4", "q5", "q6"]},
        )
        self.assertIn("invalid_prompt_text:biology", result)
        self.assertIn("duplicate_prompt:biology", result)

    def test_structure_assessor_accepts_complete_beginner_lesson_shape(self):
        lesson = {
            "title": "A complete lesson",
            "steps": [
                {"say": f"Step {index} explanation.", "draw": {
                    "type": "text", "content": f"Board explanation {index}."
                }}
                for index in range(7)
            ] + [{
                "say": "Can you explain the key idea?",
                "draw": {"type": "text", "content": "Practice: Can you explain the key idea?"}
            }],
        }
        result = assess_lesson_structure(lesson, "beginner")
        self.assertEqual(result["score"], 5)
        self.assertEqual(result["max_score"], 5)
        self.assertEqual(
            result["score_semantics"],
            "structure_only_not_factual_accuracy_or_learning_gain",
        )

    def test_structure_assessor_flags_missing_explanation_and_practice_question(self):
        lesson = {
            "title": "Incomplete",
            "steps": [{"say": " ", "draw": {"type": "text", "content": ""}}],
        }
        result = assess_lesson_structure(lesson, "advanced")
        self.assertFalse(result["checks"]["spoken_explanation_each_step"])
        self.assertFalse(result["checks"]["board_content_each_step"])
        self.assertFalse(result["checks"]["level_step_count"])
        self.assertFalse(result["checks"]["final_step_is_question"])

    def test_structure_assessor_rejects_unknown_level(self):
        with self.assertRaisesRegex(ValueError, "unsupported_level"):
            assess_lesson_structure({"title": "x", "steps": []}, "expert")

    def test_human_review_rubric_keeps_unreviewed_scores_unset(self):
        rubric = human_review_template()
        self.assertEqual(rubric["scale"], "0=unacceptable, 1=weak, 2=partial, 3=good, 4=excellent")
        self.assertEqual(rubric["rubric_version"], "2.0-learning-science")
        self.assertEqual(len(rubric["scores_0_to_4"]), 16)
        self.assertTrue(all(value is None for value in rubric["scores_0_to_4"].values()))
        self.assertEqual(set(rubric["scores_0_to_4"]), set(rubric["dimension_guidance"]))
        self.assertIn("after a delay", rubric["dimension_guidance"]["spaced_practice_design"])
        self.assertIn("retriev", rubric["dimension_guidance"]["active_recall"])
        self.assertIsNone(rubric["critical_error"])


if __name__ == "__main__":
    unittest.main()
