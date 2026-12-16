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


    def test_direct_problem_solving_does_not_force_an_unrequested_quiz(self):
        solve_rules = self.engine._level_rules("beginner", "solve")
        teach_rules = self.engine._level_rules("beginner", "explain")
        self.assertNotIn("final step must give one practice question", solve_rules)
        self.assertIn("final step must give one practice question", teach_rules)

    def test_explanation_structure_adapts_to_requested_intent(self):
        _, solve_prompt = self.engine._build_prompt(
            "physics", "calculate the requested result", "English", "intermediate", intent="solve"
        )
        _, explain_prompt = self.engine._build_prompt(
            "physics", "explain the requested principle", "English", "intermediate", intent="explain"
        )
        self.assertIn("omit for other task types", solve_prompt)
        self.assertIn("one practice question", explain_prompt)

    def test_prompt_uses_requested_language_terminology(self):
        system, prompt = self.engine._build_prompt(
            "biology", "explain a biological concept", "English", "beginner"
        )
        self.assertIn("accurate, natural terminology in the requested language", prompt)
        self.assertIn("For Bengali, prefer", prompt)

    def test_direct_tasks_are_not_forced_to_start_with_lesson_motivation(self):
        _, prompt = self.engine._build_prompt(
            "mathematics", "calculate this expression", "English", "beginner", intent="calculate"
        )
        self.assertIn("For solve, calculate, translate, create or other direct tasks, begin with the requested task instead", prompt)

if __name__ == "__main__":
    unittest.main()
