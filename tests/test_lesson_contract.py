import unittest

from src.engines.lesson_contract import (
    LessonContractError,
    normalize_language,
    validate_lesson,
)


class LessonContractTests(unittest.TestCase):
    def test_normalizes_language_aliases(self):
        self.assertEqual(normalize_language("bn-BD"), "Bengali")
        self.assertEqual(normalize_language("en-US"), "English")
        self.assertEqual(normalize_language("unknown"), "Bengali")

    def test_validates_and_detaches_lesson_steps(self):
        source = {"title": "Algebra", "steps": [{"say": "শুরু", "text": "2 + 2"}]}
        result = validate_lesson(source, topic="Algebra", level="beginner")
        self.assertEqual(result["language"], "Bengali")
        result["steps"][0]["text"] = "changed"
        self.assertEqual(source["steps"][0]["text"], "2 + 2")

    def test_rejects_invalid_step_shapes_and_empty_steps(self):
        for steps in ([], ["bad"], [{}], [None]):
            with self.subTest(steps=steps), self.assertRaises(LessonContractError):
                validate_lesson({"steps": steps})

    def test_rejects_oversized_or_non_string_content(self):
        with self.assertRaises(LessonContractError):
            validate_lesson({"steps": [{"say": "x" * 5001}]})
        with self.assertRaises(LessonContractError):
            validate_lesson({"steps": [{"text": 123}]})

    def test_rejects_invalid_diagram_container_and_level(self):
        with self.assertRaises(LessonContractError):
            validate_lesson({"steps": [{"text": "ok"}], "_diagrams": []})
        with self.assertRaises(LessonContractError):
            validate_lesson({"steps": [{"text": "ok"}]}, level="expert")


if __name__ == "__main__":
    unittest.main()
