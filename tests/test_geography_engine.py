import unittest

from src.engines.geography_engine import GeographyEngine


class GeographyEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = GeographyEngine()

    def test_no_chapter_or_topic_seed_data_exists(self):
        self.assertEqual(self.engine.coverage()["approved_passages"], 0)
        self.assertEqual(self.engine.coverage()["pending_passages"], 0)
        self.assertEqual(
            {item["capability_id"] for item in self.engine.capability_manifest()},
            {"knowledge_search"},
        )

    def test_passage_requires_traceable_source_and_explicit_id(self):
        result = self.engine.ingest_source_passages([
            {"text": "A passage without source"},
            {"id": "p1", "text": "A source-grounded passage",
             "source": {"title": "User-provided textbook", "locator": "page 10"}},
            {"text": "Missing id", "source": {"title": "Book", "locator": "p. 1"}},
        ])
        self.assertEqual(result, {"accepted": 1, "rejected": 2, "stored": 1})
        self.assertEqual(self.engine.coverage()["pending_passages"], 1)

    def test_pending_passage_is_not_used_for_answers(self):
        self.engine.ingest_source_passages([
            {"id": "p1", "text": "River erosion changes landscapes",
             "source": {"title": "Geography textbook", "locator": "page 10"}}
        ])
        result = self.engine.execute("knowledge_search", {"query": "erosion"})
        self.assertEqual(result["result"]["matches"], [])
        self.assertEqual(result["result"]["coverage"], "approved_source_passages")

    def test_only_approved_source_passages_are_retrieved(self):
        self.engine.ingest_source_passages([
            {"id": "p1", "text": "River erosion changes landscapes",
             "source": {"title": "Geography textbook", "locator": "page 10"}}
        ])
        self.assertTrue(self.engine.review_passage("p1", approved=True))
        result = self.engine.execute("knowledge_search", {"query": "erosion"})
        self.assertEqual(len(result["result"]["matches"]), 1)
        self.assertEqual(result["result"]["matches"][0]["source"]["locator"], "page 10")

    def test_unknown_passage_cannot_be_approved(self):
        self.assertFalse(self.engine.review_passage("missing", approved=True))


if __name__ == "__main__":
    unittest.main()
