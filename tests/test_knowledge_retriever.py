import tempfile
import unittest
from pathlib import Path

from src.engines.knowledge_retriever import KnowledgeRetriever


class KnowledgeRetrieverTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "biology").mkdir()
        self.note = (
            "Photosynthesis is the process by which green plants use light energy. "
            "The process involves chlorophyll, water and carbon dioxide. "
            "Plants produce glucose and release oxygen during this process. "
            "This note is long enough to pass the minimum content check."
        )
        (self.root / "biology" / "photosynthesis.md").write_text(self.note, encoding="utf-8")
        self.retriever = KnowledgeRetriever(str(self.root))

    def tearDown(self):
        self.temp.cleanup()

    def test_returns_local_note_with_hash_and_provenance(self):
        result = self.retriever.retrieve("biology", "Explain photosynthesis")
        self.assertTrue(result["found"])
        evidence = result["evidence"]
        self.assertEqual(evidence["source_path"], "biology/photosynthesis.md")
        self.assertEqual(len(evidence["sha256"]), 64)
        self.assertEqual(evidence["source_type"], "local_course_note")
        self.assertIn("does not itself prove", evidence["verification_note"])

    def test_does_not_return_unmatched_note(self):
        result = self.retriever.retrieve("biology", "Explain cell division")
        self.assertFalse(result["found"])
        self.assertEqual(result["status"], "no_matching_local_note")

    def test_rejects_short_matching_template(self):
        (self.root / "biology" / "photosynthesis.md").write_text("topics: photosynthesis\nshort", encoding="utf-8")
        result = self.retriever.retrieve("biology", "Explain photosynthesis")
        self.assertFalse(result["found"])
        self.assertEqual(result["status"], "matching_note_is_incomplete")

    def test_rejects_path_traversal_subject(self):
        result = self.retriever.retrieve("../secrets", "anything")
        self.assertFalse(result["found"])
        self.assertEqual(result["status"], "invalid_subject")

    def test_missing_subject_folder_is_reported_not_fabricated(self):
        result = self.retriever.retrieve("geography", "Explain monsoon")
        self.assertFalse(result["found"])
        self.assertEqual(result["status"], "no_local_subject_notes")


if __name__ == "__main__":
    unittest.main()
