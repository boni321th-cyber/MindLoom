"""Economics input-contract and numerical-stability regression tests."""
import unittest

from src.engines.economics_engine import EconomicsEngine


class EconomicsEngineRegressionTests(unittest.TestCase):
    def setUp(self):
        self.engine = EconomicsEngine()

    def test_equilibrium_rejects_string_and_boolean_measurements(self):
        base = {
            "demand_intercept": 100,
            "demand_slope": 2,
            "supply_intercept": 10,
            "supply_slope": 3,
        }
        for field, value in (("demand_intercept", "100"), ("supply_slope", True)):
            payload = {**base, field: value}
            with self.subTest(field=field, value=value):
                result = self.engine.execute("market_equilibrium", payload)["result"]
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], "invalid_linear_demand_supply_parameters")

    def test_equilibrium_rejects_overflowed_denominator_instead_of_returning_zero_price(self):
        result = self.engine.execute("market_equilibrium", {
            "demand_intercept": 1e308,
            "demand_slope": 1e308,
            "supply_intercept": 0.0,
            "supply_slope": 1e308,
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "invalid_linear_demand_supply_parameters")

    def test_equilibrium_contains_unrepresentable_integer_conversion(self):
        result = self.engine.execute("market_equilibrium", {
            "demand_intercept": 10 ** 10000,
            "demand_slope": 2,
            "supply_intercept": 10,
            "supply_slope": 3,
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "invalid_linear_demand_supply_parameters")

    def test_arc_elasticity_uses_overflow_safe_midpoints(self):
        result = self.engine.execute("price_elasticity", {
            "quantity_initial": 1e308,
            "quantity_final": 1e308,
            "price_initial": 1e308,
            "price_final": 5e307,
        })["result"]
        self.assertTrue(result["ok"], result)
        self.assertAlmostEqual(result["arc_price_elasticity"], 0.0)
        self.assertEqual(result["classification"], "inelastic")

    def test_elasticity_rejects_coerced_measurements_and_huge_integer(self):
        base = {
            "quantity_initial": 10,
            "quantity_final": 8,
            "price_initial": 2,
            "price_final": 3,
        }
        for field, value in (("quantity_initial", "10"), ("price_final", True),
                             ("quantity_final", 10 ** 10000)):
            with self.subTest(field=field, value_type=type(value).__name__):
                result = self.engine.execute("price_elasticity", {**base, field: value})["result"]
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], "invalid_positive_price_quantity_inputs")


if __name__ == "__main__":
    unittest.main()
