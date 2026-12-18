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

    def test_rejects_variable_denominators_to_preserve_polynomial_domain(self):
        for equation in (
            "1/(x - 1) = 1/(x - 1)",
            "1/(x - 1) = 0",
            "(x + 2)/(x - 3) = 4",
        ):
            with self.subTest(equation=equation):
                result = self.solver.solve(equation)
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["status"], "parse_or_solve_error")
                self.assertIn("চলকযুক্ত হর", result["error"])

    def test_rejects_division_by_zero(self):
        result = self.solver.solve("x / 0 = 1")
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["status"], "parse_or_solve_error")

    def test_quartic_repeated_roots_and_no_real_roots(self):
        quartic = self.solver.solve("(x^2 - 1)^2 = 0")
        self.assertTrue(quartic["ok"], quartic)
        self.assertEqual(quartic["degree"], 4)
        self.assertEqual({item["exact"] for item in quartic["solutions"]}, {"-1", "1"})
        no_real_roots = self.solver.solve("x^2 + 1 = 0")
        self.assertTrue(no_real_roots["ok"], no_real_roots)
        self.assertEqual(no_real_roots["solutions"], [])

    def test_equation_scaling_preserves_solution_set(self):
        for factor in (0.125, 2, 7, 1000):
            with self.subTest(factor=factor):
                base = self.solver.solve("x^2 - 5*x + 6 = 0")
                scaled = self.solver.solve(
                    f"{factor}*x^2 - {5*factor}*x + {6*factor} = 0"
                )
                self.assertTrue(base["ok"], base)
                self.assertTrue(scaled["ok"], scaled)
                self.assertEqual(
                    {item["exact"] for item in base["solutions"]},
                    {item["exact"] for item in scaled["solutions"]},
                )

    def test_requires_exactly_one_equation(self):
        self.assertFalse(self.solver.solve("x + 1")["ok"])
        self.assertFalse(self.solver.solve("x = 1 = 2")["ok"])


if __name__ == "__main__":
    unittest.main()
