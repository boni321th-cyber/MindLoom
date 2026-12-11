import unittest

from src.engines.subject_lesson import (
    economics_lesson,
    ict_lesson,
    statistics_lesson,
)


class SubjectLessonTests(unittest.TestCase):
    def test_ict_binary_conversion_lesson(self):
        lesson = ict_lesson("Number system", "beginner")
        self.assertIsNotNone(lesson)
        self.assertEqual(lesson["_model"], "MindLoom subject templates (rule-based)")
        self.assertTrue(any("১১০১₂" in step["draw"]["content"] for step in lesson["steps"]))

    def test_economics_demand_supply_lesson(self):
        lesson = economics_lesson("চাহিদা ও যোগান", "beginner")
        self.assertIsNotNone(lesson)
        self.assertTrue(any("চাহিদার পরিমাণ = যোগানের পরিমাণ" in step["draw"]["content"] for step in lesson["steps"]))

    def test_statistics_mean_lesson(self):
        lesson = statistics_lesson("গাণিতিক গড়", "beginner")
        self.assertIsNotNone(lesson)
        self.assertTrue(any("গাণিতিক গড় = ৭" in step["draw"]["content"] for step in lesson["steps"]))

    def test_unknown_topics_are_not_filled_with_generic_templates(self):
        self.assertIsNone(ict_lesson("Artificial intelligence"))
        self.assertIsNone(economics_lesson("Inflation"))
        self.assertIsNone(statistics_lesson("Probability"))


if __name__ == "__main__":
    unittest.main()
