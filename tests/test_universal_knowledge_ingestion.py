import tempfile
import unittest
from pathlib import Path
from src.engines.universal_knowledge_ingestion import UniversalKnowledgeIngestion, parse_front_matter

class UniversalKnowledgeIngestionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "biology").mkdir()
        self.path = self.root / "biology" / "cell.md"
        self.path.write_text(
            "---\nsource_title: Cell Biology\nstatus: draft\nreviewed_by: pending\nsource_pages: 10-12\n---\n"
            "# Cell structure\nA cell is the basic structural and functional unit of living organisms. "
            "The cell membrane surrounds the cell and regulates movement of substances. "
            "The cytoplasm contains structures that perform important cellular functions.\n",
            encoding="utf-8")
        self.engine = UniversalKnowledgeIngestion(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_front_matter(self):
        meta, body = parse_front_matter("---\nsource_title: Biology\nteacher_verified: false\n---\nBody")
        self.assertEqual(meta["source_title"], "Biology")
        self.assertFalse(meta["teacher_verified"])
        self.assertEqual(body, "Body")

    def test_provenance_and_review_state(self):
        result = self.engine.ingest_file("biology/cell.md")
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "ingested_not_verified")
        self.assertEqual(result["review_state"], "not_teacher_verified")
        self.assertEqual(result["chunks"][0]["source"]["source_pages"], "10-12")
        self.assertEqual(len(result["source_sha256"]), 64)

    def test_lexical_search(self):
        result = self.engine.search("cell membrane", subject="biology")
        self.assertEqual(result["status"], "candidates_found")
        self.assertEqual(result["results"][0]["chunk"]["source"]["path"], "biology/cell.md")
        self.assertIn("not_semantic_verification", result["results"][0]["retrieval_status"])

    def test_path_traversal(self):
        result = self.engine.ingest_file("../outside.txt")
        self.assertEqual(result["status"], "invalid_or_missing_path")

    def test_rejects_pdf(self):
        (self.root / "biology" / "scan.pdf").write_bytes(b"%PDF")
        self.assertEqual(self.engine.ingest_file("biology/scan.pdf")["status"], "unsupported_file")


    def test_rejects_symlinked_source(self):
        outside = self.root / "outside.txt"
        outside.write_text("This is a long enough document to test that symlinked files cannot be ingested.", encoding="utf-8")
        link = self.root / "biology" / "linked.txt"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation is unavailable on this runner.")
        result = self.engine.ingest_file("biology/linked.txt")
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "invalid_or_missing_path")

    def test_empty_query(self):
        self.assertEqual(self.engine.search(" ")["status"], "empty_query")

    def test_explicit_review_metadata(self):
        text = ("---\nteacher_verified: true\nreviewed_by: A Teacher\nreviewed_on: 2026-12-01\n---\n"
                "A sufficiently detailed note containing more than eighty characters so it can be indexed safely.")
        (self.root / "biology" / "reviewed.md").write_text(text, encoding="utf-8")
        self.assertEqual(self.engine.ingest_file("biology/reviewed.md")["review_state"],
                         "teacher_reviewed_metadata_present")

if __name__ == "__main__":
    unittest.main()
