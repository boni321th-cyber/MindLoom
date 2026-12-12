import unittest

from src.engines.geography_engine import GeographyEngine, CHAPTERS, TEXTBOOK_SOURCE


class GeographyEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = GeographyEngine()

    def test_one_engine_owns_full_chapter_index(self):
        manifest = self.engine.curriculum_manifest()
        self.assertEqual(manifest["chapter_count"], 15)
        self.assertEqual(manifest["content_status"], "chapter_index_only")
        self.assertEqual(manifest["chapters"], list(CHAPTERS))

    def test_curriculum_source_is_traceable(self):
        self.assertEqual(TEXTBOOK_SOURCE["toc_pdf_page"], 6)
        self.assertIn("NCTB", TEXTBOOK_SOURCE["publisher"])

    def test_chapter_lookup_is_loaded_on_demand(self):
        self.assertEqual(self.engine.capability_manifest()[0]["state"], "available")
        result = self.engine.execute("chapter_lookup", {"query": "মানচিত্র"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["matches"][0]["number"], 3)
        self.assertEqual(self.engine.capability_manifest()[0]["state"], "loaded")

    def test_number_lookup_is_exact(self):
        result = self.engine.execute("chapter_lookup", {"query": "1"})
        self.assertEqual([c["number"] for c in result["result"]["matches"]], [1])

    def test_unknown_topic_does_not_invent_content(self):
        result = self.engine.execute("chapter_lookup", {"query": "tectonic"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["matches"], [])
        self.assertEqual(result["result"]["coverage"], "chapter_index_only")

    def test_missing_query_is_rejected_before_loading(self):
        result = self.engine.execute("chapter_lookup", {})
        self.assertEqual(result["status"], "invalid_input")


if __name__ == "__main__":
    unittest.main()
