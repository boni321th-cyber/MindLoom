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
            "ok": True, "subject": "biology", "original_question": "Explain photosynthesis",
        })
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "no_matching_capability")
        self.assertNotIn("biology", result["available_capabilities"])

    def test_rejects_invalid_route(self):
        self.assertEqual(self.orchestrator.execute({"ok": False})["status"], "invalid_route")

    def test_rejects_missing_question(self):
        result = self.orchestrator.execute({"ok": True, "subject": "math"})
        self.assertEqual(result["status"], "invalid_route")


if __name__ == "__main__":
    unittest.main()
