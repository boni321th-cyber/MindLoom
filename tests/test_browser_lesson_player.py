import base64
import io
import math
import struct
import unittest
import wave

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # Local installs may omit the optional browser-test dependency.
    sync_playwright = None

from src.engines.lesson_player import LessonPlayer


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class LessonPlayerBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch()
        except Exception:
            cls.playwright.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def open_player(self, steps, viewport=(1280, 900), diagrams=None, mock_graph=True):
        page = self.browser.new_page(viewport={"width": viewport[0], "height": viewport[1]})
        mock_jsxgraph = """
          window.JXG = {JSXGraph: {
            initBoard: function(id) {
              const host = document.getElementById(id);
              host.innerHTML = '<svg data-testid="mock-graph" viewBox="0 0 100 100"></svg>';
              return {
                getBoundingBox: () => [ -3, 5, 3, -1 ],
                create: () => ({setAttribute: function(){}, Value: () => 30, X: () => 0, Y: () => 0}),
                update: function(){},
              };
            },
            freeBoard: function(){}
          }};
        """
        if mock_graph:
            page.route("https://cdn.jsdelivr.net/**", lambda route: route.fulfill(
                status=200,
                content_type="text/css" if route.request.url.endswith(".css") else "application/javascript",
                body="" if route.request.url.endswith(".css") else mock_jsxgraph,
            ))
        page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
        page.set_content(LessonPlayer.generate_html(steps, "Browser test", diagrams), wait_until="domcontentloaded")
        page.evaluate("""
            () => {
              window.__rafCalls = 0;
              const nativeRaf = window.requestAnimationFrame.bind(window);
              window.requestAnimationFrame = callback => {
                window.__rafCalls += 1;
                return nativeRaf(callback);
              };
            }
        """)
        return page

    def test_status_regions_and_answer_input_are_accessible(self):
        page = self.open_player([{"say": "উত্তর দাও", "text": "২ + ২", "answers": ["4"]}])
        try:
            self.assertEqual(page.locator("#cap").get_attribute("aria-live"), "polite")
            self.assertEqual(page.locator("#info").get_attribute("role"), "status")
            self.assertEqual(page.locator("#fb").get_attribute("aria-live"), "polite")
            self.assertEqual(page.get_by_label("তোমার উত্তর").count(), 1)
        finally:
            page.close()

    def test_step_navigation_and_keyboard_activation(self):
        page = self.open_player([
            {"say": "প্রথম ধাপ", "text": "প্রথম লেখা"},
            {"say": "দ্বিতীয় ধাপ", "text": "দ্বিতীয় লেখা"},
        ], viewport=(390, 844))
        try:
            self.assertEqual(page.locator("#cap").inner_text(), "প্রথম ধাপ")
            page.locator("#next").focus()
            page.keyboard.press("Enter")
            self.assertEqual(page.locator("#cap").inner_text(), "দ্বিতীয় ধাপ")
            self.assertTrue(page.locator("#prev").is_visible())
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 392)
        finally:
            page.close()

    def test_svg_diagram_renders_nodes_and_edges(self):
        diagram = {
            "demo": {
                "title": "Browser diagram",
                "nodes": [
                    {"id": "a", "x": 180, "y": 200, "label": "A", "color": "#336699", "icon": "bubble"},
                    {"id": "b", "x": 600, "y": 200, "label": "B", "color": "#336699", "icon": "bubble"},
                ],
                "edges": [{"from": "a", "to": "b", "label": "connects", "step": 1}],
            }
        }
        page = self.open_player([{"say": "চিত্র", "diagram": "demo", "focus": 0}], diagrams=diagram)
        try:
            self.assertEqual(page.locator("#page svg.dsvg").count(), 1)
            self.assertEqual(page.locator("#page svg .node").count(), 2)
            self.assertEqual(page.locator("#page svg .edge").count(), 1)
        finally:
            page.close()

    def test_graph_block_initializes_in_browser(self):
        graph = {
            "xmin": -2, "xmax": 2, "ymin": -1, "ymax": 5,
            "xs": [-2, -1, 0, 1, 2], "ys": [4, 1, 0, 1, 4],
            "curve": "draw", "plotted": [], "marksOld": [], "marksNew": [],
            "arrows": [], "notes": [], "title": "y = x²",
        }
        page = self.open_player([{"say": "গ্রাফ", "graph": graph}])
        try:
            self.assertEqual(page.locator("#gb0 [data-testid='mock-graph']").count(), 1)
            self.assertNotIn("গ্রাফ দেখানো যায়নি", page.locator("#gb0").inner_text())
        finally:
            page.close()

    def test_graph_renders_with_real_jsxgraph_in_browser(self):
        graph = {
            "xmin": -2, "xmax": 2, "ymin": -1, "ymax": 5,
            "xs": [-2, -1, 0, 1, 2], "ys": [4, 1, 0, 1, 4],
            "curve": "full", "plotted": [], "marksOld": [], "marksNew": [],
            "arrows": [], "notes": [], "title": "y = x²",
        }
        page = self.open_player([{"say": "বাস্তব গ্রাফ", "graph": graph}], mock_graph=False)
        try:
            page.wait_for_function(
                "() => typeof window.JXG !== 'undefined' && document.querySelector('#gb0 svg')",
                timeout=12000,
            )
            self.assertGreater(page.locator("#gb0 svg").count(), 0)
            self.assertNotIn("গ্রাফ দেখানো যায়নি", page.locator("#gb0").inner_text())
        finally:
            page.close()

    def test_handwriting_canvas_uses_accessible_text_and_renders(self):
        page = self.open_player([{
            "say": "লিখছি",
            "text": "বাংলা লেখা",
            "handwriting": {"text": "বাংলা লেখা", "audio": ""},
        }])
        try:
            canvas = page.locator("canvas.handwriting-canvas")
            self.assertEqual(canvas.get_attribute("aria-label"), "বাংলা লেখা")
            white_pixels = page.evaluate("""() => {
              const c = document.querySelector('canvas.handwriting-canvas');
              const data = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
              let count = 0;
              for (let i = 0; i < data.length; i += 4) {
                if (data[i] > 220 && data[i + 1] > 220 && data[i + 2] > 220) count++;
              }
              return count;
            }""")
            self.assertGreater(white_pixels, 0)
        finally:
            page.close()

    def test_audio_playback_seek_pause_and_handwriting_share_one_clock(self):
        sample_rate = 8000
        duration = 1.2
        frames = bytearray()
        for i in range(int(sample_rate * duration)):
            sample = int(5000 * math.sin(2 * math.pi * 440 * i / sample_rate))
            frames.extend(struct.pack("<h", sample))
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(bytes(frames))
        audio = base64.b64encode(buffer.getvalue()).decode("ascii")
        text = "বাংলা অডিওর সঙ্গে লেখা ধাপে ধাপে প্রকাশ হবে"
        page = self.open_player([{
            "say": "অডিও পরীক্ষা",
            "text": text,
            "audio": audio,
            "audio_mime": "audio/wav",
            "handwriting": {"text": text, "audio": audio},
        }])
        try:
            page.locator("#toggle").click()
            page.wait_for_function(
                "() => { const p = document.querySelector('#player'); return !p.paused && p.currentTime > 0.18; }",
                timeout=4000,
            )
            count_script = """() => {
              const c = document.querySelector('canvas.handwriting-canvas');
              const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
              let n = 0;
              for (let i = 0; i < d.length; i += 4) {
                if (d[i] > 220 && d[i + 1] > 220 && d[i + 2] > 220) n++;
              }
              return n;
            }"""
            early_pixels = page.evaluate(count_script)
            page.locator("#toggle").click()
            page.wait_for_function("() => document.querySelector('#player').paused")
            paused_at = page.locator("#player").evaluate("(p) => p.currentTime")
            page.wait_for_timeout(180)
            still_at = page.locator("#player").evaluate("(p) => p.currentTime")
            self.assertLess(abs(still_at - paused_at), 0.04)
            page.locator("#player").evaluate("(p) => { p.currentTime = 0.9; }")
            page.wait_for_timeout(120)
            later_pixels = page.evaluate(count_script)
            self.assertGreater(later_pixels, early_pixels)
            page.locator("#toggle").click()
            page.wait_for_function(
                "() => !document.querySelector('#player').paused && document.querySelector('#player').currentTime > 0.9",
                timeout=2000,
            )
        finally:
            page.close()

    def test_widget_text_is_rendered_as_text_not_html(self):
        hostile = '<img src=x onerror=window.__mindloomXss=1>'
        widget = {
            "start": [1, 1],
            "species": [
                {"side": "L", "atoms": {"X": 1}, "f": "X"},
                {"side": "R", "atoms": {"X": 1}, "f": "X"},
            ],
            "elements": [hostile],
        }
        page = self.open_player([{"say": "নিরাপদ ছক", "widget": widget}])
        try:
            self.assertEqual(page.locator("#page table td").first.inner_text(), hostile)
            self.assertEqual(page.locator("#page img").count(), 0)
            self.assertFalse(page.evaluate("window.__mindloomXss === 1"))
        finally:
            page.close()

    def test_paused_player_does_not_keep_request_animation_frame_loop(self):
        page = self.open_player([{"say": "স্থির", "text": "স্থির পাঠ"}])
        try:
            page.wait_for_timeout(150)
            self.assertEqual(page.evaluate("window.__rafCalls"), 0)
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
