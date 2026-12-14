import base64
import tempfile
import unittest
from pathlib import Path

from src.engines.lesson_pipeline import _contains_mpeg_audio_frame, prepare_lesson_step


class FakeVoice:
    def __init__(self, folder, payload):
        self.folder = Path(folder)
        self.payload = payload
        self.calls = []

    def generate_voice(self, text, lang="bengali"):
        self.calls.append((text, lang))
        path = self.folder / f"voice-{len(self.calls)}.mp3"
        path.write_bytes(self.payload)
        return path


class LessonPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        # MPEG-1 Layer III, 128 kbps, 44.1 kHz: one complete 417-byte frame.
        self.valid_frame = bytes.fromhex("FF FB 90 64") + bytes(413)

    def tearDown(self):
        self.temp.cleanup()

    def test_accepts_complete_mpeg_frame(self):
        self.assertTrue(_contains_mpeg_audio_frame(self.valid_frame))

    def test_accepts_id3_prefixed_mpeg_frame(self):
        tag = b"ID3\x04\x00\x00\x00\x00\x00\x00"
        self.assertTrue(_contains_mpeg_audio_frame(tag + self.valid_frame))

    def test_rejects_arbitrary_nonempty_bytes_masquerading_as_mp3(self):
        self.assertFalse(_contains_mpeg_audio_frame(b"audio:hello"))
        voice = FakeVoice(self.temp.name, b"audio:hello")
        result = prepare_lesson_step({"say": "শোনো", "text": "বোর্ড"}, voice)
        self.assertEqual(result["audio"], "")
        self.assertEqual(result["audio_mime"], "")
        self.assertEqual(result["handwriting"]["text"], "বোর্ড")

    def test_valid_audio_is_attached_to_the_same_handwriting_step(self):
        voice = FakeVoice(self.temp.name, self.valid_frame)
        result = prepare_lesson_step({"say": "শোনো", "text": "বাংলা লেখা"}, voice)
        self.assertEqual(result["audio_mime"], "audio/mpeg")
        self.assertEqual(base64.b64decode(result["audio"]), self.valid_frame)
        self.assertEqual(result["handwriting"]["audio"], result["audio"])
        self.assertEqual(result["handwriting"]["text"], "বাংলা লেখা")

    def test_rejects_truncated_or_reserved_headers(self):
        self.assertFalse(_contains_mpeg_audio_frame(bytes.fromhex("FF FB 90 64")))
        self.assertFalse(_contains_mpeg_audio_frame(bytes.fromhex("FF EB 90 64") + bytes(500)))
        self.assertFalse(_contains_mpeg_audio_frame(b"ID3"))

    def test_rejects_invalid_step_and_more_payload(self):
        voice = FakeVoice(self.temp.name, self.valid_frame)
        with self.assertRaises(ValueError):
            prepare_lesson_step("not a step", voice)
        with self.assertRaises(ValueError):
            prepare_lesson_step({"say": "ok", "text": "ok", "more": []}, voice)


if __name__ == "__main__":
    unittest.main()
