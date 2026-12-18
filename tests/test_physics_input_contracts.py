"""Strict numeric measurement contracts for the Physics engine."""
import unittest

from src.engines.physics_engine import PhysicsEngine


class PhysicsInputContractTests(unittest.TestCase):
    def setUp(self):
        self.engine = PhysicsEngine()

    def test_projectile_motion_rejects_coerced_measurements(self):
        for value in ("20", True, {"speed": 20}, float("nan"), float("inf")):
            with self.subTest(value=value):
                result = self.engine.execute("projectile_motion", {
                    "speed_m_s": value, "angle_deg": 45,
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "invalid_projectile_inputs")

    def test_kinematics_rejects_coerced_measurements(self):
        for value in ("2", False, [2], float("nan")):
            with self.subTest(value=value):
                result = self.engine.execute("linear_kinematics", {
                    "initial_velocity_m_s": 2,
                    "acceleration_m_s2": value,
                    "time_s": 4,
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "invalid_kinematics_inputs")

    def test_work_energy_rejects_coerced_measurements(self):
        for value in ("10", True, {"force": 10}, float("inf")):
            with self.subTest(value=value):
                result = self.engine.execute("work_and_energy", {
                    "force_n": value, "displacement_m": 5,
                    "mass_kg": 2, "speed_m_s": 3,
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "invalid_work_energy_inputs")

    def test_valid_numeric_measurements_preserve_existing_results(self):
        projectile = self.engine.execute("projectile_motion", {
            "speed_m_s": 20, "angle_deg": 45,
        })["result"]
        kinematics = self.engine.execute("linear_kinematics", {
            "initial_velocity_m_s": 2, "acceleration_m_s2": 3, "time_s": 4,
        })["result"]
        energy = self.engine.execute("work_and_energy", {
            "force_n": 10, "displacement_m": 5,
            "mass_kg": 2, "speed_m_s": 3,
        })["result"]
        self.assertTrue(projectile["ok"], projectile)
        self.assertTrue(kinematics["ok"], kinematics)
        self.assertTrue(energy["ok"], energy)
        self.assertAlmostEqual(kinematics["final_velocity_m_s"], 14)
        self.assertAlmostEqual(kinematics["displacement_m"], 32)
        self.assertAlmostEqual(energy["work_j"], 50)
        self.assertAlmostEqual(energy["kinetic_energy_j"], 9)


if __name__ == "__main__":
    unittest.main()
