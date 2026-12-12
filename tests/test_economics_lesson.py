import unittest
from src.engines.economics_lesson import economics_lesson


class EconomicsLessonTests(unittest.TestCase):
    def test_linear_market_equilibrium(self):
        lesson = economics_lesson("Qd = 100 - 2P; Qs = 20 + 2P")
        self.assertIsNotNone(lesson)
        self.assertIn("P* = ২০", " ".join(s["text"] for s in lesson["steps"]))
        self.assertIn("Q* = ৬০", " ".join(s["text"] for s in lesson["steps"]))

    def test_graph_data_contains_both_curves_and_equilibrium(self):
        data = economics_lesson("Qd=120-3P; Qs=20+2P")["_graph_data"]
        self.assertEqual(data["equilibrium"]["price"], 20)
        self.assertEqual(data["equilibrium"]["quantity"], 60)
        self.assertEqual(len(data["demand"]), 11)
        self.assertEqual(len(data["supply"]), 11)

    def test_invalid_or_non_equilibrium_inputs(self):
        self.assertIsNone(economics_lesson("demand and supply"))
        self.assertIsNone(economics_lesson("Qd=10-2P; Qs=20+2P"))


if __name__ == "__main__":
    unittest.main()
