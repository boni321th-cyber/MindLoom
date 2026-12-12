import unittest

from src.engines.lesson_player import LessonPlayer


class LessonPlayerTests(unittest.TestCase):
    def test_renders_step_and_diagram_payloads(self):
        html = LessonPlayer.generate_html(
            [{"say": "পাঠ শুরু", "text": "প্রথম ধাপ"}],
            "MindLoom",
            {"diagram1": {"title": "ছক", "nodes": [], "edges": []}},
        )
        self.assertIn("প্রথম ধাপ", html)
        self.assertIn("diagram1", html)
        self.assertIn("MindLoom", html)

    def test_includes_shared_clock_handwriting_canvas(self):
        html = LessonPlayer.generate_html([{
            "say": "লিখছি",
            "text": "বাংলা লেখা",
            "handwriting": {"text": "বাংলা লেখা", "audio": ""},
        }])
        self.assertIn("handwriting-canvas", html)
        self.assertIn("step.handwriting.text", html)
        self.assertIn("player.currentTime", html)

    def test_escapes_script_closing_sequences_in_student_content(self):
        html = LessonPlayer.generate_html([{"say": "</script><script>alert(1)", "text": "নিরাপদ"}])
        self.assertIn(r"<\/script>", html)
        self.assertNotIn("</script><script>alert(1)", html)

    def test_rejects_invalid_or_excessive_payloads(self):
        with self.assertRaises(ValueError):
            LessonPlayer.generate_html([])
        with self.assertRaises(ValueError):
            LessonPlayer.generate_html(["not an object"])
        with self.assertRaises(ValueError):
            LessonPlayer.generate_html([{"say": "x" * 5001}])
        with self.assertRaises(ValueError):
            LessonPlayer.generate_html([{"say": "ok"}], diagrams=[])


if __name__ == "__main__":
    unittest.main()
