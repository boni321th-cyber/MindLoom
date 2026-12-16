import tempfile
import unittest
from pathlib import Path

from src.engines.rag_knowledge_base import RAGKnowledgeBase
from src.engines.rag_reasoning import SharedRAGReasoner


class SharedRAGTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = RAGKnowledgeBase(Path(self.temp.name) / "rag.sqlite3")

    def tearDown(self):
        self.temp.cleanup()

    def test_empty_store_is_valid_and_has_no_seed_content(self):
        self.assertEqual(self.store.stats()["documents"], 0)
        self.assertEqual(self.store.stats()["chunks"], 0)
        self.assertEqual(self.store.retrieve("যেকোনো প্রশ্ন", "biology")["matches"], [])

    def test_ingestion_is_pending_until_explicit_review(self):
        result = self.store.ingest("notes.txt",
            "The uploaded source describes cellular respiration and energy transfer.".encode(),
            subject="biology")
        self.assertEqual(result["status"], "pending_review")
        self.assertFalse(result["auto_approved"])
        self.assertEqual(self.store.retrieve("cellular respiration energy", "biology")["matches"], [])
        reviewed = self.store.review_document(result["document_id"], True,
            "reviewer", "Checked against the original document")
        self.assertTrue(reviewed["ok"])
        matches = self.store.retrieve("cellular respiration energy", "biology")["matches"]
        self.assertTrue(matches)
        self.assertEqual(matches[0]["review"]["status"], "approved")

    def test_general_documents_are_shared_across_subjects(self):
        result = self.store.ingest("general.txt",
            b"General source describes scientific measurement and observation.")
        self.store.review_document(result["document_id"], True, "reviewer", "Reviewed")
        self.assertTrue(self.store.retrieve("scientific measurement", "physics")["matches"])

    def test_reasoner_returns_provenance_and_citations(self):
        result = self.store.ingest("source.txt",
            b"Source passage explains a verified scientific measurement method.")
        self.store.review_document(result["document_id"], True, "reviewer", "Checked")
        answer = SharedRAGReasoner(self.store).retrieve("scientific measurement method", "physics")
        self.assertTrue(answer["citations"])
        self.assertIn("SOURCE 1", answer["context"])

    def test_subject_engine_reads_the_same_persistent_rag_store(self):
        from unittest.mock import patch
        from src.engines import rag_knowledge_base
        from src.engines.ict_engine import ICTEngine
        database = Path(self.temp.name) / "shared.sqlite3"
        with patch.object(rag_knowledge_base, "DEFAULT_DB", database):
            shared_store = RAGKnowledgeBase(database)
            result = shared_store.ingest("ict-notes.txt",
                b"Binary number representation uses positional place values.", subject="ict")
            shared_store.review_document(result["document_id"], True, "reviewer", "Checked source")
            engine = ICTEngine()
            found = engine.execute("knowledge_search", {"query": "binary number representation"})
            self.assertTrue(found["ok"])
            self.assertEqual(found["result"]["shared_rag_status"], "evidence_found")
            self.assertTrue(any(item["source"]["filename"] == "ict-notes.txt"
                                for item in found["result"]["matches"]))


    def test_computer_science_and_ict_documents_keep_separate_subject_scopes(self):
        cs = self.store.ingest("cs.txt", b"Algorithmic complexity and data structures.",
                               subject="computer_science")
        ict = self.store.ingest("ict.txt", b"Digital literacy and office productivity.",
                                subject="ict")
        self.store.review_document(cs["document_id"], True, "reviewer", "Reviewed CS source")
        self.store.review_document(ict["document_id"], True, "reviewer", "Reviewed ICT source")
        cs_matches = self.store.retrieve("algorithmic complexity", "computer_science")["matches"]
        ict_matches = self.store.retrieve("digital literacy", "ict")["matches"]
        self.assertTrue(cs_matches)
        self.assertTrue(ict_matches)
        self.assertEqual(cs_matches[0]["source"]["filename"], "cs.txt")
        self.assertEqual(ict_matches[0]["source"]["filename"], "ict.txt")
        self.assertFalse(self.store.retrieve("digital literacy", "computer_science")["matches"])

    def test_reasoner_flags_potential_negation_conflict(self):
        from src.engines.rag_reasoning import compare_evidence
        result = compare_evidence([
            {"chunk_id": "a", "content": "A cell has a nucleus in this biological description."},
            {"chunk_id": "b", "content": "A cell does not have a nucleus in this biological description."},
        ])
        self.assertTrue(result["has_potential_conflicts"])
        self.assertIn("different_negation_polarity",
                      result["conflicts"][0]["conflict_signals"])

    def test_duplicate_upload_is_idempotent(self):
        payload = b"An uploaded document with a traceable source passage."
        first = self.store.ingest("same.txt", payload)
        second = self.store.ingest("renamed.txt", payload)
        self.assertFalse(first["duplicate"])
        self.assertTrue(second["duplicate"])
        self.assertEqual(self.store.stats()["documents"], 1)


    def test_upload_rejects_non_bytes_payload(self):
        with self.assertRaises(TypeError):
            self.store.ingest("notes.txt", "not bytes")

    def test_upload_rejects_payload_over_configured_limit(self):
        from unittest.mock import patch
        from src.engines import rag_knowledge_base
        with patch.object(rag_knowledge_base, "MAX_DOCUMENT_BYTES", 4):
            with self.assertRaisesRegex(ValueError, "configured 4-byte limit"):
                self.store.ingest("notes.txt", b"12345")

    def test_upload_requires_a_filename(self):
        with self.assertRaises(ValueError):
            self.store.ingest("", b"Some source text.")

    def test_rag_rejects_oversized_query(self):
        result = self.store.retrieve("x" * 4097, "biology")
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "query_too_long")

    def test_rag_handles_empty_and_punctuation_only_queries(self):
        self.assertEqual(self.store.retrieve("", "biology")["status"], "empty_query")
        self.assertEqual(self.store.retrieve("!!! ???", "biology")["status"], "empty_query")


if __name__ == "__main__":
    unittest.main()
