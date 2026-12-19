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
                         {"knowledge_search", "domain_query", "great_circle_distance", "spherical_polygon_area",
                          "ellipsoidal_geodesic_distance", "ellipsoidal_polygon_area"})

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

    def test_spherical_antipodal_bearing_is_undefined(self):
        result = self.engine.execute("great_circle_distance", {
            "lat1": 0, "lon1": 0, "lat2": 0, "lon2": 180,
        })
        self.assertTrue(result["ok"], result)
        self.assertAlmostEqual(result["result"]["great_circle_distance_km"],
                               20015.114442, places=3)
        self.assertIsNone(result["result"]["initial_bearing_deg"])

    def test_near_antipodal_spherical_bearing_remains_defined(self):
        result = self.engine.execute("great_circle_distance", {
            "lat1": 0, "lon1": 0, "lat2": 0, "lon2": 179.999999,
        })
        self.assertTrue(result["ok"], result)
        self.assertIsNotNone(result["result"]["initial_bearing_deg"])
        self.assertAlmostEqual(result["result"]["initial_bearing_deg"], 90.0, places=5)

    def test_wgs84_inverse_matches_published_geographiclib_reference(self):
        result = self.engine.execute("ellipsoidal_geodesic_distance", {
            "lat1": -41.32, "lon1": 174.81, "lat2": 40.96, "lon2": -5.50,
        })
        self.assertTrue(result["ok"], result)
        payload = result["result"]
        self.assertAlmostEqual(payload["geodesic_distance_m"], 19959679.267, places=2)
        self.assertAlmostEqual(payload["initial_bearing_deg"], 161.067669986, places=6)
        self.assertIn("WGS84", payload["model"])

    def test_wgs84_polygon_area_is_invariant_to_winding_and_ring_closure(self):
        ring = [[0, 0], [0, 1], [1, 1], [1, 0]]
        baseline = self.engine.execute("ellipsoidal_polygon_area", {"coordinates": ring})
        reverse = self.engine.execute("ellipsoidal_polygon_area", {"coordinates": list(reversed(ring))})
        closed = self.engine.execute("ellipsoidal_polygon_area", {"coordinates": ring + [ring[0]]})
        self.assertTrue(baseline["ok"], baseline)
        self.assertTrue(reverse["ok"], reverse)
        self.assertTrue(closed["ok"], closed)
        expected = baseline["result"]["area_m2"]
        self.assertGreater(expected, 12_000_000_000)
        self.assertLess(expected, 13_000_000_000)
        self.assertAlmostEqual(reverse["result"]["area_m2"], expected, delta=0.01)
        self.assertAlmostEqual(closed["result"]["area_m2"], expected, delta=0.01)
        self.assertGreater(baseline["result"]["perimeter_m"], 400_000)

    def test_polygon_area_rejects_revisited_vertices_and_collinear_rings(self):
        repeated = [[0, 0], [0, 2], [2, 2], [0, 2], [2, 0]]
        collinear = [[0, 0], [0, 1], [0, 2]]
        for capability in ("spherical_polygon_area", "ellipsoidal_polygon_area"):
            for coordinates in (repeated, collinear):
                with self.subTest(capability=capability, coordinates=coordinates):
                    result = self.engine.execute(capability, {"coordinates": coordinates})
                    self.assertFalse(result["result"]["ok"], result)

    def test_antimeridian_polygon_uses_short_longitude_edges(self):
        ring = [[10, 179], [10, -179], [11, -179], [11, 179]]
        spherical = self.engine.execute("spherical_polygon_area", {"coordinates": ring})
        ellipsoidal = self.engine.execute("ellipsoidal_polygon_area", {"coordinates": ring})
        self.assertTrue(spherical["ok"], spherical)
        self.assertTrue(ellipsoidal["ok"], ellipsoidal)
        for result in (spherical["result"], ellipsoidal["result"]):
            self.assertGreater(result["area_m2"], 20_000_000_000)
            self.assertLess(result["area_m2"], 30_000_000_000)

    def test_wgs84_geodesic_rejects_coerced_coordinates(self):
        for value in ("0", True, float("inf")):
            result = self.engine.execute("ellipsoidal_geodesic_distance", {
                "lat1": value, "lon1": 0, "lat2": 1, "lon2": 1,
            })
            self.assertFalse(result["result"]["ok"], result)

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
