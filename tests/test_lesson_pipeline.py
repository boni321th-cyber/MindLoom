import base64
import tempfile
import unittest
from pathlib import Path

from src.engines.lesson_pipeline import prepare_lesson_step


class FakeVoice:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.calls = []

    def generate_voice(self, text, lang="bengali"):
        self.calls.append((text, lang))
        path = self.folder / f"voice-{len(self.calls)}.mp3"
        path.write_bytes(("audio:" + text).encode("utf-8"))
        return path


class FailingVoice:
    def __init__(self, path):
        self.path = path

    def generate_voice(self, text, lang="bengali"):
        return self.path


class LessonPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.voice = FakeVoice(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_audio_and_handwriting_share_one_step_payload(self):
        item = {"say": "শোনো", "text": "বাংলা লেখা"}
        result = prepare_lesson_step(item, self.voice)
        self.assertEqual(result["handwriting"]["text"], item["text"])
        self.assertEqual(result["handwriting"]["audio"], result["audio"])
        self.assertEqual(result["audio_mime"], "audio/mpeg")
        decoded = base64.b64decode(result["audio"])
        self.assertEqual(decoded, "audio:শোনো".encode("utf-8"))

    def test_more_explanation_gets_its_own_narration_payload(self):
        result = prepare_lesson_step(
            {"say": "মূল কথা", "text": "লেখা", "more": {"say": "আরও সহজ করে", "lines": ["এক", "দুই"]}},
            self.voice,
        )
        self.assertEqual(len(self.voice.calls), 2)
        self.assertEqual(result["more"]["audio_mime"], "audio/mpeg")
        self.assertEqual(
            base64.b64decode(result["more"]["audio"]),
            "audio:আরও সহজ করে".encode("utf-8"),
        )

    def test_missing_audio_keeps_text_and_disables_mime(self):
        result = prepare_lesson_step({"say": "কণ্ঠ নেই", "text": "পাঠ"}, FailingVoice(None))
        self.assertEqual(result["audio"], "")
        self.assertEqual(result["audio_mime"], "")
        self.assertEqual(result["handwriting"]["text"], "পাঠ")

    def test_stale_test_output_is_never_embedded(self):
        stale = Path(self.temp.name) / "test_output.mp3"
        stale.write_bytes(b"stale")
        result = prepare_lesson_step({"say": "test", "text": "text"}, FailingVoice(stale))
        self.assertEqual(result["audio"], "")

    def test_rejects_invalid_step_and_more_payload(self):
        with self.assertRaises(ValueError):
            prepare_lesson_step("not a step", self.voice)
        with self.assertRaises(ValueError):
            prepare_lesson_step({"say": "ok", "text": "ok", "more": []}, self.voice)


if __name__ == "__main__":
    unittest.main()
