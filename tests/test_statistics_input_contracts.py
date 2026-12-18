"""Strict numeric JSON contracts for Statistics and probability operations."""
import unittest

from src.engines.statistics_engine import StatisticsEngine


class StatisticsInputContractTests(unittest.TestCase):
    def setUp(self):
        self.engine = StatisticsEngine()

    def test_descriptive_statistics_rejects_numeric_strings_and_objects(self):
        for bad in ("1", True, {"value": 1}, [2]):
            with self.subTest(value=bad):
                result = self.engine.execute("descriptive_statistics", {
                    "values": [1, bad, 3],
                })["result"]
                self.assertFalse(result["ok"], result)

    def test_probability_parameters_require_json_numbers(self):
        for bad in ("0.5", True, {"p": 0.5}):
            with self.subTest(value=bad):
                result = self.engine.execute("probability_distribution", {
                    "distribution": "binom",
                    "parameters": {"n": 10, "p": bad},
                    "operation": "pmf", "x": 5,
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "distribution_parameters_must_be_numeric")

    def test_probability_arguments_require_json_numbers(self):
        for bad in ("5", True, {"x": 5}):
            with self.subTest(value=bad):
                result = self.engine.execute("probability_distribution", {
                    "distribution": "norm", "parameters": {},
                    "operation": "cdf", "x": bad,
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "arguments_must_be_numeric")

    def test_probability_interval_rejects_boolean_confidence_level(self):
        result = self.engine.execute("probability_distribution", {
            "distribution": "norm", "parameters": {},
            "operation": "interval", "confidence_level": True,
        })["result"]
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["error"], "confidence_level_must_be_numeric")

    def test_one_sample_t_rejects_coerced_population_mean(self):
        result = self.engine.execute("one_sample_t_test", {
            "values": [1, 2, 3], "population_mean": "2",
        })["result"]
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["error"], "invalid_one_sample_t_test_inputs")

    def test_valid_numeric_probability_calculation_is_unchanged(self):
        result = self.engine.execute("probability_distribution", {
            "distribution": "binom", "parameters": {"n": 4, "p": 0.5},
            "operation": "pmf", "x": 2,
        })["result"]
        self.assertTrue(result["ok"], result)
        self.assertAlmostEqual(result["value"], 0.375, places=12)


if __name__ == "__main__":
    unittest.main()
