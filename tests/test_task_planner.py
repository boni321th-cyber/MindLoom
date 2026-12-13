import unittest

from src.engines.task_planner import TaskPlanner
from src.ai_engine import AIEngine


class TaskPlannerTests(unittest.TestCase):
    def setUp(self):
        self.planner = TaskPlanner()

    def test_rejects_missing_route(self):
        self.assertFalse(self.planner.plan({"ok": False})["ok"])

    def test_rejects_empty_question(self):
        self.assertFalse(self.planner.plan({"ok": True, "topic": ""})["ok"])

    def test_keeps_question_and_default_lesson_capability(self):
        question = "Explain why seasons change."
        result = self.planner.plan({
            "ok": True, "subject": "science", "intent": "explain",
            "topic": question, "original_question": question,
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["question"], question)
        self.assertIn("response_generation", result["capabilities"])

    def test_missing_equation_does_not_create_a_fake_symbolic_candidate(self):
        result = self.planner.plan({
            "ok": True, "subject": "math", "intent": "calculate",
            "original_question": "Solve a math problem",
        })
        self.assertNotIn("symbolic_math_candidate", result["capabilities"])
        self.assertNotIn("symbolic_math", result["capabilities"])

    def test_equation_route_plans_real_symbolic_executor(self):
        result = self.planner.plan({
            "ok": True, "subject": "math", "intent": "solve",
            "original_question": "Solve x² - 4 = 0", "equation": "x² - 4 = 0",
        })
        action = next(a for a in result["actions"] if a["capability"] == "symbolic_math")
        self.assertEqual(action["status"], "ready_to_execute")

    def test_shared_math_tool_is_planned_without_math_subject_label(self):
        result = self.planner.plan({
            "ok": True, "subject": "biology", "intent": "calculate",
            "original_question": "Calculate 12 * 3", "expression": "12 * 3",
        })
        self.assertIn("safe_arithmetic", result["capabilities"])

    def test_adds_safe_arithmetic_only_when_expression_is_present(self):
        result = self.planner.plan({
            "ok": True, "subject": "math", "intent": "calculate",
            "original_question": "Calculate 12 * 3", "expression": "12 * 3",
        })
        self.assertIn("safe_arithmetic", result["capabilities"])

    def test_visual_request_without_extracted_expression_does_not_fake_a_tool(self):
        result = self.planner.plan({
            "ok": True, "subject": "math", "intent": "explain",
            "original_question": "Draw a diagram of the water cycle",
        })
        self.assertNotIn("visualization_candidate", result["capabilities"])

    def test_subject_engine_capability_is_added_to_execution_plan(self):
        result = self.planner.plan({
            "ok": True, "subject": "biology", "intent": "calculate",
            "original_question": "Analyze DNA sequence ACGT",
            "engine_capability": "dna_sequence_analysis",
            "engine_payload": {"sequence": "ACGT"},
        })
        action = next(a for a in result["actions"]
                      if a["capability"] == "dna_sequence_analysis")
        self.assertEqual(action["status"], "ready_to_execute")
        self.assertIn("dna_sequence_analysis", result["capabilities"])

    def test_graph_expression_plans_real_graph_engine(self):
        result = self.planner.plan({
            "ok": True, "subject": "math", "intent": "create",
            "original_question": "Draw y=x^2 - 4",
            "graph_expression": "x^2 - 4",
        })
        action = next(a for a in result["actions"] if a["capability"] == "graph_engine")
        self.assertEqual(action["status"], "ready_to_execute")

    def test_ai_prompt_changes_instruction_for_each_task_intent(self):
        engine = AIEngine.__new__(AIEngine)
        _, translate_prompt = engine._build_prompt(
            "english", "Translate this sentence", "Bengali", "beginner", intent="translate"
        )
        _, compare_prompt = engine._build_prompt(
            "biology", "Compare mitosis and meiosis", "Bengali", "beginner", intent="compare"
        )
        self.assertIn("Translate the requested text faithfully", translate_prompt)
        self.assertIn("Compare the requested items", compare_prompt)
        self.assertNotEqual(translate_prompt, compare_prompt)

    def test_biology_question_can_be_answered_without_local_notes_but_is_unverified(self):
        from types import SimpleNamespace

        lesson_json = (
            '{"title":"Photosynthesis","steps":['
            '{"say":"Plants use light energy to make food.","draw":{"type":"text","content":"Photosynthesis"}},'
            '{"say":"Chlorophyll absorbs light in green plant cells.","draw":{"type":"text","content":"Chlorophyll"}},'
            '{"say":"The process supports plant growth.","draw":{"type":"text","content":"Plant growth"}}]}'
        )
        message = SimpleNamespace(content=lesson_json)
        choice = SimpleNamespace(message=message, finish_reason="stop")
        completions = SimpleNamespace(create=lambda **kwargs: SimpleNamespace(choices=[choice]))
        engine = AIEngine.__new__(AIEngine)
        engine.client = SimpleNamespace(
            chat=SimpleNamespace(completions=completions)
        )
        engine.models = ["test-model"]

        result = engine.generate_lesson(
            "biology", "Explain photosynthesis", "English", "beginner", reference=None
        )
        self.assertEqual(result.get("_reason"), None)
        self.assertFalse(result.get("_grounded"))
        self.assertFalse(result.get("_source_supported"))
        self.assertEqual(len(result["steps"]), 3)

    def test_ai_failure_does_not_return_unrelated_hard_coded_example(self):
        engine = AIEngine.__new__(AIEngine)
        engine.client = None
        engine.models = []
        result = engine.generate_lesson("general", "Explain the water cycle", "Bengali", "beginner")
        self.assertEqual(result.get("_reason"), "generation_failed")
        self.assertFalse(result.get("_grounded"))
        self.assertIn("নির্ভরযোগ্য", result["steps"][0]["say"])

    def test_unknown_intent_is_safely_normalized(self):
        result = self.planner.plan({
            "ok": True, "subject": "general", "intent": "run_shell",
            "original_question": "What is a metaphor?",
        })
        self.assertEqual(result["intent"], "other")
        self.assertEqual(result["execution_status"], "plan_created_not_executed")


if __name__ == "__main__":
    unittest.main()
