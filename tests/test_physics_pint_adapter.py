"""Real Pint adapter tests for the Physics subject engine."""
import unittest

from src.engines.physics_engine import PhysicsEngine


class PhysicsPintAdapterTests(unittest.TestCase):
    def setUp(self):
        self.engine = PhysicsEngine()

    def test_pint_converts_length_and_reports_dimensionality(self):
        result = self.engine.execute("unit_conversion", {
            "value": 1, "source_unit": "kilometer", "target_unit": "meter",
        })["result"]
        self.assertTrue(result["ok"])
        self.assertEqual(result["tool"], "Pint")
        self.assertAlmostEqual(result["converted_value"], 1000.0)
        self.assertEqual(result["dimensionality"], "[length]")

    def test_pint_rejects_incompatible_dimensions(self):
        result = self.engine.execute("unit_conversion", {
            "value": 1, "source_unit": "meter", "target_unit": "second",
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "incompatible_or_invalid_units")

    def test_pint_rejects_boolean_non_finite_and_overflowing_values(self):
        for value in (True, float("nan"), float("inf"), 10 ** 10000):
            with self.subTest(value=value):
                result = self.engine.execute("unit_conversion", {
                    "value": value, "source_unit": "meter", "target_unit": "centimeter",
                })["result"]
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], "value_must_be_finite_number")

    def test_pint_rejects_unbounded_or_missing_unit_strings(self):
        result = self.engine.execute("unit_conversion", {
            "value": 1, "source_unit": "m" * 81, "target_unit": "meter",
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "source_and_target_units_required")


if __name__ == "__main__":
    unittest.main()
