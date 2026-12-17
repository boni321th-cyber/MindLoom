import math
import unittest

from src.ai_engine import AIEngine


class LessonGraphNormalizationSafetyTests(unittest.TestCase):
    def _normalize_graph(self, xmin, xmax):
        lesson = {
            "title": "Temporary graph validation case",
            "steps": [
                {
                    "say": "Inspect this graph.",
                    "draw": {
                        "type": "graph",
                        "expression": "x**2",
                        "xmin": xmin,
                        "xmax": xmax,
                        "content": "y equals x squared",
                    },
                }
                for _ in range(3)
            ],
        }
        return AIEngine._normalize(lesson)

    def test_replaces_infinite_axis_bounds_with_finite_defaults(self):
        result = self._normalize_graph(float("-inf"), float("inf"))
        self.assertIsNotNone(result)
        graph = result["steps"][0]["draw"]
        self.assertEqual(graph["xmin"], -5.0)
        self.assertEqual(graph["xmax"], 5.0)
        self.assertTrue(math.isfinite(graph["xmin"]))
        self.assertTrue(math.isfinite(graph["xmax"]))

    def test_replaces_nan_axis_bounds_without_leaking_nan(self):
        result = self._normalize_graph(float("nan"), float("nan"))
        self.assertIsNotNone(result)
        graph = result["steps"][0]["draw"]
        self.assertEqual(graph["xmin"], -5.0)
        self.assertEqual(graph["xmax"], 5.0)

    def test_replaces_overflowing_numeric_string(self):
        result = self._normalize_graph("-1e309", "1e309")
        self.assertIsNotNone(result)
        graph = result["steps"][0]["draw"]
        self.assertEqual((graph["xmin"], graph["xmax"]), (-5.0, 5.0))

    def test_keeps_valid_finite_axis_bounds(self):
        result = self._normalize_graph(-12, 18)
        self.assertIsNotNone(result)
        graph = result["steps"][0]["draw"]
        self.assertEqual((graph["xmin"], graph["xmax"]), (-12.0, 18.0))


if __name__ == "__main__":
    unittest.main()
