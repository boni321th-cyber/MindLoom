import math
import unittest

from src.engines.statistics_engine import StatisticsEngine


class ProbabilityDistributionTests(unittest.TestCase):
    def setUp(self):
        self.engine = StatisticsEngine()

    def run_distribution(self, name, params, operation="cdf", **kwargs):
        return self.engine.execute("probability_distribution", {
            "distribution": name, "parameters": params, "operation": operation, **kwargs
        })

    def test_all_supported_discrete_and_continuous_distributions(self):
        cases = {
            "bernoulli": {"p": 0.4},
            "binom": {"n": 12, "p": 0.3},
            "geom": {"p": 0.25},
            "poisson": {"mu": 3.5},
            "hypergeom": {"M": 40, "n": 12, "N": 8},
            "nbinom": {"n": 5, "p": 0.4},
            "uniform": {"loc": -2, "scale": 4},
            "norm": {"loc": 0, "scale": 1},
            "expon": {"loc": 0, "scale": 2},
            "gamma": {"a": 2.5, "scale": 1.2},
            "beta": {"a": 2, "b": 5},
            "lognorm": {"s": 0.5},
            "weibull_min": {"c": 1.5},
            "chi2": {"df": 5},
            "t": {"df": 10},
            "f": {"dfn": 5, "dfd": 12},
        }
        for name, params in cases.items():
            with self.subTest(distribution=name):
                result = self.run_distribution(name, params, x=0.5)
                self.assertTrue(result["ok"], result)
                self.assertTrue(0 <= result["result"]["value"] <= 1)
                self.assertEqual(result["result"]["distribution"], name)

    def test_pdf_pmf_cdf_survival_quantile_and_moments(self):
        self.assertAlmostEqual(self.run_distribution("norm", {}, "pdf", x=0)["result"]["value"],
                               1 / math.sqrt(2 * math.pi), places=7)
        self.assertAlmostEqual(self.run_distribution("binom", {"n": 4, "p": 0.5},
                               "pmf", x=2)["result"]["value"], 0.375, places=7)
        self.assertAlmostEqual(self.run_distribution("norm", {}, "cdf", x=0)["result"]["value"],
                               0.5, places=7)
        self.assertAlmostEqual(self.run_distribution("norm", {}, "sf", x=0)["result"]["value"],
                               0.5, places=7)
        self.assertAlmostEqual(self.run_distribution("norm", {}, "ppf", q=0.5)["result"]["value"],
                               0, places=7)
        moments = self.run_distribution("binom", {"n": 10, "p": 0.2}, "stats")
        self.assertAlmostEqual(moments["result"]["moments"]["mean"], 2, places=7)
        interval = self.run_distribution("norm", {}, "interval", confidence_level=0.95)
        self.assertAlmostEqual(interval["result"]["interval"]["low"], -1.9599639845, places=5)

    def test_vector_inputs_and_discrete_density_alias(self):
        result = self.run_distribution("binom", {"n": 3, "p": 0.5}, "pdf", x=[0, 1, 2, 3])
        for actual, expected in zip(result["result"]["value"], [0.125, 0.375, 0.375, 0.125]):
            self.assertAlmostEqual(actual, expected, places=12)

    def test_discrete_parameter_schema_rejects_scale_but_allows_location(self):
        invalid = self.run_distribution("binom", {"n": 4, "p": 0.5, "scale": 2}, "pmf", x=2)
        self.assertFalse(invalid["result"]["ok"], invalid)
        self.assertEqual(invalid["result"]["error"], "invalid_distribution_parameters")
        shifted = self.run_distribution("binom", {"n": 4, "p": 0.5, "loc": 2}, "pmf", x=4)
        self.assertTrue(shifted["result"]["ok"], shifted)
        self.assertAlmostEqual(shifted["result"]["value"], 0.375, places=12)

    def test_binomial_pmf_sums_to_one_and_cdf_is_monotonic(self):
        parameters = {"n": 12, "p": 0.37}
        pmf = self.run_distribution("binom", parameters, "pmf", x=list(range(13)))
        self.assertTrue(pmf["result"]["ok"], pmf)
        self.assertAlmostEqual(sum(pmf["result"]["value"]), 1.0, places=12)
        cdf = self.run_distribution("binom", parameters, "cdf", x=list(range(13)))
        self.assertTrue(cdf["result"]["ok"], cdf)
        values = cdf["result"]["value"]
        self.assertTrue(all(left <= right for left, right in zip(values, values[1:])))
        self.assertAlmostEqual(values[-1], 1.0, places=12)

    def test_normal_cdf_survival_symmetry_and_quantile_round_trip(self):
        for value in (-3, -1, 0, 0.5, 2, 4):
            with self.subTest(value=value):
                cdf = self.run_distribution("norm", {}, "cdf", x=value)["result"]["value"]
                survival = self.run_distribution("norm", {}, "sf", x=value)["result"]["value"]
                opposite = self.run_distribution("norm", {}, "cdf", x=-value)["result"]["value"]
                self.assertAlmostEqual(cdf + survival, 1.0, places=12)
                self.assertAlmostEqual(cdf, 1.0 - opposite, places=12)
        for quantile in (0.01, 0.1, 0.5, 0.9, 0.99):
            with self.subTest(quantile=quantile):
                x = self.run_distribution("norm", {}, "ppf", q=quantile)["result"]["value"]
                recovered = self.run_distribution("norm", {}, "cdf", x=x)["result"]["value"]
                self.assertAlmostEqual(recovered, quantile, places=12)

    def test_validation_and_domain_boundaries(self):
        self.assertEqual(self.run_distribution("norm", {"scale": 0}, x=0)["result"]["error"],
                         "scale_must_be_positive")
        self.assertEqual(self.run_distribution("binom", {"n": 2.5, "p": 0.4}, x=1)["result"]["error"],
                         "parameter_must_be_valid_integer")
        self.assertEqual(self.run_distribution("norm", {}, "ppf", q=1.2)["result"]["error"],
                         "quantile_probability_out_of_range")
        self.assertEqual(self.run_distribution("norm", {}, "pmf", x=0)["result"]["error"],
                         "pmf_requires_discrete_distribution")
        self.assertEqual(self.run_distribution("not_a_distribution", {}, x=0)["result"]["error"],
                         "unsupported_probability_distribution")
        self.assertTrue(self.run_distribution("bernoulli", {"p": 0}, "pmf", x=0)["ok"])


