"""Architecture tests for MindLoom's exactly-three-subject-engine rule."""
import unittest
import inspect
from unittest.mock import patch
import src.engines.subject_engines as subject_engines

from src.ai_engine import AIEngine
from src.engines.subject_engines import MathematicsEngine, PhysicsEngine, ChemistryEngine


class SubjectEngineArchitectureTests(unittest.TestCase):
    def test_exactly_three_subject_engine_classes_are_exposed(self):
        discovered = {
            cls for _, cls in inspect.getmembers(subject_engines, inspect.isclass)
            if cls.__module__ == subject_engines.__name__ and issubclass(cls, AIEngine)
        }
        self.assertEqual(discovered, {MathematicsEngine, PhysicsEngine, ChemistryEngine})
        self.assertEqual(MathematicsEngine.__bases__, (AIEngine,))
        self.assertEqual(PhysicsEngine.__bases__, (AIEngine,))
        self.assertEqual(ChemistryEngine.__bases__, (AIEngine,))

    def test_each_subject_engine_locks_its_domain(self):
        cases = [
            (MathematicsEngine, "mathematics"),
            (PhysicsEngine, "physics"),
            (ChemistryEngine, "chemistry"),
        ]
        for engine_type, expected_subject in cases:
            with self.subTest(engine=engine_type.__name__):
                with patch.object(AIEngine, "generate_lesson", return_value={"ok": True}) as generate:
                    engine_type().generate_lesson("wrong-subject", "test topic", "English", "advanced")
                    self.assertEqual(generate.call_args.args[0], expected_subject)

    def test_all_three_engines_share_one_reasoning_implementation(self):
        self.assertEqual(MathematicsEngine.__mro__[1], AIEngine)
        self.assertEqual(PhysicsEngine.__mro__[1], AIEngine)
        self.assertEqual(ChemistryEngine.__mro__[1], AIEngine)

    def test_each_engine_receives_its_own_domain_quality_rubric(self):
        from src.ai_engine import _SUBJECT_GUIDES
        self.assertIn("MATHEMATICS QUALITY CHECK", _SUBJECT_GUIDES["mathematics"])
        self.assertIn("PHYSICS QUALITY CHECK", _SUBJECT_GUIDES["physics"])
        self.assertIn("SI units", _SUBJECT_GUIDES["physics"])
        self.assertIn("CHEMISTRY QUALITY CHECK", _SUBJECT_GUIDES["chemistry"])
        self.assertIn("conserve atoms and charge", _SUBJECT_GUIDES["chemistry"])


if __name__ == "__main__":
    unittest.main()
