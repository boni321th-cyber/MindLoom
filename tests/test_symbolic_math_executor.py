import unittest

from src.engines.symbolic_math_executor import SymbolicMathExecutor


class SymbolicMathExecutorTests(unittest.TestCase):
    def setUp(self):
        self.solver = SymbolicMathExecutor()

    def test_solves_quadratic_and_verifies_real_roots(self):
        result = self.solver.solve("2*x^2 - 5*x + 2 = 0")
        self.assertTrue(result["ok"])
        self.assertEqual(result["degree"], 2)
        self.assertEqual({item["exact"] for item in result["solutions"]}, {"1/2", "2"})

    def test_supports_implicit_multiplication_and_unicode_superscript(self):
        result = self.solver.solve("x² - 4 = 0")
        self.assertTrue(result["ok"])
        self.assertEqual({item["exact"] for item in result["solutions"]}, {"-2", "2"})

    def test_solves_linear_equation(self):
        result = self.solver.solve("3*x + 6 = 0")
        self.assertTrue(result["ok"])
        self.assertEqual(result["solutions"][0]["exact"], "-2")

    def test_rejects_function_calls_and_other_variables(self):
        self.assertFalse(self.solver.solve("__import__('os') = 1")["ok"])
        self.assertFalse(self.solver.solve("x + y = 3")["ok"])

    def test_rejects_high_degree_and_identity(self):
        self.assertFalse(self.solver.solve("x^5 = 1")["ok"])
        self.assertEqual(self.solver.solve("x = x")["status"], "identity")

    def test_requires_exactly_one_equation(self):
        self.assertFalse(self.solver.solve("x + 1")["ok"])
        self.assertFalse(self.solver.solve("x = 1 = 2")["ok"])


if __name__ == "__main__":
    unittest.main()
