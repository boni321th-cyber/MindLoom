import unittest

from src.engines.graph_lesson import graph_lesson_steps


class SharedVisualizationExecutionTests(unittest.TestCase):
    def test_graph_capability_executes_function_expression(self):
        result = graph_lesson_steps("x^2 - 4")
        self.assertIsNotNone(result)
        self.assertGreaterEqual(len(result), 3)
        self.assertTrue(any(step.get("graph") for step in result))


if __name__ == "__main__":
    unittest.main()
