import unittest

from src.engines.statistics_lesson import statistics_lesson


class StatisticsLessonsTests(unittest.TestCase):
    def test_mean_bengali_digits(self):
        lesson = statistics_lesson("গাণিতিক গড় ২, ৪, ৭")
        self.assertIn("৪.৩৩৩৩", " ".join(step["text"] for step in lesson["steps"]))

    def test_median_odd_and_even(self):
        odd = statistics_lesson("মধ্যক ৯, ১, ৫")
        even = statistics_lesson("median 1, 3, 5, 7")
        self.assertIn("৫", " ".join(step["text"] for step in odd["steps"]))
        self.assertIn("৪", " ".join(step["text"] for step in even["steps"]))

    def test_mode_and_no_mode(self):
        mode = statistics_lesson("প্রচুরক ১, ২, ২, ৩")
        self.assertIn("২", " ".join(step["text"] for step in mode["steps"]))
        self.assertIsNone(statistics_lesson("mode 1, 2, 3"))

    def test_population_variance_and_std(self):
        variance = statistics_lesson("variance 2, 4, 6")
        std = statistics_lesson("standard deviation 2, 4, 6")
        self.assertIn("২.৬৬৬৭", " ".join(step["text"] for step in variance["steps"]))
        self.assertIn("১.৬৩৩", " ".join(step["text"] for step in std["steps"]))

    def test_invalid_or_unlabelled_data_rejected(self):
        self.assertIsNone(statistics_lesson("2, 4, 6"))
        self.assertIsNone(statistics_lesson("median 1"))
        self.assertIsNone(statistics_lesson("median " + ", ".join(map(str, range(21)))))

    def test_level_and_step_contract(self):
        lesson = statistics_lesson("mean 1, 2, 3", "advanced")
        self.assertEqual(lesson["_level"], "advanced")
        self.assertTrue(all({"say", "text", "prev", "note", "graph", "hold", "answers", "more"} <= set(step) for step in lesson["steps"]))


if __name__ == "__main__":
    unittest.main()
