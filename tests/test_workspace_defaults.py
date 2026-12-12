import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class WorkspaceDefaultTests(unittest.TestCase):
    def test_app_opens_with_empty_lesson_and_topic(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=20).run()
        self.assertEqual(len(app.exception), 0)
        self.assertIsNone(app.session_state["lesson"])
        self.assertEqual(app.session_state["lesson_topic"], "")


if __name__ == "__main__":
    unittest.main()
