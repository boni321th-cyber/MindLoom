import unittest
from unittest.mock import Mock, patch

from api.index import LessonRequest, _create_lesson


VALID_LESSON = {
    "title": "পরীক্ষামূলক পাঠ",
    "steps": [
        {"say": "প্রথম ধারণাটি বুঝি।", "draw": {"type": "text", "content": "মূল ধারণা"}},
        {"say": "এবার নিয়মটি প্রয়োগ করি।", "draw": {"type": "text", "content": "নিয়ম → প্রয়োগ"}},
        {"say": "এখন নিজে একটি প্রশ্ন চেষ্টা করো।", "draw": {"type": "text", "content": "অনুশীলন"}},
    ],
}


class GlobalEngineApiTests(unittest.TestCase):
    def setUp(self):
        self.ai = Mock()
        self.ai.generate_lesson.return_value = VALID_LESSON
        self.router = Mock()
        self.router.return_value.understand.return_value = {
            "ok": True,
            "subject": "mathematics",
            "intent": "explain",
            "topic": "পরীক্ষা",
            "level": "beginner",
            "language": "Bengali",
        }

    @patch("api.index._ai")
    @patch("api.index.QuestionRouter")
    def test_three_core_subjects_use_adapters_over_shared_global_instance(self, router_cls, ai_factory):
        ai_factory.return_value = self.ai
        router_cls.return_value = self.router.return_value
        subjects = [
            "mathematics", "physics", "chemistry", "biology", "geography",
            "ict", "statistics", "economics", "bangla", "english",
            "electronics", "astronomy", "music",
        ]
        for subject in subjects:
            with self.subTest(subject=subject):
                result = _create_lesson(LessonRequest(question="একটি ধারণা বুঝিয়ে দাও", subject=subject))
                self.assertTrue(result["ok"])
                expected_engine = {"mathematics": "Mathematics Engine", "physics": "Physics Engine", "chemistry": "Chemistry Engine"}.get(subject, "Global Learning Engine")
                self.assertEqual(result["engine_execution"]["engine"], expected_engine)
                self.assertEqual(self.ai.generate_lesson.call_args.args[0], subject)


    @patch("src.engines.global_capabilities.execute_global_capability")
    @patch("api.index._ai")
    @patch("api.index.QuestionRouter")
    def test_domain_query_skips_calculator_and_uses_global_engine(self, router_cls, ai_factory, execute):
        ai_factory.return_value = self.ai
        router = self.router.return_value
        router.understand.return_value = {
            "ok": True, "subject": "physics", "intent": "explain",
            "topic": "নিউটনের সূত্র", "level": "beginner", "language": "Bengali",
            "engine_capability": "domain_query",
            "engine_payload": {"query": "নিউটনের সূত্র কী?"},
        }
        router_cls.return_value = router
        result = _create_lesson(LessonRequest(question="নিউটনের সূত্র কী?", subject="physics"))
        self.assertTrue(result["ok"])
        execute.assert_not_called()
        self.assertIsNone(self.ai.generate_lesson.call_args.kwargs["execution_evidence"])

    @patch("api.index._ai")
    @patch("api.index.QuestionRouter")
    def test_generation_failure_is_not_reported_as_success(self, router_cls, ai_factory):
        ai_factory.return_value = self.ai
        router_cls.return_value = self.router.return_value
        self.ai.generate_lesson.return_value = {
            "title": "পাঠ তৈরি করা যায়নি",
            "steps": VALID_LESSON["steps"],
            "_model": "fallback",
            "_reason": "generation_failed",
        }
        result = _create_lesson(LessonRequest(question="একটি ধারণা বুঝিয়ে দাও", subject="biology"))
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage"], "global_engine_generation")


if __name__ == "__main__":
    unittest.main()
