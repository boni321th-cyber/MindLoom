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

    def _lesson_with(self, **step_fields):
        return {
            "title": "Typed lesson boundary",
            "steps": [
                {"say": "Explain this.", "draw": {"type": "text", "content": "Board"} , **step_fields}
                for _ in range(3)
            ],
        }

    def test_rejects_non_text_spoken_text_instead_of_stringifying_it(self):
        result = AIEngine._normalize(self._lesson_with(say=42))
        self.assertIsNone(result)

    def test_rejects_non_text_board_content_instead_of_stringifying_it(self):
        result = AIEngine._normalize(self._lesson_with(
            draw={"type": "text", "content": {"unexpected": "object"}}
        ))
        self.assertIsNone(result)

    def test_rejects_non_text_draw_type_and_source_metadata(self):
        self.assertIsNone(AIEngine._normalize(self._lesson_with(
            draw={"type": 7, "content": "Board"}
        )))
        self.assertIsNone(AIEngine._normalize(self._lesson_with(source=["not", "text"])))

    def test_rejects_non_text_lesson_title(self):
        lesson = self._lesson_with()
        lesson["title"] = {"title": "not text"}
        self.assertIsNone(AIEngine._normalize(lesson))

    def test_boolean_graph_axis_bounds_use_finite_defaults(self):
        result = self._normalize_graph(True, False)
        self.assertIsNotNone(result)
        graph = result["steps"][0]["draw"]
        self.assertEqual((graph["xmin"], graph["xmax"]), (-5.0, 5.0))

    def test_legacy_string_board_payload_remains_supported(self):
        lesson = self._lesson_with()
        for step in lesson["steps"]:
            step["draw"] = "Board text"
        result = AIEngine._normalize(lesson)
        self.assertIsNotNone(result)
        self.assertEqual(result["steps"][0]["draw"], {"type": "text", "content": "Board text"})

    def test_graph_expression_is_normalized_by_the_shared_graph_validator(self):
        result = self._normalize_graph(-5, 5)
        self.assertIsNotNone(result)
        self.assertEqual(result["steps"][0]["draw"]["expression"], "x**2")

    def test_graph_becomes_text_when_shared_graph_validator_is_unavailable(self):
        from unittest.mock import patch
        lesson = self._normalize_graph(-5, 5)
        with patch("src.ai_engine._clean_expr", None):
            result = AIEngine._normalize(lesson)
        self.assertIsNotNone(result)
        self.assertEqual(result["steps"][0]["draw"]["type"], "text")

    def test_excessively_wide_graph_range_uses_bounded_defaults(self):
        result = self._normalize_graph(-500, 500)
        self.assertIsNotNone(result)
        graph = result["steps"][0]["draw"]
        self.assertEqual((graph["xmin"], graph["xmax"]), (-5.0, 5.0))


if __name__ == "__main__":
    unittest.main()
