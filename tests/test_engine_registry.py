import unittest

from src.engines.engine_registry import EngineCapability, EngineRegistry, build_default_registry
from src.engines.execution_orchestrator import ExecutionOrchestrator


class EngineRegistryTests(unittest.TestCase):
    def test_default_registry_lists_only_callable_engines(self):
        registry = build_default_registry()
        names = {item["name"] for item in registry.list_capabilities()}
        self.assertEqual(names, {
            "safe_arithmetic", "symbolic_math", "graph_engine",
        })
        self.assertTrue(all(item["executable"] for item in registry.list_capabilities()))

    def test_duplicate_registration_is_rejected(self):
        registry = EngineRegistry()
        item = EngineCapability("demo", "1", "demo", (), (), (), lambda _: {"ok": True})
        registry.register(item)
        with self.assertRaises(ValueError):
            registry.register(item)


    def test_registration_rejects_malformed_metadata_and_duplicate_fields(self):
        registry = EngineRegistry()
        invalid = [
            EngineCapability(123, "1", "description", (), (), (), lambda _: {"ok": True}),
            EngineCapability("x", "", "description", (), (), (), lambda _: {"ok": True}),
            EngineCapability("x", "1", " ", (), (), (), lambda _: {"ok": True}),
            EngineCapability("x", "1", "description", (), ("value", "value"), (), lambda _: {"ok": True}),
            EngineCapability("x", "1", "description", (" biology",), (), (), lambda _: {"ok": True}),
        ]
        for item in invalid:
            with self.subTest(item=item):
                with self.assertRaises((TypeError, ValueError)):
                    registry.register(item)

    def test_handler_must_return_literal_boolean_ok(self):
        for returned in ({"ok": "false"}, {"ok": 1}, {"ok": None}, {"value": 1}):
            registry = EngineRegistry()
            registry.register(EngineCapability(
                "malformed", "1", "test", (), (), (), lambda _, value=returned: value
            ))
            result = registry.execute("malformed", {})
            self.assertFalse(result["ok"])
            self.assertEqual(result["status"], "invalid_engine_output")

    def test_handler_literal_false_is_execution_failure_not_success(self):
        registry = EngineRegistry()
        registry.register(EngineCapability(
            "declined", "1", "test", (), (), (), lambda _: {"ok": False}
        ))
        result = registry.execute("declined", {})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "execution_failed")


    def test_registry_lookup_does_not_coerce_non_text_names(self):
        registry = build_default_registry()
        for name in (None, 123, [], {}):
            with self.subTest(name=name):
                self.assertIsNone(registry.get(name))

    def test_execution_rejects_malformed_subject_identifier(self):
        registry = build_default_registry()
        for subject in (123, [], {}, ""):
            with self.subTest(subject=subject):
                result = registry.execute("safe_arithmetic", {"expression": "1+1"}, subject=subject)
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], "invalid_input")

    def test_unknown_capability_is_not_executed(self):
        result = EngineRegistry().execute("not_real", {})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "capability_unavailable")

    def test_shared_arithmetic_capability_is_domain_agnostic(self):
        result = build_default_registry().execute("safe_arithmetic", {"expression": "1+1"}, subject="biology")
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["value"], 2)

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

    def test_shared_arithmetic_executes_for_non_math_subject(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "biology", "intent": "calculate",
            "original_question": "Calculate 12 * 3", "expression": "12 * 3",
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "safe_arithmetic")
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

    def test_executes_graph_engine(self):
        result = self.orchestrator.execute({
            "ok": True, "subject": "math", "original_question": "Draw y = x^2",
            "graph_expression": "x^2",
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "graph_engine")
        self.assertTrue(result["executions"][0]["result"]["steps"])

    def test_rejects_invalid_route(self):
        self.assertEqual(self.orchestrator.execute({"ok": False})["status"], "invalid_route")

    def test_rejects_missing_question(self):
        result = self.orchestrator.execute({"ok": True, "subject": "math"})
        self.assertEqual(result["status"], "invalid_route")


if __name__ == "__main__":
    unittest.main()
