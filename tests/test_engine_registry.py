import unittest

from src.engines.engine_registry import EngineCapability, EngineRegistry, build_default_registry
from src.engines.execution_orchestrator import ExecutionOrchestrator


class EngineRegistryTests(unittest.TestCase):
    def test_default_registry_lists_only_callable_engines(self):
        registry = build_default_registry()
        names = {item["name"] for item in registry.list_capabilities()}
        self.assertEqual(names, {
            "safe_arithmetic", "symbolic_math", "graph_engine",
            "chemical_equation_balancer", "physics_projectile_engine",
            "statistics_engine", "economics_engine", "ict_engine",
            "biology_engine", "geography_engine",
        })
        self.assertTrue(all(item["executable"] for item in registry.list_capabilities()))

    def test_duplicate_registration_is_rejected(self):
        registry = EngineRegistry()
        item = EngineCapability("demo", "1", "demo", (), (), (), lambda _: {"ok": True})
        registry.register(item)
        with self.assertRaises(ValueError):
            registry.register(item)

    def test_unknown_capability_is_not_executed(self):
        result = EngineRegistry().execute("not_real", {})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "capability_unavailable")

    def test_subject_mismatch_is_rejected(self):
        result = build_default_registry().execute("safe_arithmetic", {"expression": "1+1"}, subject="biology")
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "subject_not_supported")

    def test_required_input_fields_are_enforced(self):
        result = build_default_registry().execute("safe_arithmetic", {})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "invalid_input")
        self.assertEqual(result["missing_fields"], ["expression"])

    def test_invalid_handler_output_is_rejected(self):
        registry = EngineRegistry()
        registry.register(EngineCapability("bad", "1", "bad", (), (), (), lambda _: ["not", "a", "dict"]))
        result = registry.execute("bad", {})
        self.assertEqual(result["status"], "invalid_engine_output")


class ExecutionOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.orchestrator = ExecutionOrchestrator()

    def test_executes_numeric_math_from_validated_route(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "math", "intent": "calculate",
            "original_question": "Calculate 12 * 3", "expression": "12 * 3",
        })
        self.assertEqual(result["status"], "executed")
        self.assertEqual(result["executions"][0]["result"]["value"], 36)

    def test_executes_symbolic_math_from_validated_route(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "math", "intent": "solve",
            "original_question": "Solve x^2 - 4 = 0", "equation": "x^2 - 4 = 0",
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["result"]["status"], "solved")
        self.assertEqual({item["exact"] for item in result["executions"][0]["result"]["solutions"]}, {"-2", "2"})

    def test_does_not_invent_engine_for_unimplemented_subject(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "history", "original_question": "Explain the historical event",
        })
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "no_matching_capability")
        self.assertNotIn("history", result["available_capabilities"])

    def test_executes_chemistry_balancer(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "chemistry", "level": "beginner",
            "original_question": "Balance H2 + O2 -> H2O",
            "chemical_equation": "H2 + O2 -> H2O",
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "chemical_equation_balancer")
        self.assertTrue(result["executions"][0]["result"]["lesson"]["steps"])

    def test_executes_graph_engine(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "math", "original_question": "Draw y = x^2",
            "graph_expression": "x^2",
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "graph_engine")
        self.assertTrue(result["executions"][0]["result"]["steps"])

    def test_physics_engine_rejects_unsupported_problem_without_fake_success(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "physics", "original_question": "Explain Newton's first law",
        })
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "execution_failed")

    def test_executes_supported_projectile_question(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "physics", "level": "beginner",
            "original_question": "A projectile is thrown at 20 m/s at 45 degrees",
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "physics_projectile_engine")
        self.assertTrue(result["executions"][0]["result"]["lesson"]["steps"])

    def test_rejects_invalid_route(self):
        self.assertEqual(self.orchestrator.execute({"ok": False})["status"], "invalid_route")

    def test_rejects_missing_question(self):
        result = self.orchestrator.execute({"ok": True, "subject": "math"})
        self.assertEqual(result["status"], "invalid_route")


if __name__ == "__main__":
    unittest.main()
