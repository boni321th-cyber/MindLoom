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
        self.assertIn("equals", self.engine.prepare_text("x = 2"))
        self.assertEqual(self.engine.prepare_text("  বিয়োগ  "), "বিয়োগ।")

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

    def test_concurrent_same_text_generates_once_and_releases_key_lock(self):
        import threading
        import time
        from concurrent.futures import ThreadPoolExecutor

        calls = []
        calls_lock = threading.Lock()

        def fake_generate(text, voice, destination):
            with calls_lock:
                calls.append(text)
            time.sleep(0.05)
            destination.write_bytes(b"ID3-shared-audio")

        with patch.object(self.engine, "_generate", side_effect=fake_generate):
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(
                    lambda _: self.engine.generate_voice("একই প্রশ্ন", "bengali"),
                    range(2),
                ))

        self.assertEqual(results[0], results[1])
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.engine._key_locks, {})

    def test_last_error_is_isolated_per_request_thread(self):
        import threading

        seen = []

        def worker():
            self.engine.last_error = "worker_failure"
            seen.append(self.engine.last_error)

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()

        self.assertEqual(seen, ["worker_failure"])
        self.assertIsNone(self.engine.last_error)


    def test_auto_language_detection_uses_bengali_script(self):
        self.assertEqual(self.engine.detect_language("আচ্ছা, এবার দেখি।", "auto"), "bengali")

    def test_auto_language_detection_uses_english_script(self):
        self.assertEqual(self.engine.detect_language("Let us understand the idea.", "auto"), "english")

    def test_explicit_language_overrides_script_detection(self):
        self.assertEqual(self.engine.detect_language("Hello পৃথিবী", "bn-IN"), "bengali")
        self.assertEqual(self.engine.detect_language("বাংলা text", "English"), "english")

    def test_voice_delivery_settings_are_configurable(self):
        with patch.dict("os.environ", {
            "MINDLOOM_TTS_BENGALI_VOICE": "bn-IN-SwaraNeural",
            "MINDLOOM_TTS_ENGLISH_VOICE": "en-GB-SoniaNeural",
            "MINDLOOM_TTS_RATE": "-5%",
            "MINDLOOM_TTS_PITCH": "+0Hz",
            "MINDLOOM_TTS_VOLUME": "+0%",
        }):
            engine = VoiceEngine(self.temp.name)
        self.assertEqual(engine.voices["bengali"], "bn-IN-SwaraNeural")
        self.assertEqual(engine.voices["english"], "en-GB-SoniaNeural")
        self.assertEqual(engine.rate, "-5%")

    def test_prepare_text_removes_markdown_without_losing_spoken_words(self):
        self.assertEqual(self.engine.prepare_text("## **মূল ধারণা**\n- x = 2"), "মূল ধারণা\nx সমান 2।")


    def test_english_math_is_spoken_in_english(self):
        spoken = self.engine.prepare_text("x = 2 + 3 × 4, y = 16 ÷ 2, z²", "english")
        self.assertIn("equals", spoken)
        self.assertIn("plus", spoken)
        self.assertIn("times", spoken)
        self.assertIn("divided by", spoken)
        self.assertIn("squared", spoken)
        self.assertNotIn("সমান", spoken)

    def test_bengali_math_is_spoken_in_bengali(self):
        spoken = self.engine.prepare_text("x = ২ + ৩ × ৪, y²", "bengali")
        self.assertIn("সমান", spoken)
        self.assertIn("যোগ", spoken)
        self.assertIn("গুণ", spoken)
        self.assertIn("বর্গ", spoken)
        self.assertNotIn("equals", spoken)

    def test_auto_math_language_follows_explanation_script(self):
        self.assertIn("equals", self.engine.prepare_text("If x = 2, then x² is 4."))
        self.assertIn("সমান", self.engine.prepare_text("যদি x = ২ হয়, তবে x² = ৪।"))


    def test_punctuation_adds_a_natural_sentence_ending(self):
        self.assertEqual(self.engine.prepare_text("আচ্ছা, এবার দেখি", "bengali"), "আচ্ছা, এবার দেখি।")
        self.assertEqual(self.engine.prepare_text("Now let us begin", "english"), "Now let us begin.")

    def test_existing_sentence_punctuation_is_preserved(self):
        self.assertEqual(self.engine.prepare_text("That is correct!", "english"), "That is correct!")
        self.assertEqual(self.engine.prepare_text("এটাই সঠিক।", "bengali"), "এটাই সঠিক।")

    def test_hyphenated_words_and_slashes_are_not_spoken_as_math(self):
        english = self.engine.prepare_text("Cause-and-effect / input-output relationship.", "english")
        self.assertIn("Cause-and-effect / input-output", english)
        self.assertNotIn("minus", english)
        self.assertNotIn("divided by", english)

    def test_generate_voice_auto_selects_english_voice(self):
        with patch.object(
            self.engine, "_generate",
            side_effect=lambda text, voice, destination: destination.write_bytes(b"audio"),
        ) as generate:
            result = self.engine.generate_voice("Let us understand photosynthesis.", "auto")
        self.assertIsNotNone(result)
        self.assertEqual(generate.call_args.args[1], "en-US-AriaNeural")

if __name__ == "__main__":
    unittest.main()
