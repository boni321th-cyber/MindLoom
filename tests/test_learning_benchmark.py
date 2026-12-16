import unittest

from tests.subject_topic_benchmark import assess_lesson_structure, human_review_template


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

    def test_human_rubric_has_ten_unscored_dimensions(self):
        rubric = human_review_template()
        self.assertEqual(len(rubric["scores_0_to_4"]), 10)
        self.assertTrue(all(value is None for value in rubric["scores_0_to_4"].values()))


if __name__ == "__main__":
    unittest.main()
