import unittest

from src.engines.graph_spec import build_graph
from src.engines.graph_topic import graph_topic_lesson


class GraphRenderingEngineTests(unittest.TestCase):
    def test_graph_sampling_and_quadratic_points(self):
        graph = build_graph("x^2 - 4", -5, 5, 120)
        self.assertIsNotNone(graph)
        self.assertEqual(len(graph["xs"]), 120)
        self.assertTrue(any(point["kind"] == "root" for point in graph["points"]))
        self.assertTrue(any(point["kind"] == "vertex" for point in graph["points"]))

    def test_invalid_sample_counts_and_bounds_are_rejected(self):
        self.assertIsNone(build_graph("x^2", n=0))
        self.assertIsNone(build_graph("x^2", n=1001))
        self.assertIsNone(build_graph("x^2", xmin=float("nan"), xmax=5))
        self.assertIsNone(build_graph("x^2", xmin=-200, xmax=200))

    def test_unsafe_or_unknown_expressions_are_rejected(self):
        self.assertIsNone(build_graph("__import__('os')"))
        self.assertIsNone(build_graph("unknown_function(x)"))

    def test_graph_topic_produces_player_compatible_steps(self):
        lesson = graph_topic_lesson("y = x^2 - 3x + 2")
        self.assertIsNotNone(lesson)
        self.assertGreaterEqual(len(lesson["steps"]), 4)
        self.assertTrue(all("say" in step and "text" in step and "graph" in step for step in lesson["steps"]))


if __name__ == "__main__":
    unittest.main()
