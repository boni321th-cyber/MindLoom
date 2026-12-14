import unittest

from src.engines.global_core import GlobalCore


class AdditionalEngineTests(unittest.TestCase):
    def setUp(self):
        self.core = GlobalCore()

    def test_new_engines_are_registered(self):
        expected = {"bangla", "english", "electronics", "astronomy", "music", "multilingual"}
        self.assertTrue(expected.issubset(set(self.core.subjects)))

    def test_bangla_text_analysis(self):
        result = self.core.route("bangla", "text_analysis", {"text": "বাংলা ভাষা"})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["language"], "bn")

    def test_english_text_analysis(self):
        result = self.core.route("english", "text_analysis", {"text": "Learning is useful."})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["language"], "en")

    def test_statistics_engine_uses_scipy_pearsonr(self):
        result = self.core.route("statistics", "pearson_correlation", {
            "x": [1, 2, 3, 4, 5], "y": [2, 4, 5, 4, 5]})
        self.assertTrue(result["ok"], result)
        self.assertIn("SciPy", result["result"]["tool"])
        self.assertIsNotNone(result["result"]["p_value"])
        self.assertGreaterEqual(result["result"]["p_value"], 0)
        self.assertLessEqual(result["result"]["p_value"], 1)

    def test_biology_engine_uses_biopython_for_translation(self):
        result = self.core.route("biology", "dna_translation", {"sequence": "ATGGCTTAA"})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["tool"], "Biopython Bio.Seq")
        self.assertEqual(result["result"]["amino_acid_sequence"], "MA*")

    def test_statistics_engine_uses_statsmodels_ols(self):
        result = self.core.route("statistics", "linear_regression", {
            "x": [1, 2, 3, 4, 5], "y": [3, 5, 7, 9, 11]})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["tool"], "statsmodels OLS")
        self.assertAlmostEqual(result["result"]["slope"], 2.0, places=8)
        self.assertAlmostEqual(result["result"]["r_squared"], 1.0, places=8)

    def test_physics_engine_uses_pint_for_unit_conversion(self):
        result = self.core.route("physics", "unit_conversion", {
            "value": 1, "from_unit": "km", "to_unit": "m"})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["tool"], "Pint")
        self.assertAlmostEqual(result["result"]["converted_value"], 1000)

    def test_pint_rejects_incompatible_and_unknown_units(self):
        incompatible = self.core.route("physics", "unit_conversion", {
            "value": 2, "from_unit": "m", "to_unit": "kg"})
        unknown = self.core.route("physics", "unit_conversion", {
            "value": 2, "from_unit": "furlong", "to_unit": "m"})
        self.assertFalse(incompatible["ok"])
        self.assertFalse(unknown["ok"])

    def test_electronics_series_circuit(self):
        result = self.core.route("electronics", "series_resistance", {
            "resistances_ohm": [100, 200], "voltage_v": 6})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["total_resistance_ohm"], 300)
        self.assertAlmostEqual(result["result"]["current_a"], 0.02)

    def test_astronomy_unit_conversion(self):
        result = self.core.route("astronomy", "distance_to_meters", {"value": 1, "unit": "au"})
        self.assertTrue(result["ok"], result)
        self.assertAlmostEqual(result["result"]["meters"], 149597870700.0, delta=1)

    def test_music_chord_capability_uses_shared_registry(self):
        from src.engines.global_capabilities import _HANDLERS, execute_global_capability
        self.assertIn("music_chord_analysis", _HANDLERS)
        self.assertTrue(_HANDLERS["music_chord_analysis"].capability_module.startswith("src.capabilities."))
        result = execute_global_capability("music_chord_analysis", {"notes": ["C", "E", "G"]})
        self.assertIn(result["status"], {"executed", "execution_failed"})
        if result["status"] == "executed":
            self.assertTrue(result["adapter_result"]["ok"])
        else:
            self.assertIn(result["adapter_result"]["error"], {"music21_unavailable", "invalid_music_input"})

    def test_global_core_has_no_per_subject_engine_factory_registry(self):
        from src.engines import global_core
        self.assertFalse(hasattr(global_core, "_ENGINE_FACTORIES"))
        health = self.core.health()
        self.assertEqual(health["subject_engine_instances"], 0)
        self.assertEqual(health["instantiated_subjects"], [])

    def test_multilingual_engine_profiles_unicode_script(self):
        result = self.core.route("multilingual", "text_profile", {"text": "বাংলা and English"})
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["result"]["text_preserved"])

    def test_multilingual_engine_identifies_bangla_and_english(self):
        bangla = self.core.route("multilingual", "text_profile", {
            "text": "বাংলা ভাষা আমাদের মাতৃভাষা। আমরা প্রতিদিন এই ভাষায় কথা বলি।"})
        english = self.core.route("multilingual", "text_profile", {
            "text": "English is used in many countries around the world. This is a complete sentence."})
        self.assertTrue(bangla["ok"], bangla)
        self.assertTrue(english["ok"], english)
        self.assertEqual(bangla["result"]["language_code"], "bn")
        self.assertEqual(english["result"]["language_code"], "en")
        self.assertEqual(bangla["result"]["tool"], "Lingua")
        self.assertEqual(english["result"]["tool"], "Lingua")

    def test_all_new_engines_support_evidence_queries(self):
        for subject in ("bangla", "english", "electronics", "astronomy", "music", "multilingual"):
            with self.subTest(subject=subject):
                result = self.core.route(subject, "domain_query", {"query": "test query"})
                self.assertTrue(result["ok"], result)


if __name__ == "__main__":
    unittest.main()
