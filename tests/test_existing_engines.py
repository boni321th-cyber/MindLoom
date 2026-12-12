import unittest

from src.engines.equation_lesson import equation_lesson
from src.engines.quadratic_lesson import quadratic_lesson
from src.engines.graph_topic import graph_topic_lesson
from src.engines.physics_lesson import physics_lesson
from src.engines.chem_lesson import chem_lesson
from src.engines.concepts import concept_lesson


class ExistingEngineRegressionTests(unittest.TestCase):
    def assert_lesson_contract(self, lesson):
        self.assertIsNotNone(lesson)
        self.assertTrue(lesson.get("steps"))
        for step in lesson["steps"]:
            self.assertIn("say", step)
            self.assertIn("text", step)

    def test_linear_equation_engine(self):
        lesson = equation_lesson("2x + 3 = 7")
        self.assert_lesson_contract(lesson)
        self.assertIn("x = 2", " ".join(step["text"] for step in lesson["steps"]))

    def test_quadratic_engine(self):
        lesson = quadratic_lesson("x² - 5x + 6 = 0")
        self.assert_lesson_contract(lesson)
        text = " ".join(step["text"] for step in lesson["steps"])
        self.assertIn("x = 2", text)
        self.assertIn("x = 3", text)

    def test_graph_engine(self):
        self.assert_lesson_contract(graph_topic_lesson("y = x² - 3x + 2"))

    def test_projectile_physics_engine(self):
        lesson = physics_lesson("20 m/s বেগে 30° কোণে ছোড়া বল")
        self.assert_lesson_contract(lesson)

    def test_chemical_equation_engine(self):
        lesson = chem_lesson("H2 + O2 -> H2O")
        self.assert_lesson_contract(lesson)
        self.assertIn("2H₂ + O₂ → 2H₂O", " ".join(step["text"] for step in lesson["steps"]))

    def test_general_science_concept_engine(self):
        self.assert_lesson_contract(concept_lesson("সালোকসংশ্লেষণ"))


if __name__ == "__main__":
    unittest.main()
