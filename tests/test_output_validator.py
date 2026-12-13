import unittest
from src.engines.engine_registry import EngineCapability, EngineRegistry
from src.engines.execution_orchestrator import ExecutionOrchestrator
from src.engines.output_validator import EngineOutputValidator


class EngineOutputValidatorTests(unittest.TestCase):
    def setUp(self): self.validator = EngineOutputValidator()
    def test_arithmetic_recomputed(self):
        result = self.validator.validate("safe_arithmetic", {"ok": True, "expression": "12 * 3", "value": 36})
        self.assertEqual(result["status"], "ready_with_checks")
        self.assertIn("arithmetic_recomputed", result["checks"])
        self.assertFalse(result["independent_truth_verification"])
    def test_wrong_arithmetic_blocked(self):
        result = self.validator.validate("safe_arithmetic", {"ok": True, "expression": "12 * 3", "value": 37})
        self.assertEqual(result["status"], "blocked_invalid_output")
        self.assertFalse(result["display_allowed"])
    def test_nonfinite_arithmetic_blocked(self):
        result = self.validator.validate("safe_arithmetic", {"ok": True, "expression": "1 / 0", "value": float("inf")})
        self.assertFalse(result["display_allowed"])
    def test_symbolic_shape_passes_without_truth_claim(self):
        result = self.validator.validate("symbolic_math", {"ok": True, "status": "solved", "equation": "x = 2",
            "solutions": [{"exact": "2", "decimal": "2.000000000"}], "verification": "Substitution residual is zero."})
        self.assertEqual(result["status"], "ready_with_checks")
        self.assertFalse(result["independent_truth_verification"])
    def test_malformed_symbolic_solution_blocked(self):
        result = self.validator.validate("symbolic_math", {"ok": True, "status": "solved", "equation": "x = 2",
            "solutions": [{"exact": "bad", "decimal": "NaN"}], "verification": "checked"})
        self.assertEqual(result["status"], "blocked_invalid_output")
    def test_invalid_graph_plot_blocked(self):
        result = self.validator.validate("graph_engine", {"ok": True,
            "steps": [{"say": "graph", "graph": {"xs": [0, 1], "ys": [0]}}]})
        self.assertFalse(result["display_allowed"])
    def test_subject_engine_output_is_bounded_and_marked_for_review(self):
        result = self.validator.validate("linear_kinematics", {
            "ok": True, "final_velocity_m_s": 12.0, "displacement_m": 30.0})
        self.assertEqual(result["status"], "needs_review")
        self.assertTrue(result["display_allowed"])
        self.assertFalse(result["independent_truth_verification"])

    def test_nonfinite_subject_engine_output_blocked(self):
        result = self.validator.validate("linear_kinematics", {
            "ok": True, "final_velocity_m_s": float("nan")})
        self.assertEqual(result["status"], "blocked_invalid_output")

    def test_unknown_capability_blocked(self):
        self.assertEqual(self.validator.validate("unknown", {"ok": True})["status"], "blocked_invalid_output")


    def test_kinematics_is_independently_recomputed(self):
        result = self.validator.validate("linear_kinematics", {
            "ok": True, "final_velocity_m_s": 19.0, "displacement_m": 57.5},
            {"initial_velocity_m_s": 4, "acceleration_m_s2": 3, "time_s": 5})
        self.assertEqual(result["release_decision"], "ready_with_checks")
        self.assertIn("kinematics_recomputed", result["checks"])

    def test_wrong_kinematics_output_is_blocked(self):
        result = self.validator.validate("linear_kinematics", {
            "ok": True, "final_velocity_m_s": 20.0, "displacement_m": 57.5},
            {"initial_velocity_m_s": 4, "acceleration_m_s2": 3, "time_s": 5})
        self.assertEqual(result["release_decision"], "blocked_invalid_output")

    def test_projectile_motion_is_independently_recomputed(self):
        from src.engines.physics_engine import PhysicsEngine
        output = PhysicsEngine().execute("projectile_motion", {
            "speed_m_s": 20, "angle_deg": 45})["result"]
        result = self.validator.validate("projectile_motion", output, {
            "speed_m_s": 20, "angle_deg": 45})
        self.assertEqual(result["release_decision"], "ready_with_checks")

    def test_market_equilibrium_is_independently_recomputed(self):
        result = self.validator.validate("market_equilibrium", {
            "ok": True, "equilibrium_price": 30.0, "equilibrium_quantity": 40.0},
            {"demand_intercept": 100, "demand_slope": 2,
             "supply_intercept": 10, "supply_slope": 1})
        self.assertEqual(result["release_decision"], "ready_with_checks")

    def test_geographic_distance_is_independently_recomputed(self):
        from src.engines.geography_engine import GeographyEngine
        inputs = {"lat1": 0, "lon1": 0, "lat2": 0, "lon2": 1}
        output = GeographyEngine().execute("great_circle_distance", inputs)["result"]
        result = self.validator.validate("great_circle_distance", output, inputs)
        self.assertEqual(result["release_decision"], "ready_with_checks")

    def test_base_conversion_is_independently_recomputed(self):
        result = self.validator.validate("base_conversion", {
            "ok": True, "decimal": 45, "result": "2D"},
            {"value": "101101", "source_base": 2, "target_base": 16})
        self.assertEqual(result["release_decision"], "ready_with_checks")


class OrchestratorValidationIntegrationTests(unittest.TestCase):
    def test_successful_execution_has_validation(self):
        result = ExecutionOrchestrator().execute({"ok": True, "subject": "math",
            "original_question": "Calculate 12 * 3", "expression": "12 * 3"})
        execution = result["executions"][0]
        self.assertIn("validation", execution)
        self.assertEqual(execution["release_status"], "ready_with_checks")
    def test_subject_engine_receives_independent_input_verification(self):
        result = ExecutionOrchestrator().execute({
            "ok": True, "subject": "physics", "original_question": "u=4, a=3, t=5",
            "engine_capability": "linear_kinematics",
            "engine_payload": {"initial_velocity_m_s": 4,
                               "acceleration_m_s2": 3, "time_s": 5}})
        execution = result["executions"][0]
        self.assertEqual(execution["release_status"], "ready_with_checks")
        self.assertIn("kinematics_recomputed", execution["validation"]["checks"])

    def test_invalid_engine_output_is_not_released(self):
        registry = EngineRegistry()
        registry.register(EngineCapability("safe_arithmetic", "test", "bad result", ("math",),
            ("expression",), ("value",), lambda _: {"ok": True, "expression": "2+2", "value": 9}))
        result = ExecutionOrchestrator(registry=registry).execute({"ok": True, "subject": "math",
            "original_question": "2+2", "expression": "2+2"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["executions"][0]["status"], "blocked_invalid_output")


if __name__ == "__main__": unittest.main()
