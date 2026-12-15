import unittest

from src.engines.lesson_quality import validate_lesson_quality


def sample_lesson():
    return {
        "title": "সমীকরণ",
        "steps": [
            {"say": "সমীকরণে দুই পাশ সমান থাকে।", "draw": {"type": "text", "content": "x + 2 = 5"}},
            {"say": "অজানা রাশি একা করতে দুই পাশ থেকে দুই বিয়োগ করি।", "draw": {"type": "text", "content": "x + 2 - 2 = 5 - 2"}},
            {"say": "তাই x এর মান তিন। এবার একই নিয়মে একটি প্রশ্ন চেষ্টা করো।", "draw": {"type": "text", "content": "x = 3"}},
        ],
    }


class LessonQualityTests(unittest.TestCase):
    def test_accepts_clear_bengali_lesson(self):
        self.assertEqual(validate_lesson_quality(sample_lesson()), [])

    def test_rejects_three_or_more_spoken_sentences(self):
        lesson = sample_lesson()
        lesson["steps"][0]["say"] = "প্রথম বাক্য। দ্বিতীয় বাক্য। তৃতীয় বাক্য।"
        self.assertTrue(any("more than two" in issue for issue in validate_lesson_quality(lesson)))

    def test_rejects_empty_board_content(self):
        lesson = sample_lesson()
        lesson["steps"][1]["draw"]["content"] = " "
        self.assertTrue(any("empty board" in issue for issue in validate_lesson_quality(lesson)))

    def test_rejects_board_with_more_than_four_lines(self):
        lesson = sample_lesson()
        lesson["steps"][0]["draw"]["content"] = "এক\nদুই\nতিন\nচার\nপাঁচ"
        self.assertTrue(any("more than four" in issue for issue in validate_lesson_quality(lesson)))

    def test_decimal_point_is_not_a_sentence_boundary(self):
        lesson = sample_lesson()
        lesson["steps"][0]["say"] = "০.৫ হলো একের অর্ধেক।"
        self.assertEqual(validate_lesson_quality(lesson), [])

    def test_rejects_english_spoken_text_when_bengali_requested(self):
        lesson = sample_lesson()
        lesson["steps"][0]["say"] = "This is an equation."
        self.assertTrue(any("not written primarily in Bengali" in issue for issue in validate_lesson_quality(lesson)))

    def test_accepts_english_lesson_when_requested(self):
        lesson = {
            "title": "An equation",
            "steps": [
                {"say": "An equation states that two expressions are equal.", "draw": {"type": "text", "content": "x + 2 = 5"}},
                {"say": "Subtract two from both sides to isolate x.", "draw": {"type": "text", "content": "x = 5 - 2"}},
                {"say": "Therefore x equals three. Try one similar question.", "draw": {"type": "text", "content": "x = 3"}},
            ],
        }
        self.assertEqual(validate_lesson_quality(lesson, voice_lang="English"), [])


if __name__ == "__main__":
    unittest.main()
