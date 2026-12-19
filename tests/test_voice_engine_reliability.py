import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.engines.voice_engine import VoiceEngine


class VoiceEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.engine = VoiceEngine(self.temp.name, timeout=2)

    def tearDown(self):
        self.temp.cleanup()

    def test_empty_text_is_rejected(self):
        self.assertIsNone(self.engine.generate_voice("   "))
        self.assertEqual(self.engine.last_error, "empty_text")

    def test_bengali_and_english_voice_selection(self):
        self.assertEqual(self.engine.voices["bengali"], "bn-BD-NabanitaNeural")
        self.assertEqual(self.engine.voices["english"], "en-US-AriaNeural")

    def test_prepare_text(self):
        self.assertIn("সমান", self.engine.prepare_text("x = 2"))
        self.assertEqual(self.engine.prepare_text("  বিয়োগ  "), "বিয়োগ")

    def test_cache_key_uses_sha256_and_returns_cached_audio(self):
        fake = Path(self.temp.name) / "fake.mp3"
        fake.write_bytes(b"ID3-fake-audio")
        with patch.object(self.engine, "_generate", side_effect=lambda text, voice, path: path.write_bytes(b"ID3-fake-audio")) as generate:
            first = self.engine.generate_voice("Hello", "english")
            second = self.engine.generate_voice("Hello", "english")
        self.assertEqual(first, second)
        self.assertEqual(first.suffix, ".mp3")
        self.assertEqual(first.stat().st_size, len(b"ID3-fake-audio"))
        generate.assert_called_once()

    def test_provider_failure_is_reported_and_not_cached(self):
        with patch.object(self.engine, "_generate", side_effect=RuntimeError("provider offline")):
            self.assertIsNone(self.engine.generate_voice("Hello", "english"))
        self.assertIn("provider offline", self.engine.last_error)
        self.assertEqual(list(Path(self.temp.name).glob("*.mp3")), [])

    def test_language_aliases(self):
        with patch.object(self.engine, "_generate", side_effect=lambda text, voice, path: path.write_bytes(b"audio")) as generate:
            self.engine.generate_voice("হ্যালো", "বাংলা")
        self.assertEqual(generate.call_args.args[1], "bn-BD-NabanitaNeural")

    def test_unknown_language_fails_closed_without_calling_provider(self):
        with patch.object(self.engine, "_generate") as generate:
            self.assertIsNone(self.engine.generate_voice("Hello", "French"))
        self.assertEqual(self.engine.last_error, "unsupported_voice_language")
        generate.assert_not_called()

    def test_non_text_and_oversized_narration_are_rejected(self):
        with patch.object(self.engine, "_generate") as generate:
            self.assertIsNone(self.engine.generate_voice({"text": "Hello"}, "english"))
            self.assertEqual(self.engine.last_error, "voice_text_must_be_text")
            self.assertIsNone(self.engine.generate_voice("x" * (self.engine.MAX_TEXT_CHARS + 1), "english"))
            self.assertEqual(self.engine.last_error, "voice_text_too_long")
        generate.assert_not_called()

    def test_language_normalization_accepts_explicit_supported_aliases(self):
        self.assertEqual(self.engine._normalise_language("bn_BD"), "bengali")
        self.assertEqual(self.engine._normalise_language("en-GB"), "english")
        self.assertEqual(self.engine._normalise_language(None), "bengali")

    def test_key_lock_registry_is_cleaned_after_distinct_narrations(self):
        with patch.object(self.engine, "_generate",
                          side_effect=lambda text, voice, path: path.write_bytes(b"audio")):
            for index in range(25):
                self.assertIsNotNone(self.engine.generate_voice(f"Unique narration {index}", "english"))
        self.assertEqual(self.engine._key_locks, {})

    def test_timeout_keeps_same_key_locked_until_worker_finishes(self):
        import threading

        started = threading.Event()
        finish = threading.Event()
        calls = []

        def slow_generate(text, voice, path):
            calls.append(text)
            started.set()
            finish.wait(3)
            path.write_bytes(b"audio")

        self.engine.timeout = 1
        first_result = []
        second_result = []
        with patch.object(self.engine, "_generate", side_effect=slow_generate):
            first = threading.Thread(
                target=lambda: first_result.append(self.engine.generate_voice("same text", "english"))
            )
            first.start()
            self.assertTrue(started.wait(1.5))
            first.join(1.5)
            self.assertFalse(first.is_alive())
            self.assertEqual(first_result, [None])
            second = threading.Thread(
                target=lambda: second_result.append(self.engine.generate_voice("same text", "english"))
            )
            second.start()
            threading.Event().wait(0.1)
            self.assertEqual(len(calls), 1, "retry must wait for timed-out worker cleanup")
            finish.set()
            second.join(2)
            self.assertFalse(second.is_alive())
        self.assertEqual(len(calls), 2)
        self.assertIsNotNone(second_result[0])
        self.assertEqual(self.engine._key_locks, {})


if __name__ == "__main__":
    unittest.main()
