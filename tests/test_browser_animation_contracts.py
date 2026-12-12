import unittest
from src.engines.handwriting_engine import HandwritingEngine
from src.engines.lesson_player import LessonPlayer


class BrowserLoopContractTests(unittest.TestCase):
    def test_handwriting_does_not_autoplay(self):
        html = HandwritingEngine.generate_html("বাংলা লেখা", "")
        self.assertNotIn("controls autoplay", html)
        self.assertIn('controls preload="metadata"', html)

    def test_handwriting_loop_is_audio_driven(self):
        html = HandwritingEngine.generate_html("একটি দীর্ঘ বাক্য", "")
        self.assertIn('["play", "playing", "timeupdate", "seeking", "seeked"', html)
        self.assertIn("if (!player.paused && !player.ended)", html)
        self.assertIn("cancelAnimationFrame(frameId)", html)

    def test_lesson_player_loop_stops_when_paused(self):
        html = LessonPlayer.generate_html([], "test")
        self.assertIn("if (!player.paused && !player.ended) scheduleRender()", html)
        self.assertIn("player.addEventListener(name, scheduleRender)", html)
        self.assertIn("cancelAnimationFrame(renderFrame)", html)


if __name__ == "__main__":
    unittest.main()
