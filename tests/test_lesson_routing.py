import unittest
from unittest.mock import patch

import streamlit  # noqa: F401
from src.lesson_service import get_lesson


class FakeCache:
    def get(self, key):
        return None

    def get_or_create(self, key, factory, ttl_seconds):
        return factory()


class FakeAI:
    def generate_lesson(self, subject, topic, language, level):
        return {"title": subject + " test lesson", "steps": [{"say": "test", "text": topic}],
                "_model": "integration-test", "_level": level}


class LessonRoutingIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.managers = {"cache": FakeCache(), "ai": FakeAI()}

    def route(self, subject, topic):
        lesson, status = get_lesson(self.managers, subject, topic, "beginner")
        self.assertIsNotNone(lesson, (subject, status))
        self.assertIn("steps", lesson)
        return status, lesson

    def test_deterministic_engine_subject_routes(self):
        cases = [
            ("math", "2x + 3 = 7"),
            ("math", "x² - 5x + 6 = 0"),
            ("math", "y = x² - 3x + 2"),
            ("physics", "20 m/s বেগে 30° কোণে ছোড়া বল"),
            ("chemistry", "H2 + O2 -> H2O"),
            ("science", "সালোকসংশ্লেষণ"),
            ("statistics", "sample variance 2, 4, 6"),
            ("ict", "1010 binary"),
            ("economics", "Qd=100-2P; Qs=20+2P"),
        ]
        for subject, topic in cases:
            with self.subTest(subject=subject, topic=topic):
                self.route(subject, topic)

    def test_checked_note_subjects_route_to_ai_only_with_reference(self):
        for subject in ("biology", "geography", "history"):
            with self.subTest(subject=subject), patch("src.lesson_service.load_reference", return_value={"checked": True}):
                status, _ = self.route(subject, "verified lesson topic")
                self.assertEqual(status, "ai")

    def test_unchecked_note_subjects_are_blocked(self):
        for subject in ("biology", "geography", "history"):
            with self.subTest(subject=subject), patch("src.lesson_service.load_reference", return_value=None):
                lesson, status = get_lesson(self.managers, subject, "lesson topic", "beginner")
                self.assertIsNone(lesson)
                self.assertEqual(status, "no_notes")

    def test_invalid_ai_lesson_is_rejected_at_service_boundary(self):
        with patch("src.lesson_service._generate", return_value={"title": "bad", "steps": [{}]}):
            lesson, status = get_lesson(self.managers, "english", "sample topic", "beginner")
        self.assertIsNone(lesson)
        self.assertEqual(status, "invalid_lesson")

    def test_remaining_ai_subjects_route_through_ai(self):
        for subject in ("bangla", "english"):
            with self.subTest(subject=subject):
                status, _ = self.route(subject, "a sample topic")
                self.assertEqual(status, "ai")


if __name__ == "__main__":
    unittest.main()
