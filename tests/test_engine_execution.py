import unittest

from src.engines.chem_lesson import chem_lesson
from src.engines.graph_lesson import graph_lesson_steps
from src.engines.physics_lesson import physics_lesson


class ExistingEngineExecutionTests(unittest.TestCase):
    def test_chemistry_balancer_executes_and_returns_lesson(self):
        result = chem_lesson("H2 + O2 -> H2O")
        self.assertIsNotNone(result)
        self.assertIn("steps", result)
        self.assertTrue(any("2H₂ + O₂ → 2H₂O" in step.get("text", "") for step in result["steps"]))

    def test_graph_engine_executes_function_expression(self):
        result = graph_lesson_steps("x^2 - 4")
        self.assertIsNotNone(result)
        self.assertGreaterEqual(len(result), 3)
        self.assertTrue(any(step.get("graph") for step in result))

    def test_projectile_physics_engine_executes_supported_question(self):
        result = physics_lesson("projectile motion: 72 km/h at 30 degrees")
        self.assertIsNotNone(result)
        self.assertIn("steps", result)
        self.assertIn("Pint", result["_model"])


if __name__ == "__main__":
    unittest.main()
