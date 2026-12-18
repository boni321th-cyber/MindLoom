import unittest

from src.engines.geography_engine import GeographyEngine


class GeographyEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = GeographyEngine(
            reviewer_authorizer=lambda reviewer, passage_id, decision, rationale:
                reviewer == "test reviewer" and passage_id == "p1"
        )

    def test_no_chapter_or_topic_seed_data_exists(self):
        self.assertEqual(self.engine.coverage()["approved_passages"], 0)
        self.assertEqual(self.engine.coverage()["pending_passages"], 0)
        self.assertEqual({item["capability_id"] for item in self.engine.capability_manifest()},
                         {"knowledge_search", "domain_query", "great_circle_distance", "spherical_polygon_area"})

    def test_coordinate_calculation_capabilities_do_not_seed_knowledge(self):
        distance = self.engine.execute("great_circle_distance", {
            "lat1": 0, "lon1": 0, "lat2": 0, "lon2": 1})
        area = self.engine.execute("spherical_polygon_area", {
            "coordinates": [[0, 0], [0, 1], [1, 1], [1, 0]]})
        self.assertTrue(distance["ok"])
        self.assertTrue(area["ok"])
        for payload in (
            {"lat1": "0", "lon1": 0, "lat2": 0, "lon2": 1},
            {"lat1": 0, "lon1": 0, "lat2": True, "lon2": 1},
        ):
            invalid_distance = self.engine.execute("great_circle_distance", payload)
            self.assertFalse(invalid_distance["result"]["ok"])
        invalid_area = self.engine.execute("spherical_polygon_area", {
            "coordinates": [[0, 0], ["1", 1], [1, 1], [1, 0]],
        })
        self.assertFalse(invalid_area["result"]["ok"])
        self.assertEqual(self.engine.coverage()["approved_passages"], 0)

    def test_ingestion_requires_traceable_source_and_explicit_id(self):
        result = self.engine.ingest_source_passages([
            {"text": "No source"},
            {"id": "p1", "text": "Traceable passage",
             "source": {"title": "Supplied source", "locator": "page 10"}},
            {"text": "Missing ID", "source": {"title": "Book", "locator": "page 1"}},
        ])
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["rejected"], 2)
        self.assertEqual(self.engine.coverage()["pending_passages"], 1)

    def test_pending_passage_is_not_retrieved(self):
        self.engine.ingest_source_passages([{
            "id": "p1", "text": "River erosion changes landscapes",
            "source": {"title": "Supplied source", "locator": "page 10"}}])
        result = self.engine.execute("knowledge_search", {"query": "erosion"})
        self.assertEqual(result["result"]["matches"], [])

    def test_only_attributed_approved_passages_are_retrieved(self):
        self.engine.ingest_source_passages([{
            "id": "p1", "text": "River erosion changes landscapes",
            "source": {"title": "Supplied source", "locator": "page 10"}}])
        self.assertFalse(self.engine.review_passage("p1", True))
        self.assertTrue(self.engine.review_passage(
            "p1", True, reviewer="test reviewer", rationale="Isolated unit test review"))
        result = self.engine.execute("knowledge_search", {"query": "erosion river"})
        match = result["result"]["matches"][0]
        self.assertEqual(match["source"]["locator"], "page 10")
        self.assertEqual(match["review"]["reviewer"], "test reviewer")

    def test_unknown_passage_cannot_be_approved(self):
        self.assertFalse(self.engine.review_passage(
            "missing", True, reviewer="reviewer", rationale="not present"))


if __name__ == "__main__":
    unittest.main()
