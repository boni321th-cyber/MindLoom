import unittest

from src.ai_engine import AIEngine


class TeachingQualityPromptTests(unittest.TestCase):
    def setUp(self):
        self.engine = AIEngine()

    def test_bengali_lesson_prompt_targets_human_teacher_quality(self):
        system, prompt = self.engine._build_prompt(
            "biology", "student's requested concept", "Bengali", "beginner"
        )
        for requirement in (
            "one-to-one educator",
            "likely prior",
            "misconceptions",
            "natural Bengali script",
            "meaningful pauses",
            "intellectual honesty",
        ):
            self.assertIn(requirement, system)
        self.assertTrue(prompt)

    def test_english_lesson_prompt_targets_human_teacher_quality(self):
        system, _ = self.engine._build_prompt(
            "physics", "student's requested concept", "English", "intermediate"
        )
        for requirement in (
            "one-to-one educator",
            "cause to effect",
            "misconceptions",
            "natural spoken English",
            "meaningful pauses",
            "uncertainty",
        ):
            self.assertIn(requirement, system)

    def test_prompts_do_not_assume_a_fixed_curriculum(self):
        for language in ("Bengali", "English"):
            system, prompt = self.engine._build_prompt(
                "mathematics", "a learner's question", language, "advanced"
            )
            self.assertIn("never assume a country, curriculum", system)
            self.assertTrue(prompt)


if __name__ == "__main__":
    unittest.main()
