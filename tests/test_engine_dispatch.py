import unittest
from unittest.mock import Mock

from src.engines.engine_dispatch import SUBJECT_ENGINE_TYPES, get_lesson_engine
from src.engines.subject_engines import MathematicsEngine, PhysicsEngine, ChemistryEngine


class EngineDispatchTests(unittest.TestCase):
    def test_only_three_subject_adapters_are_registered(self):
        self.assertEqual(set(SUBJECT_ENGINE_TYPES), {"mathematics", "physics", "chemistry"})

    def test_core_adapters_wrap_the_injected_shared_engine(self):
        shared = Mock()
        expected = {
            "mathematics": MathematicsEngine,
            "physics": PhysicsEngine,
            "chemistry": ChemistryEngine,
        }
        for subject, engine_type in expected.items():
            with self.subTest(subject=subject):
                adapter = get_lesson_engine(subject, shared)
                self.assertIsInstance(adapter, engine_type)
                self.assertIs(adapter.shared_engine, shared)

    def test_adapter_delegates_to_shared_core_with_canonical_subject(self):
        shared = Mock()
        shared.generate_lesson.return_value = {"ok": True}
        adapter = get_lesson_engine("physics", shared)
        result = adapter.generate_lesson(
            "ignored", "Newton's laws", "Bengali", "beginner",
            intent="explain", execution_evidence={"ok": True},
        )
        self.assertEqual(result, {"ok": True})
        shared.generate_lesson.assert_called_once_with(
            "physics", "Newton's laws", "Bengali", "beginner", None, "explain", {"ok": True}
        )

    def test_every_other_subject_uses_the_global_engine_directly(self):
        shared = Mock()
        subjects = ("biology", "geography", "ict", "statistics", "economics",
                    "bangla", "english", "electronics", "astronomy", "music", "history")
        for subject in subjects:
            with self.subTest(subject=subject):
                self.assertIs(get_lesson_engine(subject, shared), shared)


if __name__ == "__main__":
    unittest.main()
