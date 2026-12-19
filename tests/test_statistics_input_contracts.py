import math
"""Strict numeric JSON contracts for Statistics and probability operations."""
import unittest

from src.engines.statistics_engine import StatisticsEngine


class StatisticsInputContractTests(unittest.TestCase):
    def setUp(self):
        self.engine = StatisticsEngine()


    def test_pearson_correlation_is_stable_for_extreme_scales(self):
        for scale in (1e150, 1e-150):
            with self.subTest(scale=scale):
                result = self.engine.execute("pearson_correlation", {
                    "x": [scale, 2 * scale, 3 * scale],
                    "y": [3 * scale, 2 * scale, scale],
                })["result"]
                self.assertTrue(result["ok"], result)
                self.assertAlmostEqual(result["pearson_r"], -1.0, places=12)
                self.assertTrue(math.isfinite(result["population_covariance"]))

    def test_descriptive_variance_avoids_intermediate_square_overflow(self):
        scale = 1e154
        result = self.engine.execute("descriptive_statistics", {
            "values": [scale, 2 * scale, 3 * scale],
        })["result"]
        self.assertTrue(result["ok"], result)
        self.assertTrue(math.isfinite(result["population_variance"]))
        self.assertAlmostEqual(
            result["population_variance"] / (scale * scale),
            2 / 3,
            places=12,
        )

    def test_descriptive_statistics_does_not_silently_underflow_variance(self):
        scale = 1e-200
        result = self.engine.execute("descriptive_statistics", {
            "values": [scale, 2 * scale, 3 * scale],
        })["result"]
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["error"], "variance_below_finite_numeric_precision")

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

    def test_probability_operation_requires_text(self):
        result = self.engine.execute("probability_distribution", {
            "distribution": "norm", "parameters": {}, "operation": {"name": "cdf"}, "x": 0,
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "operation_must_be_text")

    def test_hypothesis_fisher_counts_reject_numeric_strings_and_booleans(self):
        for bad in ("1", True, 1.5):
            with self.subTest(value=bad):
                result = self.engine.execute("hypothesis_test", {
                    "test": "fisher_exact",
                    "contingency": [[bad, 2], [3, 4]],
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "invalid_hypothesis_test_inputs")

    def test_binomial_exact_rejects_coerced_null_probability(self):
        for bad in ("0.5", True, {"p": 0.5}):
            with self.subTest(value=bad):
                result = self.engine.execute("hypothesis_test", {
                    "test": "binomial_exact", "trials": 10, "successes": 5,
                    "null_probability": bad,
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "invalid_hypothesis_test_inputs")

    def test_hypothesis_test_options_require_text_and_numeric_confidence(self):
        for payload in (
            {"test": {"name": "one_sample_t"}, "values": [1, 2, 3], "population_mean": 2},
            {"test": "one_sample_t", "values": [1, 2, 3], "population_mean": 2,
             "alternative": ["greater"]},
            {"test": "independent_t", "sample_a": [1, 2, 3], "sample_b": [2, 3, 4],
             "confidence_level": "0.95"},
            {"test": "independent_t", "sample_a": [1, 2, 3], "sample_b": [2, 3, 4],
             "confidence_level": True},
        ):
            with self.subTest(payload=payload):
                result = self.engine.execute("hypothesis_test", payload)["result"]
                self.assertFalse(result["ok"], result)

    def test_valid_numeric_probability_calculation_is_unchanged(self):
        result = self.engine.execute("probability_distribution", {
            "distribution": "binom", "parameters": {"n": 4, "p": 0.5},
            "operation": "pmf", "x": 2,
        })["result"]
        self.assertTrue(result["ok"], result)
        self.assertAlmostEqual(result["value"], 0.375, places=12)


if __name__ == "__main__":
    unittest.main()
