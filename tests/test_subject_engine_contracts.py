"""Cross-subject contract tests for evidence ingestion and retrieval.

All passages and queries here are transient test fixtures, never product knowledge.
"""
import unittest
from unittest.mock import patch

from src.engines.biology_engine import BiologyEngine
from src.engines.chemistry_engine import ChemistryEngine
from src.engines.economics_engine import EconomicsEngine
from src.engines.geography_engine import GeographyEngine
from src.engines.ict_engine import ICTEngine
from src.engines.mathematics_engine import MathematicsEngine
from src.engines.physics_engine import PhysicsEngine
from src.engines.statistics_engine import StatisticsEngine


ENGINE_FACTORIES = (
    BiologyEngine, ChemistryEngine, EconomicsEngine, GeographyEngine,
    ICTEngine, MathematicsEngine, PhysicsEngine, StatisticsEngine,
)


class SubjectEngineContractTests(unittest.TestCase):
    def test_all_eight_engines_share_review_gated_retrieval_contract(self):
        for factory in ENGINE_FACTORIES:
            with self.subTest(subject=factory.__name__):
                engine = factory()
                manifest = {row["capability_id"] for row in engine.capability_manifest()}
                self.assertTrue({"domain_query", "knowledge_search"} <= manifest)
                self.assertEqual(engine.coverage()["total_passages"], 0)
                passage_id = "temporary-contract-fixture"
                phrase = "quartz lantern meadow transient evidence"
                ingested = engine.ingest_source_passages([{
                    "id": passage_id, "text": phrase,
                    "source": {"title": "Temporary test fixture", "locator": "fixture page",
                               "filename": "temporary-fixture.txt"},
                }])
                self.assertEqual(ingested["accepted"], 1)
                with patch("src.engines.rag_knowledge_base.RAGKnowledgeBase.retrieve",
                           return_value={"ok": True, "matches": [], "status": "no_approved_evidence"}):
                    pending = engine.execute("knowledge_search", {"query": phrase})
                    self.assertEqual(pending["result"]["status"], "no_approved_evidence")
                    self.assertTrue(engine.review_passage(
                        passage_id, True, reviewer="contract-test",
                        rationale="Transient automated contract test",
                    ))
                    found = engine.execute("knowledge_search", {"query": phrase})
                self.assertEqual(found["result"]["status"], "evidence_found")
                self.assertEqual(found["result"]["citations"][0]["filename"],
                                 "temporary-fixture.txt")

    def test_document_ingestion_rejects_untyped_provenance(self):
        engine = BiologyEngine()
        base = {"ok": True, "source": {"title": "Temporary", "sha256": "a" * 64},
                "pages": [{"page": 1, "text": "Temporary extracted text.",
                           "status": "extracted"}]}
        invalid_sources = (
            {"title": {"name": "not text"}, "sha256": "a" * 64},
            {"title": "Temporary", "sha256": 123},
            {"title": "Temporary", "sha256": "a" * 64, "filename": {"name": "not text"}},
            {"title": "Temporary", "sha256": "a" * 64, "subject": ["biology"]},
        )
        for source in invalid_sources:
            with self.subTest(source=source):
                result = engine.ingest_document_result({**base, "source": source})
                self.assertEqual(result["status"], "invalid_source_provenance")
        self.assertEqual(engine.coverage()["total_passages"], 0)

    def test_malformed_shared_store_does_not_discard_local_reviewed_evidence(self):
        engine = BiologyEngine()
        phrase = "temporary cobalt orchard retrieval fixture"
        engine.ingest_source_passages([{
            "id": "local-reviewed-fixture", "text": phrase,
            "source": {"title": "Local fixture", "locator": "fixture page"},
        }])
        self.assertTrue(engine.review_passage(
            "local-reviewed-fixture", True, reviewer="contract-test",
            rationale="Transient automated test",
        ))
        malformed_shared = {
            "ok": True,
            "matches": [
                None,
                {"chunk_id": "pending-shared", "content": phrase,
                 "source": {"title": "Pending"}, "review": {"status": "pending"}},
                {"chunk_id": "broken-shared", "content": phrase,
                 "source": None, "review": {"status": "approved"}},
                {"chunk_id": "valid-shared", "content": phrase,
                 "source": {"title": "Shared fixture"},
                 "review": {"status": "approved", "reviewer": "reviewer"}},
            ],
            "status": "evidence_found",
        }
        with patch("src.engines.rag_knowledge_base.RAGKnowledgeBase.retrieve",
                   return_value=malformed_shared):
            result = engine.execute("knowledge_search", {"query": phrase})
        matches = result["result"]["matches"]
        self.assertEqual({item["id"] for item in matches},
                         {"local-reviewed-fixture", "valid-shared"})
        self.assertEqual(len(result["result"]["citations"]), 2)


if __name__ == "__main__":
    unittest.main()
