"""Coverage tests for subject-specific teacher guidance in lesson generation."""
import unittest

from src.ai_engine import AIEngine, _SUBJECT_GUIDE
from src.engines.global_core import get_global_core


class SubjectTeachingGuideTests(unittest.TestCase):
    def test_every_registered_subject_has_domain_specific_teaching_guidance(self):
        registered = set(get_global_core().subjects)
        guide_subjects = {"mathematics" if item == "math" else item
                          for item in _SUBJECT_GUIDE if item != "science"}
        self.assertEqual(registered, guide_subjects)
        for subject, guide in _SUBJECT_GUIDE.items():
            with self.subTest(subject=subject):
                self.assertGreaterEqual(len(guide), 100)

    def test_subject_guidance_is_injected_into_bengali_and_english_prompts(self):
        engine = AIEngine()
        for subject in get_global_core().subjects:
            with self.subTest(subject=subject):
                guide_key = "math" if subject == "mathematics" else subject
                guide = _SUBJECT_GUIDE[guide_key]
                for language in ("Bengali", "English"):
                    _, prompt = engine._build_prompt(
                        guide_key, "temporary test concept", language, "beginner"
                    )
                    self.assertIn(f"SUBJECT GUIDANCE ({guide_key}): {guide}", prompt)
                    self.assertIn("LESSON ARC", prompt)
                    self.assertIn("PRACTICE QUESTION", prompt)
                    self.assertIn("ACTIVE RETRIEVAL", prompt)
                    self.assertIn("SELF-EXPLANATION", prompt)
                    self.assertIn("SPACED REVIEW", prompt)
                    self.assertIn("INTERLEAVING", prompt)
                    self.assertIn("MULTIMODAL ALIGNMENT", prompt)
                    if guide_key == "math":
                        self.assertIn("MATHEMATICS PRACTICE", prompt)
                        self.assertIn("productive struggle", prompt)
                    if guide_key in {"biology", "chemistry", "physics", "geography",
                                     "astronomy", "engineering", "electronics"}:
                        self.assertIn("SCIENCE AND ENGINEERING PRACTICE", prompt)
                        self.assertIn("crosscutting lenses", prompt)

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
