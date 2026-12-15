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
        self.assertEqual(self.engine.voices["bengali"], "bn-IN-TanishaaNeural")
        self.assertEqual(self.engine.voices["english"], "en-US-AriaNeural")

    def test_prepare_text(self):
        self.assertIn("সমান", self.engine.prepare_text("x = 2"))
        self.assertEqual(self.engine.prepare_text("  বিয়োগ  "), "বিয়োগ")

    def test_cache_key_uses_sha256_and_returns_cached_audio(self):
        valid_mp3 = bytes.fromhex("FF FB 90 64") + bytes(413)
        with patch.object(self.engine, "_generate", side_effect=lambda text, voice, path: path.write_bytes(valid_mp3)) as generate:
            first = self.engine.generate_voice("Hello", "english")
            second = self.engine.generate_voice("Hello", "english")
        self.assertIsNotNone(first)
        self.assertEqual(first, second)
        self.assertEqual(first.suffix, ".mp3")
        self.assertEqual(first.read_bytes(), valid_mp3)
        generate.assert_called_once()

    def test_provider_failure_is_reported_and_not_cached(self):
        with patch.object(self.engine, "_generate", side_effect=RuntimeError("provider offline")):
            self.assertIsNone(self.engine.generate_voice("Hello", "english"))
        self.assertIn("provider offline", self.engine.last_error)
        self.assertEqual(list(Path(self.temp.name).glob("*.mp3")), [])

    def test_language_aliases(self):
        valid_mp3 = bytes.fromhex("FF FB 90 64") + bytes(413)
        with patch.object(self.engine, "_generate", side_effect=lambda text, voice, path: path.write_bytes(valid_mp3)) as generate:
            generated = self.engine.generate_voice("হ্যালো", "বাংলা")
        self.assertIsNotNone(generated)
        self.assertEqual(generate.call_args.args[1], "bn-IN-TanishaaNeural")


if __name__ == "__main__":
    unittest.main()
