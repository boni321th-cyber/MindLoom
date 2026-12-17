"""Coverage tests for subject-specific teacher guidance in lesson generation."""
import unittest

from src.ai_engine import AIEngine, _SUBJECT_GUIDE
from src.engines.global_core import get_global_core


class SubjectTeachingGuideTests(unittest.TestCase):
    def test_every_registered_subject_has_domain_specific_teaching_guidance(self):
        registered = set(get_global_core().subjects)
        self.assertEqual(registered, set(_SUBJECT_GUIDE) - {"science"})
        for subject, guide in _SUBJECT_GUIDE.items():
            with self.subTest(subject=subject):
                self.assertGreaterEqual(len(guide), 100)

    def test_subject_guidance_is_injected_into_bengali_and_english_prompts(self):
        engine = AIEngine()
        for subject in get_global_core().subjects:
            with self.subTest(subject=subject):
                guide = _SUBJECT_GUIDE[subject]
                for language in ("Bengali", "English"):
                    _, prompt = engine._build_prompt(
                        subject, "temporary test concept", language, "beginner"
                    )
                    self.assertIn(f"SUBJECT GUIDANCE ({subject}): {guide}", prompt)
                    self.assertIn("LESSON ARC", prompt)
                    self.assertIn("PRACTICE QUESTION", prompt)

    def test_guides_include_domain_safety_or_method_constraints(self):
        expected_phrases = {
            "electronics": "component-rating",
            "computer_science": "complexity",
            "accounting_finance": "currency",
            "psychology": "diagnosing",
            "law": "jurisdiction",
            "engineering": "failure modes",
            "health_sports_science": "diagnosis",
        }
        for subject, phrase in expected_phrases.items():
            with self.subTest(subject=subject):
                self.assertIn(phrase, _SUBJECT_GUIDE[subject].lower())


if __name__ == "__main__":
    unittest.main()
