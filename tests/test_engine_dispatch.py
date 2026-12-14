import unittest

from src.ai_engine import AIEngine
from src.engines.engine_dispatch import SUBJECT_ENGINE_TYPES, get_lesson_engine
from src.engines.subject_engines import MathematicsEngine, PhysicsEngine, ChemistryEngine


class EngineDispatchTests(unittest.TestCase):
    def test_only_three_subject_adapters_are_registered(self):
        self.assertEqual(set(SUBJECT_ENGINE_TYPES), {"mathematics", "physics", "chemistry"})

    def test_core_subjects_use_their_explicit_adapters(self):
        global_engine = AIEngine()
        expected = {
            "mathematics": MathematicsEngine,
            "physics": PhysicsEngine,
            "chemistry": ChemistryEngine,
        }
        for subject, engine_type in expected.items():
            with self.subTest(subject=subject):
                self.assertIsInstance(get_lesson_engine(subject, global_engine), engine_type)

    def test_every_other_subject_uses_the_global_engine(self):
        global_engine = AIEngine()
        subjects = ("biology", "geography", "ict", "statistics", "economics",
                    "bangla", "english", "electronics", "astronomy", "music", "history")
        for subject in subjects:
            with self.subTest(subject=subject):
                self.assertIs(get_lesson_engine(subject, global_engine), global_engine)

    def test_subject_adapter_instances_are_reused(self):
        global_engine = AIEngine()
        self.assertIs(get_lesson_engine("mathematics", global_engine),
                      get_lesson_engine("mathematics", global_engine))


if __name__ == "__main__":
    unittest.main()
