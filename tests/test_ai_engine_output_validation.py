import unittest

from src.ai_engine import AIEngine


class LessonOutputValidationTests(unittest.TestCase):
    def _lesson(self, steps=None, title="A valid lesson"):
        if steps is None:
            steps = [
                {"say": "First teaching sentence.", "draw": {"type": "text", "content": "Core idea"}},
                {"say": "Second teaching sentence.", "draw": {"type": "text", "content": "A clear example"}},
                {"say": "Third teaching sentence.", "draw": {"type": "text", "content": "Short recap"}},
            ]
        return {"title": title, "steps": steps}

    def test_valid_lesson_is_preserved(self):
        result = AIEngine._normalize(self._lesson())
        self.assertEqual(len(result["steps"]), 3)
        self.assertEqual(result["title"], "A valid lesson")

    def test_missing_title_is_rejected(self):
        self.assertIsNone(AIEngine._normalize(self._lesson(title="")))

    def test_oversized_spoken_step_is_rejected_without_breaking_other_steps(self):
        steps = self._lesson()["steps"]
        steps.insert(1, {"say": "x" * 1201, "draw": {"type": "text", "content": "Too long"}})
        result = AIEngine._normalize(self._lesson(steps))
        self.assertEqual(len(result["steps"]), 3)

    def test_empty_or_oversized_board_content_is_rejected(self):
        steps = self._lesson()["steps"]
        steps[1] = {"say": "A spoken sentence.", "draw": {"type": "text", "content": " "}}
        self.assertIsNone(AIEngine._normalize(self._lesson(steps)))
        steps[1]["draw"]["content"] = "x" * 4001
        self.assertIsNone(AIEngine._normalize(self._lesson(steps)))

    def test_invalid_graph_is_safely_downgraded_or_rejected(self):
        steps = self._lesson()["steps"]
        steps[1] = {"say": "A spoken sentence.", "draw": {"type": "graph", "expression": "__import__('os').system('id')", "content": "Graph"}}
        result = AIEngine._normalize(self._lesson(steps))
        self.assertEqual(result["steps"][1]["draw"]["type"], "text")

    def test_graph_ranges_are_finite_and_bounded(self):
        steps = self._lesson()["steps"]
        steps[1] = {"say": "A spoken sentence.", "draw": {"type": "graph", "expression": "x**2", "xmin": -1e30, "xmax": 1e30, "content": "Graph"}}
        result = AIEngine._normalize(self._lesson(steps))
        self.assertEqual(result["steps"][1]["draw"]["xmin"], -5)
        self.assertEqual(result["steps"][1]["draw"]["xmax"], 5)


if __name__ == "__main__":
    unittest.main()
