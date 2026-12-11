import unittest
from types import SimpleNamespace

from src.engines.question_router import QuestionRouter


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

    def test_routes_verbatim_chemical_equation(self):
        ai = FakeAI(
            '{"subject":"chemistry","intent":"solve","topic":"Balance H2 + O2 -> H2O",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"","equation":"","chemical_equation":"H2 + O2 -> H2O","graph_expression":""}'
        )
        result = QuestionRouter(ai).understand("Balance H2 + O2 -> H2O")
        self.assertTrue(result["ok"])
        self.assertEqual(result["chemical_equation"], "H2 + O2 -> H2O")

    def test_routes_verbatim_graph_expression(self):
        ai = FakeAI(
            '{"subject":"math","intent":"create","topic":"Draw y=x^2 - 4",'
            '"language":"English","level":"beginner","clarification_needed":false,'
            '"clarification":"","expression":"","equation":"","chemical_equation":"","graph_expression":"x^2 - 4"}'
        )
        result = QuestionRouter(ai).understand("Draw y=x^2 - 4")
        self.assertTrue(result["ok"])
        self.assertEqual(result["graph_expression"], "x^2 - 4")

    def test_no_model_client_returns_clear_error(self):
        ai = SimpleNamespace(client=None, models=[])
        result = QuestionRouter(ai).understand("Calculate 2 + 2")
        self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
