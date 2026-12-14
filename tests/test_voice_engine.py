import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.engines.voice_engine import VoiceEngine


class VoiceEngineAudioValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.engine = VoiceEngine(cache_dir=self.temp.name, timeout=2)
        # One complete MPEG-1 Layer III frame.
        self.valid_mp3 = bytes.fromhex("FF FB 90 64") + bytes(413)

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_provider_audio_is_cached_and_reused(self):
        with patch.object(self.engine, "_generate", side_effect=lambda text, voice, path: path.write_bytes(self.valid_mp3)) as generate:
            first = self.engine.generate_voice("বাংলা পাঠ", "bengali")
            second = self.engine.generate_voice("বাংলা পাঠ", "bengali")
        self.assertIsNotNone(first)
        self.assertEqual(first, second)
        self.assertEqual(first.read_bytes(), self.valid_mp3)
        self.assertEqual(generate.call_count, 1)
        self.assertIsNone(self.engine.last_error)

    def test_non_mp3_provider_payload_is_rejected_and_not_cached(self):
        with patch.object(self.engine, "_generate", side_effect=lambda text, voice, path: path.write_bytes(b"audio:hello")):
            result = self.engine.generate_voice("বাংলা পাঠ", "bengali")
        self.assertIsNone(result)
        self.assertEqual(self.engine.last_error, "voice_provider_returned_invalid_mpeg_audio")
        self.assertEqual(list(Path(self.temp.name).glob("*.mp3")), [])

    def test_corrupt_existing_cache_entry_is_removed_and_regenerated(self):
        text = "বাংলা পাঠ"
        voice = self.engine.voices["bengali"]
        import hashlib
        identity = "\0".join((self.engine.prepare_text(text), voice, self.engine.rate, self.engine.pitch, self.engine.volume, "edge-tts-v1"))
        key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        stale = Path(self.temp.name) / (key + ".mp3")
        stale.write_bytes(b"not an mp3")
        with patch.object(self.engine, "_generate", side_effect=lambda value, selected_voice, path: path.write_bytes(self.valid_mp3)) as generate:
            result = self.engine.generate_voice(text, "bengali")
        self.assertEqual(result, stale)
        self.assertEqual(result.read_bytes(), self.valid_mp3)
        self.assertEqual(generate.call_count, 1)


if __name__ == "__main__":
    unittest.main()
