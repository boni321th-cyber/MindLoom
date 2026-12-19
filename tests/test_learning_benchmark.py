import unittest

from src.engines.global_core import GlobalCore
from tests.subject_topic_benchmark import (
    ADDITIONAL_SUBJECT_CASES, TOPIC_CASES, assess_lesson_structure, human_review_template,
)


def lesson(step_count, final_question=True):
    steps = [
        {"say": f"Explain concept step {i}.", "draw": {"type": "text", "content": f"Board note {i}"}}
        for i in range(step_count)
    ]
    if final_question:
        steps[-1]["say"] = "What would you try next?"
    return {"title": "Test lesson", "steps": steps}


class LearningBenchmarkRubricTests(unittest.TestCase):
    def test_beginner_structure_passes_all_mechanical_checks(self):
        result = assess_lesson_structure(lesson(8), "beginner")
        self.assertEqual(result["score"], 5)
        self.assertEqual(result["max_score"], 5)
        self.assertIn("not_factual_accuracy", result["score_semantics"])

    def test_level_step_count_is_checked_separately(self):
        result = assess_lesson_structure(lesson(8), "advanced")
        self.assertFalse(result["checks"]["level_step_count"])
        self.assertLess(result["score"], result["max_score"])

    def test_missing_board_and_practice_question_are_detected(self):
        sample = lesson(6, final_question=False)
        sample["steps"][2]["draw"]["content"] = ""
        result = assess_lesson_structure(sample, "intermediate")
        self.assertFalse(result["checks"]["board_content_each_step"])
        self.assertFalse(result["checks"]["final_step_is_question"])

    def test_prompt_coverage_matches_all_registered_subject_engines(self):
        core = GlobalCore()
        all_cases = {**TOPIC_CASES, **ADDITIONAL_SUBJECT_CASES}
        self.assertEqual(set(all_cases), set(core.subjects))
        self.assertEqual(len(all_cases), 25)
        self.assertEqual(sum(map(len, all_cases.values())), 190)
        self.assertTrue(all(len(cases) >= 6 for cases in all_cases.values()))
        self.assertEqual(sum(len(set(cases)) for cases in all_cases.values()), 190)
        self.assertEqual(set(TOPIC_CASES).intersection(ADDITIONAL_SUBJECT_CASES), set())
        self.assertTrue(all(len(cases) == 10 for cases in TOPIC_CASES.values()))
        self.assertTrue(all(len(cases) == 6 for cases in ADDITIONAL_SUBJECT_CASES.values()))

    def test_malformed_lesson_shapes_fail_checks_without_crashing(self):
        malformed_lessons = (
            None, {}, {"title": "x", "steps": "not-a-list"},
            {"title": "x", "steps": [None]},
            {"title": "x", "steps": [{"say": "x", "draw": "bad"}]},
        )
        for malformed in malformed_lessons:
            result = assess_lesson_structure(malformed, "intermediate")
            self.assertEqual(result["max_score"], 5)
            self.assertIsInstance(result["checks"], dict)

    def test_unknown_level_is_rejected_explicitly(self):
        with self.assertRaisesRegex(ValueError, "unsupported_level"):
            assess_lesson_structure(lesson(6), "expert")

    def test_human_rubric_has_sixteen_unscored_dimensions(self):
        rubric = human_review_template()
        self.assertEqual(len(rubric["scores_0_to_4"]), 16)
        self.assertTrue(all(value is None for value in rubric["scores_0_to_4"].values()))
        self.assertEqual(set(rubric["scores_0_to_4"]), set(rubric["dimension_guidance"]))
        self.assertEqual(rubric["rubric_version"], "2.0-learning-science")


if __name__ == "__main__":
    unittest.main()
