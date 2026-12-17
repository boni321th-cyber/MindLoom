"""Regression tests for structured writing and synchronized lesson narration.

All text is synthetic and ephemeral; no learner data or fixed curriculum is stored.
"""
import tempfile
import unittest
from pathlib import Path

from src.engines.lesson_pipeline import prepare_lesson_step
from src.engines.response_contract import validate_response


class FakeVoiceEngine:
    def __init__(self, root, fail=False):
        self.root = Path(root)
        self.fail = fail
        self.calls = []

    def generate_voice(self, text, lang="bengali"):
        self.calls.append((text, lang))
        if self.fail:
            return None
        path = self.root / f"audio-{len(self.calls)}.mp3"
        path.write_bytes(("FAKE-MP3:" + text).encode("utf-8"))
        return path


class WritingVoiceIntegrationTests(unittest.TestCase):
    def test_structured_bengali_and_english_teacher_writing_is_preserved(self):
        payload = {
            "title": "একটি ধারণা / A concept",
            "blocks": [
                {"type": "heading", "content": "মূল ধারণা"},
                {"type": "paragraph", "content": "প্রথমে কারণটি বুঝি, তারপর ফলাফল দেখি।"},
                {"type": "paragraph", "content": "First understand the cause, then examine the result."},
                {"type": "numbered_list", "items": ["ধাপ এক", "Step two"]},
                {"type": "warning", "content": "উদাহরণটি ব্যাখ্যার জন্য; সর্বজনীন নিয়ম নয়।"},
            ],
        }
        result = validate_response(payload)
        self.assertTrue(result["ok"])
        self.assertEqual(result["title"], payload["title"])
        self.assertEqual(result["blocks"], payload["blocks"])

    def test_writing_contract_rejects_malformed_table_and_empty_list(self):
        malformed_table = validate_response({
            "blocks": [{"type": "table", "headers": ["A", "B"], "rows": [["only A"]]}]}
        })
        empty_list = validate_response({
            "blocks": [{"type": "bullet_list", "items": []}]
        })
        self.assertFalse(malformed_table["ok"])
        self.assertFalse(empty_list["ok"])

    def test_written_board_text_and_voice_audio_stay_synchronized(self):
        with tempfile.TemporaryDirectory() as root:
            voice = FakeVoiceEngine(root)
            lesson = {
                "say": "প্রথমে সমীকরণের দুই পাশের মান সমান রাখি।",
                "text": "x + 2 = 5",
            }
            result = prepare_lesson_step(lesson, voice)
            self.assertEqual(result["handwriting"]["text"], lesson["text"])
            self.assertEqual(result["handwriting"]["audio"], result["audio"])
            self.assertEqual(voice.calls, [(lesson["say"], "bengali")])
            self.assertEqual(result["audio_mime"], "audio/mpeg")
            self.assertTrue(result["audio"])

    def test_english_lesson_selects_english_voice(self):
        with tempfile.TemporaryDirectory() as root:
            voice = FakeVoiceEngine(root)
            result = prepare_lesson_step({
                "say": "First, compare both sides of the equation.",
                "text": "x + 2 = 5",
                "voice_language": "en",
            }, voice)
            self.assertTrue(result["audio"])
            self.assertEqual(voice.calls, [
                ("First, compare both sides of the equation.", "english")
            ])

    def test_expanded_explanation_inherits_language_unless_overridden(self):
        with tempfile.TemporaryDirectory() as root:
            voice = FakeVoiceEngine(root)
            prepare_lesson_step({
                "say": "Main explanation.",
                "text": "Board text",
                "language": "english",
                "more": {"say": "Additional explanation."},
            }, voice)
            self.assertEqual([language for _, language in voice.calls],
                             ["english", "english"])

    def test_unknown_voice_language_is_rejected_instead_of_silently_using_english(self):
        with tempfile.TemporaryDirectory() as root:
            voice = FakeVoiceEngine(root)
            with self.assertRaises(ValueError):
                prepare_lesson_step({
                    "say": "Text", "text": "Board", "voice_language": "unknown"
                }, voice)
            self.assertEqual(voice.calls, [])

    def test_more_explanation_gets_its_own_synchronized_audio(self):
        with tempfile.TemporaryDirectory() as root:
            voice = FakeVoiceEngine(root)
            lesson = {
                "say": "এটি মূল ব্যাখ্যা।",
                "text": "মূল বোর্ড লেখা",
                "more": {
                    "say": "এবার একটি অতিরিক্ত ব্যাখ্যা।",
                    "lines": ["প্রথম লাইন", "দ্বিতীয় লাইন"],
                },
            }
            result = prepare_lesson_step(lesson, voice)
            self.assertEqual(len(voice.calls), 2)
            self.assertEqual(result["handwriting"]["audio"], result["audio"])
            self.assertEqual(result["more"]["audio_mime"], "audio/mpeg")
            self.assertNotEqual(result["more"]["audio"], result["audio"])

    def test_voice_provider_failure_keeps_written_lesson_and_empty_audio(self):
        with tempfile.TemporaryDirectory() as root:
            result = prepare_lesson_step(
                {"say": "একটি ব্যাখ্যা", "text": "বোর্ড লেখা"},
                FakeVoiceEngine(root, fail=True),
            )
            self.assertEqual(result["text"], "বোর্ড লেখা")
            self.assertEqual(result["handwriting"]["text"], "বোর্ড লেখা")
            self.assertEqual(result["audio"], "")
            self.assertEqual(result["audio_mime"], "")
            self.assertEqual(result["handwriting"]["audio"], "")

    def test_invalid_lesson_speech_and_board_contracts_are_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            voice = FakeVoiceEngine(root)
            invalid_items = [
                {"say": "", "text": "বোর্ড"},
                {"say": "কথা", "text": None},
                {"say": "কথা", "text": "বোর্ড", "more": {"say": ""}},
                {"say": "কথা", "text": "বোর্ড", "more": {"say": "অতিরিক্ত", "lines": "not-list"}},
            ]
            for item in invalid_items:
                with self.subTest(item=item):
                    with self.assertRaises(ValueError):
                        prepare_lesson_step(item, voice)


if __name__ == "__main__":
    unittest.main()
