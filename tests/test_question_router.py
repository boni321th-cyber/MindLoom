import unittest
import json
from types import SimpleNamespace

from src.engines.question_router import QuestionRouter, normalize_student_question


class FakeCompletions:
    def __init__(self, payload):
        self.payload = payload

    def create(self, **kwargs):
        message = SimpleNamespace(content=self.payload)
        choice = SimpleNamespace(message=message)
        return SimpleNamespace(choices=[choice])


class FakeAI:
    models = ["test-model"]

    def __init__(self, payload):
        self.client = SimpleNamespace(
            chat=SimpleNamespace(completions=FakeCompletions(payload))
        )


class QuestionRouterTests(unittest.TestCase):
    def test_extracts_numeric_expression_present_in_question(self):
        ai = FakeAI(
            '{"subject":"math","intent":"calculate","topic":"Calculate 12 * 3",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"12 * 3"}'
        )
        result = QuestionRouter(ai).understand("Calculate 12 * 3")
        self.assertTrue(result["ok"])
        self.assertEqual(result["expression"], "12 * 3")

    def test_discards_expression_with_numbers_not_in_question(self):
        ai = FakeAI(
            '{"subject":"math","intent":"calculate","topic":"Calculate 12 * 3",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"100 + 1"}'
        )
        result = QuestionRouter(ai).understand("Calculate 12 * 3")
        self.assertTrue(result["ok"])
        self.assertEqual(result["expression"], "")

    def test_extracts_decimal_expression_with_correct_digit_matching(self):
        ai = FakeAI(
            '{"subject":"math","intent":"calculate","topic":"Calculate 12.5 + 3",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"12.5 + 3"}'
        )
        result = QuestionRouter(ai).understand("Calculate 12.5 + 3")
        self.assertTrue(result["ok"])
        self.assertEqual(result["expression"], "12.5 + 3")

    def test_rejects_expression_combined_from_separate_question_numbers(self):
        ai = FakeAI(
            '{"subject":"math","intent":"calculate","topic":"Calculate 12 then 3",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"12 + 3"}'
        )
        result = QuestionRouter(ai).understand("Calculate 12 then 3")
        self.assertTrue(result["ok"])
        self.assertEqual(result["expression"], "")

    def test_routes_only_equation_verbatim_from_question(self):
        ai = FakeAI(
            '{"subject":"math","intent":"solve","topic":"Solve x² - 4 = 0",'
            '"language":"Bengali","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"","equation":"x² - 4 = 0"}'
        )
        result = QuestionRouter(ai).understand("Solve x² - 4 = 0")
        self.assertTrue(result["ok"])
        self.assertEqual(result["equation"], "x² - 4 = 0")

    def test_routes_verbatim_graph_expression(self):
        ai = FakeAI(
            '{"subject":"math","intent":"create","topic":"Draw y=x^2 - 4",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"","equation":"","chemical_equation":"","graph_expression":"x^2 - 4"}'
        )
        result = QuestionRouter(ai).understand("Draw y=x^2 - 4")
        self.assertTrue(result["ok"])
        self.assertEqual(result["graph_expression"], "x^2 - 4")

    def test_extracts_only_question_grounded_subject_engine_inputs(self):
        ai = FakeAI(
            '{"subject":"physics","intent":"calculate","topic":"linear motion",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"","equation":"","graph_expression":"",'
            '"engine_capability":"linear_kinematics",'
            '"engine_payload":{"initial_velocity_m_s":4,"acceleration_m_s2":3,"time_s":5}}'
        )
        result = QuestionRouter(ai).understand(
            "Calculate linear motion with initial velocity 4 m/s, acceleration 3 m/s2 and time 5 s")
        self.assertTrue(result["ok"])
        self.assertEqual(result["engine_capability"], "linear_kinematics")
        self.assertEqual(result["engine_payload"]["initial_velocity_m_s"], 4)

    def test_open_domain_subject_question_routes_complete_question_verbatim(self):
        question = "Explain how cells regulate energy under changing environmental conditions."
        ai = FakeAI(
            '{"subject":"biology","intent":"explain","topic":"cell energy regulation",'
            '"language":"English","level":"advanced","clarification_needed":false,'
            '"clarification":"","expression":"","equation":"","graph_expression":"",'
            '"engine_capability":"domain_query","engine_payload":{"query":'
            + json.dumps(question) + '}}'
        )
        result = QuestionRouter(ai).understand(question)
        self.assertTrue(result["ok"])
        self.assertEqual(result["engine_capability"], "domain_query")
        self.assertEqual(result["engine_payload"], {"query": question})

    def test_discards_subject_engine_payload_with_invented_value(self):
        ai = FakeAI(
            '{"subject":"physics","intent":"calculate","topic":"linear motion",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"","equation":"","graph_expression":"",'
            '"engine_capability":"linear_kinematics",'
            '"engine_payload":{"initial_velocity_m_s":4,"acceleration_m_s2":3,"time_s":9}}'
        )
        result = QuestionRouter(ai).understand(
            "Calculate linear motion with initial velocity 4 m/s and acceleration 3 m/s2")
        self.assertTrue(result["ok"])
        self.assertEqual(result["engine_capability"], "")
        self.assertEqual(result["engine_payload"], {})

    def test_no_model_client_returns_clear_error(self):
        ai = SimpleNamespace(client=None, models=[])
        result = QuestionRouter(ai).understand("Calculate 2 + 2")
        self.assertFalse(result["ok"])


    def test_normalizes_unicode_and_mixed_whitespace_without_changing_words(self):
        value = "  বাংলা   text\r\n  x²   =  4  "
        self.assertEqual(normalize_student_question(value), "বাংলা text\nx² = 4")

    def test_removes_bidi_and_null_controls_but_preserves_bengali_joiners(self):
        value = "প্রশ্ন\u202e test\x00 বাংলা\u200cশব্দ"
        self.assertEqual(normalize_student_question(value), "প্রশ্ন test বাংলা\u200cশব্দ")

    def test_router_uses_normalized_text_for_grounded_domain_query(self):
        question = "  Explain\u200e   photosynthesis  "
        ai = FakeAI(
            '{"subject":"biology","intent":"explain","topic":"photosynthesis",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"","equation":"","graph_expression":"",'
            '"engine_capability":"domain_query","engine_payload":{"query":"Explain photosynthesis"}}'
        )
        result = QuestionRouter(ai).understand(question)
        self.assertTrue(result["ok"])
        self.assertEqual(result["original_question"], "Explain photosynthesis")

    def test_non_object_model_json_is_rejected_cleanly(self):
        result = QuestionRouter(FakeAI("[]")).understand("Explain a concept")
        self.assertFalse(result["ok"])
        self.assertIn("নির্ভরযোগ্যভাবে", result["error"])

    def test_string_false_does_not_trigger_clarification(self):
        ai = FakeAI(
            '{"subject":"biology","intent":"explain","topic":"cell function",'
            '"language":"English","level":"beginner","clarification_needed":"false",'
            '"clarification":"not a clarification"}'
        )
        result = QuestionRouter(ai).understand("Explain cell function")
        self.assertTrue(result["ok"])
        self.assertFalse(result.get("needs_clarification", False))

    def test_non_finite_numbers_in_engine_payload_are_rejected(self):
        ai = FakeAI(
            '{"subject":"physics","intent":"calculate","topic":"motion",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"engine_capability":"projectile_motion",'
            '"engine_payload":{"speed_m_s":NaN,"angle_deg":45}}'
        )
        result = QuestionRouter(ai).understand("Calculate projectile motion with speed 20 m/s at angle 45 degrees")
        self.assertTrue(result["ok"])
        self.assertEqual(result["engine_capability"], "")
        self.assertEqual(result["engine_payload"], {})

    def test_deeply_nested_engine_payload_is_rejected(self):
        nested = {"F": 0.2}
        for key in reversed("ABCDE"):
            nested = {key: nested}
        payload = {
            "temperature_k": 700,
            "pressure_atm": 1,
            "composition": nested,
        }
        ai = FakeAI(json.dumps({
            "subject": "chemistry", "intent": "calculate", "topic": "equilibrium",
            "language": "English", "level": "advanced", "clarification_needed": False,
            "engine_capability": "chemical_equilibrium", "engine_payload": payload,
        }))
        result = QuestionRouter(ai).understand(
            "Calculate equilibrium at temperature 700 K pressure 1 atm with composition A B C D E F 0.2"
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["engine_capability"], "")

    def test_oversized_model_topic_falls_back_to_original_question(self):
        long_topic = "x" * 1201
        ai = FakeAI(json.dumps({
            "subject": "biology", "intent": "explain", "topic": long_topic,
            "language": "English", "level": "beginner", "clarification_needed": False,
        }))
        question = "Explain cell function"
        result = QuestionRouter(ai).understand(question)
        self.assertTrue(result["ok"])
        self.assertEqual(result["topic"], question)

if __name__ == "__main__":
    unittest.main()
