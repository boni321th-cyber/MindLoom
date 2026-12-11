import unittest

from src.engines.statistics_lesson import arithmetic_mean_lesson


class ArithmeticMeanLessonTests(unittest.TestCase):
    def test_bengali_digits(self):
        lesson = arithmetic_mean_lesson("২, ৪, ৭")
        self.assertIsNotNone(lesson)
        self.assertIn("গাণিতিক গড়: ২, ৪, ৭", lesson["title"])
        self.assertTrue(any("১৩ ÷ ৩ = ৪.৩৩৩৩" in step["text"] for step in lesson["steps"]))

    def test_english_digits(self):
        lesson = arithmetic_mean_lesson("2, 4, 6, 8")
        self.assertIsNotNone(lesson)
        self.assertTrue(any("20 ÷ 4 = 5" in step["text"] for step in lesson["steps"]))

    def test_default_mean_topic_uses_labelled_example(self):
        lesson = arithmetic_mean_lesson("গাণিতিক গড় (Arithmetic Mean)")
        self.assertIsNotNone(lesson)
        self.assertIn("২, ৪, ৭", lesson["title"])
        self.assertTrue(any("১৩ ÷ ৩" in step["text"] for step in lesson["steps"]))

    def test_rejects_too_few_or_too_many_values(self):
        self.assertIsNone(arithmetic_mean_lesson("7"))
        self.assertIsNone(arithmetic_mean_lesson("1, 2, 3, 4, 5, 6"))

    def test_rejects_unrelated_topic_without_numbers(self):
        self.assertIsNone(arithmetic_mean_lesson("সম্ভাবনা"))

    def test_level_is_preserved(self):
        lesson = arithmetic_mean_lesson("1, 2, 3", "advanced")
        self.assertEqual(lesson["_level"], "advanced")
        self.assertEqual(lesson["_model"], "Python arithmetic (deterministic)")


if __name__ == "__main__":
    unittest.main()
