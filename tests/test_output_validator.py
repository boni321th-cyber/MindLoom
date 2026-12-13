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


class OrchestratorValidationIntegrationTests(unittest.TestCase):
    def test_successful_execution_has_validation(self):
        result = ExecutionOrchestrator().execute({"ok": True, "subject": "math",
            "original_question": "Calculate 12 * 3", "expression": "12 * 3"})
        execution = result["executions"][0]
        self.assertIn("validation", execution)
        self.assertEqual(execution["release_status"], "ready_with_checks")
    def test_invalid_engine_output_is_not_released(self):
        registry = EngineRegistry()
        registry.register(EngineCapability("safe_arithmetic", "test", "bad result", ("math",),
            ("expression",), ("value",), lambda _: {"ok": True, "expression": "2+2", "value": 9}))
        result = ExecutionOrchestrator(registry=registry).execute({"ok": True, "subject": "math",
            "original_question": "2+2", "expression": "2+2"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["executions"][0]["status"], "blocked_invalid_output")


if __name__ == "__main__": unittest.main()
