import tempfile
import unittest
from pathlib import Path

from src.ai_engine import load_reference


VALID_HEADER = """---
status: teacher-verified
subject: biology
curriculum: Bangladesh NCTB
grade: 9-10
source_title: Biology textbook
source_publisher: NCTB
source_pages: Chapter 1, pages 1-8
reviewed_by: Subject teacher
reviewed_on: 2026-12-01
topics: cell structure, cell
---
"""


class ReferenceMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write_note(self, subject, filename, content):
        folder = self.root / subject
        folder.mkdir(parents=True, exist_ok=True)
        (folder / filename).write_text(content, encoding="utf-8")

    def test_biology_note_requires_and_accepts_review_provenance(self):
        body = "কোষ জীবদেহের গঠন ও কাজের মৌলিক একক। " * 12
        self.write_note("biology", "cell.md", VALID_HEADER + body)
        self.assertIn("কোষ জীবদেহের", load_reference("biology", "cell structure", self.root))

    def test_unverified_biology_note_is_not_loaded(self):
        self.write_note("biology", "cell.md", "topics: cell\n" + ("অযাচাইকৃত তথ্য। " * 20))
        self.assertIsNone(load_reference("biology", "cell", self.root))

    def test_invalid_review_date_is_rejected(self):
        body = "কোষের গঠন ও কাজ সম্পর্কে যাচাই করা নোট। " * 12
        header = VALID_HEADER.replace("2026-12-01", "2026-99-99")
        self.write_note("biology", "cell.md", header + body)
        self.assertIsNone(load_reference("biology", "cell", self.root))

    def test_geography_requires_matching_subject_metadata(self):
        body = "ভূপ্রকৃতি ও পরিবেশের বিষয়বস্তু সম্পর্কে যাচাই করা নোট। " * 12
        header = VALID_HEADER.replace("subject: biology", "subject: geography")
        self.write_note("geography", "landforms.md", header + body)
        self.assertIn("ভূপ্রকৃতি", load_reference("geography", "landforms", self.root))


if __name__ == "__main__":
    unittest.main()
