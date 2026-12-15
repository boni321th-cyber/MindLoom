import unittest

from src.engines.global_capabilities import execute_global_capability, _HANDLERS
from src.engines.question_router import _ENGINE_CONTRACTS


class GlobalCapabilityExecutorTests(unittest.TestCase):

    def test_every_routed_calculation_has_an_allowlisted_executor(self):
        for subject, contracts in _ENGINE_CONTRACTS.items():
            for capability in contracts:
                if capability != "domain_query":
                    with self.subTest(subject=subject, capability=capability):
                        self.assertIn(capability, _HANDLERS)

    def test_domain_calculations_route_only_to_neutral_capability_modules(self):
        for capability, handler in _HANDLERS.items():
            if capability == "linear_equation":
                continue
            with self.subTest(capability=capability):
                self.assertTrue(handler.capability_module.startswith("src.capabilities."))
                self.assertFalse(handler.capability_module.startswith("src.engines."))

    def test_linear_equation_uses_restricted_symbolic_solver(self):
        result = execute_global_capability("linear_equation", {"equation": "x + 2 = 5"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "executed")
        self.assertEqual(result["adapter_result"]["solutions"][0]["exact"], "3")

    def test_physics_kinematics_returns_checked_result(self):
        result = execute_global_capability(
            "linear_kinematics",
            {"initial_velocity_m_s": 2, "acceleration_m_s2": 3, "time_s": 4},
        )
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["adapter_result"]["final_velocity_m_s"], 14)
        self.assertAlmostEqual(result["adapter_result"]["displacement_m"], 32)


    def test_statistics_descriptive_summary_is_executable(self):
        result = execute_global_capability("descriptive_statistics", {"values": [1, 2, 2, 5]})
        self.assertTrue(result["ok"])
        self.assertEqual(result["adapter_result"]["mean"], 2.5)
        self.assertEqual(result["adapter_result"]["median"], 2.0)

    def test_geography_distance_is_executable(self):
        result = execute_global_capability(
            "great_circle_distance", {"lat1": 0, "lon1": 0, "lat2": 0, "lon2": 1}
        )
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["adapter_result"]["great_circle_distance_km"], 111.195, delta=0.2)

    def test_ict_base_conversion_is_executable(self):
        result = execute_global_capability(
            "base_conversion", {"value": "1010", "source_base": 2, "target_base": 16}
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["adapter_result"]["result"], "A")

    def test_biology_sequence_analysis_is_executable(self):
        result = execute_global_capability("dna_sequence_analysis", {"sequence": "ATGC"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["adapter_result"]["length_bases"], 4)
        self.assertEqual(result["adapter_result"]["reverse_complement"], "GCAT")

    def test_electronics_series_circuit_is_executable(self):
        result = execute_global_capability(
            "series_resistance", {"resistances_ohm": [10, 20], "voltage_v": 6}
        )
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["adapter_result"]["total_resistance_ohm"], 30)
        self.assertAlmostEqual(result["adapter_result"]["current_a"], 0.2)

    def test_economics_midpoint_elasticity_is_executable(self):
        result = execute_global_capability(
            "price_elasticity",
            {"quantity_initial": 10, "quantity_final": 8, "price_initial": 5, "price_final": 6},
        )
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["adapter_result"]["arc_price_elasticity"], -1.2222222222)

    def test_astronomy_distance_conversion_is_executable(self):
        result = execute_global_capability("distance_to_meters", {"value": 1, "unit": "km"})
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["adapter_result"]["meters"], 1000)

    def test_unknown_capability_is_not_dynamically_loaded(self):
        result = execute_global_capability("arbitrary_python", {"code": "print(1)"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "capability_not_implemented")

    def test_payload_size_is_bounded(self):
        result = execute_global_capability("linear_equation", {"equation": "x" * 13000})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "payload_too_large")

    def test_invalid_adapter_input_fails_closed(self):
        result = execute_global_capability("linear_equation", {"equation": "import os"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "execution_failed")


if __name__ == "__main__":
    unittest.main()
