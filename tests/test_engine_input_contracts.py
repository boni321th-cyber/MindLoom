"""Strict input contract tests for symbolic math and Boolean logic."""
import unittest

from src.engines.ict_engine import ICTEngine
from src.engines.mathematics_engine import MathematicsEngine
from src.engines.symbolic_math_executor import SymbolicMathExecutor


class StrictInputContractTests(unittest.TestCase):
    def test_mathematics_engine_rejects_non_text_equations(self):
        engine = MathematicsEngine()
        for value in (123, ["x=1"], {"equation": "x=1"}, None, True):
            with self.subTest(value=value):
                result = engine.execute("linear_equation", {"equation": value})
                self.assertFalse(result["result"]["ok"])
                self.assertEqual(result["result"]["error"], "equation_must_be_text")

    def test_symbolic_executor_itself_enforces_text_contract(self):
        solver = SymbolicMathExecutor()
        for value in (123, ["x=1"], None, False):
            with self.subTest(value=value):
                result = solver.solve(value)
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], "equation_must_be_text")

    def test_mathematics_valid_equation_still_solves_and_verifies(self):
        result = MathematicsEngine().execute(
            "linear_equation", {"equation": "x^2 - 4 = 0"}
        )["result"]
        self.assertTrue(result["ok"])
        self.assertEqual(set(result["solutions"]), {"-2", "2"})
        self.assertEqual(result["verification"],
                         "প্রতিটি বাস্তব সমাধান মূল সমীকরণে বসিয়ে শূন্য residual দিয়ে যাচাই করা হয়েছে।")

    def test_ict_rejects_non_text_boolean_expressions(self):
        engine = ICTEngine()
        for value in (123, ["A AND B"], {"expression": "A"}, None, True):
            with self.subTest(value=value):
                result = engine.execute(
                    "boolean_expression_truth_table", {"expression": value}
                )["result"]
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], "boolean_expression_must_be_text")

    def test_ict_valid_expression_keeps_expected_truth_table(self):
        result = ICTEngine().execute(
            "boolean_expression_truth_table", {"expression": "A AND NOT B"}
        )["result"]
        self.assertTrue(result["ok"])
        self.assertEqual(result["row_count"], 4)
        self.assertEqual([row["Y"] for row in result["rows"]], [0, 0, 1, 0])


if __name__ == "__main__":
    unittest.main()
