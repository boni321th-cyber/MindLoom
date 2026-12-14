import unittest

from src.engines.global_capabilities import execute_global_capability


class GlobalCapabilityExecutorTests(unittest.TestCase):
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
