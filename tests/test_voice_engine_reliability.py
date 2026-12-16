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
        self.assertEqual(generate.call_args.args[1], "bn-IN-TanishaaNeural")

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


if __name__ == "__main__":
    unittest.main()