class HypothesisTestCoverage(unittest.TestCase):
    def setUp(self):
        self.engine = StatisticsEngine()

    def run_test(self, test, **kwargs):
        return self.engine.execute("hypothesis_test", {"test": test, **kwargs})

    def assert_valid_test(self, result):
        self.assertTrue(result["ok"], result)
        self.assertTrue(0 <= result["result"]["p_value"] <= 1)
        self.assertIn("not the probability that the null hypothesis is true",
                      result["result"]["interpretation"])

    def test_standalone_and_composite_one_sample_t_share_the_same_result(self):
        values = [2.1, 2.8, 3.4, 4.2, 5.5, 6.0]
        parameters = {
            "values": values,
            "population_mean": 3.0,
            "alternative": "two-sided",
            "confidence_level": 0.9,
        }
        standalone = self.engine.execute(
            "one_sample_t_test", parameters
        )["result"]
        composite = self.run_test("one_sample_t", **parameters)["result"]

        self.assertTrue(standalone["ok"], standalone)
        self.assertTrue(composite["ok"], composite)
        self.assertAlmostEqual(standalone["t_statistic"], composite["statistic"])
        self.assertAlmostEqual(standalone["p_value"], composite["p_value"])
        self.assertAlmostEqual(
            standalone["confidence_interval"]["low"],
            composite["confidence_interval"]["low"],
        )
        self.assertAlmostEqual(
            standalone["confidence_interval"]["high"],
            composite["confidence_interval"]["high"],
        )

    def test_all_hypothesis_test_families(self):
        cases = [
            ("one_sample_t", {"values": [2, 3, 4, 5, 6], "population_mean": 3}),
            ("independent_t", {"sample_a": [1, 2, 3, 4], "sample_b": [5, 6, 7, 8]}),
            ("paired_t", {"sample_a": [2, 4, 6, 8], "sample_b": [1, 2, 4, 5]}),
            ("mann_whitney", {"sample_a": [1, 2, 3], "sample_b": [4, 5, 6]}),
            ("wilcoxon", {"sample_a": [2, 4, 6, 8], "sample_b": [1, 2, 4, 5]}),
            ("one_way_anova", {"groups": [[1, 2, 3], [4, 5, 6], [7, 8, 9]]}),
            ("kruskal_wallis", {"groups": [[1, 2, 3], [4, 5, 6], [7, 8, 9]]}),
            ("shapiro_wilk", {"values": [1.1, 1.4, 1.8, 2.0, 2.2, 2.5, 2.8]}),
            ("chi_square_gof", {"observed": [20, 30, 50], "expected": [25, 25, 50]}),
            ("chi_square_independence", {"contingency": [[10, 20], [20, 10]]}),
            ("fisher_exact", {"contingency": [[1, 9], [11, 3]]}),
            ("binomial_exact", {"successes": 7, "trials": 10, "null_probability": 0.5}),
        ]
        for test, payload in cases:
            with self.subTest(test=test):
                self.assert_valid_test(self.run_test(test, **payload))

    def test_three_alternative_hypotheses(self):
        for alternative in ("two-sided", "less", "greater"):
            with self.subTest(alternative=alternative):
                result = self.run_test("one_sample_t", values=[1, 2, 3, 4],
                                       population_mean=2, alternative=alternative)
                self.assert_valid_test(result)

    def test_rejects_invalid_samples_and_options(self):
        self.assertEqual(self.run_test("paired_t", sample_a=[1, 2], sample_b=[1])["result"]["error"],
                         "invalid_hypothesis_test_inputs")
        self.assertEqual(self.run_test("shapiro_wilk", values=[1, 2])["result"]["error"],
                         "invalid_hypothesis_test_inputs")
        self.assertEqual(self.run_test("fisher_exact", contingency=[[1, 2, 3], [4, 5, 6]])["result"]["error"],
                         "invalid_hypothesis_test_inputs")
        self.assertEqual(self.run_test("one_sample_t", values=[1, 2], population_mean=1,
                                       alternative="up")["result"]["error"], "invalid_alternative")


if __name__ == "__main__":
    unittest.main()
