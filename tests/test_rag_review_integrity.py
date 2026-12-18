import tempfile
import unittest
from pathlib import Path

from src.engines.rag_knowledge_base import RAGKnowledgeBase


class RAGReviewIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = RAGKnowledgeBase(Path(self.temp.name) / "knowledge.sqlite3")
        self.ingested = self.store.ingest(
            "biology-notes.txt",
            b"Cell membranes regulate movement of substances into and out of cells. "
            b"Transport may be passive or active.",
            subject="biology",
            title="Cell transport notes",
        )
        self.document_id = self.ingested["document_id"]

    def test_review_requires_literal_boolean_decision(self):
        for decision in ("false", "true", 0, 1, None):
            with self.subTest(decision=decision):
                with self.assertRaises(ValueError):
                    self.store.review_document(
                        self.document_id, decision, "teacher", "Checked source content"
                    )
        self.assertEqual(self.store.pending_documents()[0]["document_id"], self.document_id)

    def test_review_requires_bounded_text_provenance(self):
        for reviewer, rationale in ((123, "checked"), ("teacher", ["checked"])):
            with self.subTest(reviewer=reviewer, rationale=rationale):
                with self.assertRaises(ValueError):
                    self.store.review_document(self.document_id, True, reviewer, rationale)

    def test_repeated_review_cannot_desynchronize_document_and_chunks(self):
        approved = self.store.review_document(
            self.document_id, True, "teacher", "Source checked against the supplied text"
        )
        self.assertTrue(approved["ok"])
        self.assertEqual(approved["status"], "approved")
        repeated = self.store.review_document(
            self.document_id, False, "teacher", "Attempted contradictory second decision"
        )
        self.assertFalse(repeated["ok"])
        self.assertEqual(repeated["status"], "no_pending_chunks")
        evidence = self.store.retrieve("cell membranes regulate movement", subject="biology")
        self.assertEqual(evidence["status"], "evidence_found")
        self.assertTrue(evidence["matches"])
        self.assertTrue(all(item["review"]["status"] == "approved"
                            for item in evidence["matches"]))


if __name__ == "__main__":
    unittest.main()
