import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.engines.voice_engine import VoiceEngine


class FakeCommunicate:
    calls = 0
    failure = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs

    async def save(self, path):
        type(self).calls += 1
        if type(self).failure:
            raise type(self).failure
        Path(path).write_bytes(b"fake-mp3")


class VoiceEngineTests(unittest.TestCase):
    def setUp(self):
        FakeCommunicate.calls = 0
        FakeCommunicate.failure = None
        self.temp = tempfile.TemporaryDirectory()
        self.engine = VoiceEngine(self.temp.name, timeout=2)

    def tearDown(self):
        self.temp.cleanup()

    def test_prepare_text_and_empty_input(self):
        self.assertIn("সমান", self.engine.prepare_text("x = 2"))
        self.assertIsNone(self.engine.generate_voice("   "))

    def test_generates_audio_and_returns_cache_hit(self):
        with patch("src.engines.voice_engine.edge_tts.Communicate", FakeCommunicate):
            first = self.engine.generate_voice("একটি পরীক্ষা", "bengali")
            second = self.engine.generate_voice("একটি পরীক্ষা", "bengali")
        self.assertIsInstance(first, Path)
        self.assertEqual(first, second)
        self.assertEqual(first.read_bytes(), b"fake-mp3")
        self.assertEqual(FakeCommunicate.calls, 1)

    def test_provider_failure_is_reported_without_stale_fallback(self):
        FakeCommunicate.failure = RuntimeError("offline")
        with patch("src.engines.voice_engine.edge_tts.Communicate", FakeCommunicate):
            result = self.engine.generate_voice("test audio", "english")
        self.assertIsNone(result)
        self.assertIn("offline", self.engine.last_error)

    def test_provider_timeout_cancels_generation(self):
        async def slow_save(text, voice, destination):
            await asyncio.sleep(0.1)

        self.engine.timeout = 0.01
        with patch.object(self.engine, "_save", slow_save):
            result = self.engine.generate_voice("slow audio", "english")
        self.assertIsNone(result)
        self.assertIn("TimeoutError", self.engine.last_error)

    def test_oversized_input_is_rejected(self):
        self.assertIsNone(self.engine.generate_voice("x" * 5001))


if __name__ == "__main__":
    unittest.main()
