import unittest

from src.engines.global_core import GlobalCore


class AllThirteenSubjectEngineSmokeTests(unittest.TestCase):
    def setUp(self):
        self.core = GlobalCore()

    def test_01_mathematics_engine_solves_and_verifies_equation(self):
        result = self.core.route("mathematics", "linear_equation", {"equation": "x + 2 = 5"})
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["result"]["ok"])

    def test_02_physics_engine_calculates_projectile_motion(self):
        result = self.core.route("physics", "projectile_motion", {"speed_m_s": 20, "angle_deg": 30})
        self.assertTrue(result["ok"], result)
        self.assertGreater(result["result"]["horizontal_range_m"], 0)

    def test_03_chemistry_engine_balances_reaction(self):
        result = self.core.route("chemistry", "reaction_balance", {
            "reactants": ["H2", "O2"], "products": ["H2O"]})
        self.assertTrue(result["ok"], result)
        self.assertEqual(sum(result["result"]["reactants"].values()), 3)

    def test_04_biology_engine_analyzes_dna_sequence(self):
        result = self.core.route("biology", "dna_sequence_analysis", {"sequence": "ATGCCG"})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["length_bases"], 6)
        self.assertAlmostEqual(result["result"]["gc_percent_of_known_bases"], 66.6667, places=3)

    def test_05_geography_engine_calculates_great_circle_distance(self):
        result = self.core.route("geography", "great_circle_distance", {
            "lat1": 0, "lon1": 0, "lat2": 0, "lon2": 1})
        self.assertTrue(result["ok"], result)
        self.assertAlmostEqual(result["result"]["great_circle_distance_km"], 111.195, delta=0.2)

    def test_06_ict_engine_converts_number_bases(self):
        result = self.core.route("ict", "base_conversion", {
            "value": "101101", "source_base": 2, "target_base": 16})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["result"], "2D")

    def test_07_statistics_engine_calculates_descriptive_statistics(self):
        result = self.core.route("statistics", "descriptive_statistics", {"values": [1, 2, 2, 3]})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["mean"], 2)
        self.assertEqual(result["result"]["median"], 2)

    def test_08_economics_engine_calculates_market_equilibrium(self):
        result = self.core.route("economics", "market_equilibrium", {
            "demand_intercept": 100, "demand_slope": 2,
            "supply_intercept": 10, "supply_slope": 1})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["equilibrium_price"], 30)
        self.assertEqual(result["result"]["equilibrium_quantity"], 40)

    def test_09_unknown_subject_is_rejected_with_supported_engine_list(self):
        result = self.core.route("history", "domain_query", {"query": "history"})
        self.assertFalse(result["ok"])
        self.assertEqual(len(result["supported_subjects"]), 13)

    def test_10_each_registered_subject_supports_open_domain_evidence_query(self):
        for subject in self.core.subjects:
            with self.subTest(subject=subject):
                result = self.core.route(subject, "domain_query", {"query": "an unseeded subject question"})
                self.assertTrue(result["ok"], result)
                self.assertEqual(result["result"]["status"], "no_approved_evidence")
                self.assertEqual(result["result"]["citations"], [])


if __name__ == "__main__":
    unittest.main()
