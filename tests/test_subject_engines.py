"""Architecture tests for exactly three adapters over one shared AI core."""
import unittest
from unittest.mock import Mock
import src.engines.subject_engines as subject_engines

from src.engines.subject_engines import (
    _SubjectEngineAdapter, MathematicsEngine, PhysicsEngine, ChemistryEngine,
)


class SubjectEngineArchitectureTests(unittest.TestCase):
    def test_exactly_three_subject_engine_classes_are_exposed(self):
        exposed = {MathematicsEngine, PhysicsEngine, ChemistryEngine}
        discovered = {
            cls for cls in vars(subject_engines).values()
            if isinstance(cls, type) and cls.__module__ == subject_engines.__name__
            and issubclass(cls, _SubjectEngineAdapter) and cls is not _SubjectEngineAdapter
        }
        self.assertEqual(discovered, exposed)

    def test_each_subject_engine_locks_its_domain_and_delegates(self):
        cases = [
            (MathematicsEngine, "mathematics"),
            (PhysicsEngine, "physics"),
            (ChemistryEngine, "chemistry"),
        ]
        for engine_type, expected_subject in cases:
            with self.subTest(engine=engine_type.__name__):
                shared = Mock()
                shared.generate_lesson.return_value = {"ok": True}
                engine = engine_type(shared)
                engine.generate_lesson("wrong-subject", "test topic", "English", "advanced")
                self.assertEqual(shared.generate_lesson.call_args.args[0], expected_subject)

    def test_all_three_adapters_share_one_injected_reasoning_instance(self):
        shared = Mock()
        for engine_type in (MathematicsEngine, PhysicsEngine, ChemistryEngine):
            with self.subTest(engine=engine_type.__name__):
                self.assertIs(engine_type(shared).shared_engine, shared)
                self.assertIs(engine_type.__bases__[0], _SubjectEngineAdapter)

    def test_each_engine_receives_its_own_domain_quality_rubric(self):
        from src.ai_engine import _SUBJECT_GUIDES
        self.assertIn("MATHEMATICS QUALITY CHECK", _SUBJECT_GUIDES["mathematics"])
        self.assertIn("PHYSICS QUALITY CHECK", _SUBJECT_GUIDES["physics"])
        self.assertIn("SI units", _SUBJECT_GUIDES["physics"])
        self.assertIn("CHEMISTRY QUALITY CHECK", _SUBJECT_GUIDES["chemistry"])
        self.assertIn("conserve atoms and charge", _SUBJECT_GUIDES["chemistry"])


if __name__ == "__main__":
    unittest.main()
