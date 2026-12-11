import unittest

from src.engines.safe_math_executor import SafeMathExecutor


class SafeMathExecutorTests(unittest.TestCase):
    def setUp(self):
        self.executor = SafeMathExecutor()

    def test_evaluates_basic_arithmetic(self):
        result = self.executor.evaluate("(12 + 8) * 3 / 2")
        self.assertTrue(result["ok"])
        self.assertEqual(result["value"], 30)

    def test_evaluates_power(self):
        self.assertEqual(self.executor.evaluate("2 ** 5")["value"], 32)

    def test_rejects_names_and_function_calls(self):
        self.assertFalse(self.executor.evaluate("__import__('os').system('id')")["ok"])
        self.assertFalse(self.executor.evaluate("sqrt(9)")["ok"])

    def test_rejects_division_by_zero(self):
        self.assertFalse(self.executor.evaluate("10 / 0")["ok"])

    def test_rejects_excessive_exponent(self):
        self.assertFalse(self.executor.evaluate("2 ** 100")["ok"])

    def test_rejects_empty_and_long_input(self):
        self.assertFalse(self.executor.evaluate("")["ok"])
        self.assertFalse(self.executor.evaluate("1" * 161)["ok"])


if __name__ == "__main__":
    unittest.main()
