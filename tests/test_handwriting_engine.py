import base64
import unittest

from src.engines.handwriting_engine import HandwritingEngine


class HandwritingEngineTests(unittest.TestCase):
    def test_generates_html_and_escapes_script_delimiters(self):
        html = HandwritingEngine.generate_html("</script><script>alert(1)</script>")
        self.assertIn(r"\u003c/script\u003e", html)
        self.assertNotIn("</script><script>alert(1)", html)

    def test_embeds_valid_base64_audio(self):
        audio = base64.b64encode(b"fake-mp3").decode("ascii")
        html = HandwritingEngine.generate_html("বাংলা পাঠ", audio)
        self.assertIn("data:audio/mp3;base64," + audio, html)

    def test_prepares_shared_timeline_payload(self):
        payload = HandwritingEngine.prepare_step("বাংলা লেখা", "")
        self.assertEqual(payload, {"text": "বাংলা লেখা", "audio": ""})

    def test_rejects_invalid_audio_payload(self):
        with self.assertRaises(ValueError):
            HandwritingEngine.generate_html("test", "not base64!")

    def test_rejects_oversized_text(self):
        with self.assertRaises(ValueError):
            HandwritingEngine.generate_html("x" * 20001)


if __name__ == "__main__":
    unittest.main()
