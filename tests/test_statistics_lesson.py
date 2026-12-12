import unittest
from src.engines.statistics_lesson import statistics_lesson


class StatisticsLessonsTests(unittest.TestCase):
    def texts(self, topic):
        lesson = statistics_lesson(topic)
        self.assertIsNotNone(lesson)
        return " ".join(step["text"] for step in lesson["steps"])

    def test_population_and_sample_statistics(self):
        self.assertIn("২.৬৬৬৭", self.texts("population variance 2, 4, 6"))
        self.assertIn("২", self.texts("sample variance 2, 4, 6"))
        self.assertIn("১.৪১৪২", self.texts("sample standard deviation 2, 4, 6"))

    def test_frequency_table(self):
        text = self.texts("frequency table 2, 2, 3, 4, 4, 4")
        self.assertIn("৩ | ১", text)
        self.assertIn("৪ | ৩", text)

    def test_grouped_data_mean(self):
        text = self.texts("grouped data 0-10:2, 10-20:3")
        self.assertIn("১৩", text)
        self.assertIn("Σf", text)

    def test_mean_median_mode_and_bengali_digits(self):
        self.assertIn("৪.৩৩৩৩", self.texts("গাণিতিক গড় ২, ৪, ৭"))
        self.assertIn("৫", self.texts("মধ্যক ৯, ১, ৫"))
        self.assertIn("২", self.texts("প্রচুরক ১, ২, ২, ৩"))

    def test_invalid_inputs_rejected(self):
        self.assertIsNone(statistics_lesson("unknown 1, 2, 3"))
        self.assertIsNone(statistics_lesson("sample variance 5"))
        self.assertIsNone(statistics_lesson("grouped data 10-0:3, 20-30:2"))
        self.assertIsNone(statistics_lesson("mode 1, 2, 3"))

    def test_lesson_contract(self):
        lesson = statistics_lesson("mean 1, 2, 3", "advanced")
        self.assertEqual(lesson["_level"], "advanced")
        required = {"say", "text", "prev", "note", "graph", "hold", "answers", "more"}
        self.assertTrue(all(required <= set(step) for step in lesson["steps"]))


if __name__ == "__main__":
    unittest.main()
