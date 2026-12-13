import unittest

from src.engines.biology_engine import BiologyEngine
from src.engines.chemistry_engine import ChemistryEngine
from src.engines.ict_engine import ICTEngine
from src.engines.statistics_engine import StatisticsEngine
from src.engines.economics_engine import EconomicsEngine
from src.engines.physics_engine import PhysicsEngine
from src.engines.mathematics_engine import MathematicsEngine
from src.engines.geography_engine import GeographyEngine
from src.engines.global_core import GlobalCore


class SubjectEngineBatchTests(unittest.TestCase):
    def test_all_subjects_share_source_grounded_contract(self):
        engines = [BiologyEngine(), ChemistryEngine(), GeographyEngine(),
                   ICTEngine(), MathematicsEngine(), PhysicsEngine(),
                   StatisticsEngine(), EconomicsEngine()]
        for engine in engines:
            with self.subTest(subject=engine.subject_id):
                self.assertEqual(engine.coverage()["approved_passages"], 0)
                self.assertEqual(engine.coverage()["pending_passages"], 0)
                self.assertIn("knowledge_search",
                              {item["capability_id"] for item in engine.capability_manifest()})

    def test_biology_never_imports_preapproved_content(self):
        e = BiologyEngine()
        result = e.ingest_source_passages([{
            "id": "passage-1", "text": "Caller-supplied passage",
            "review_status": "approved",
            "source": {"title": "Supplied source", "locator": "page 1"}
        }])
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(e.coverage()["approved_passages"], 0)
        self.assertFalse(e.review_passage("passage-1", True))
        self.assertTrue(e.review_passage("passage-1", True, reviewer="test reviewer",
                                          rationale="Isolated unit test review"))
        self.assertEqual(len(e.execute("knowledge_search", {"query": "supplied"})["result"]["matches"]), 1)

    def test_pdf_pages_enter_pending_source_review_state(self):
        e = GeographyEngine()
        digest = "a" * 64
        result = e.ingest_document_result({
            "ok": True,
            "source": {"title": "Uploaded source", "filename": "source.pdf",
                       "subject": "geography", "sha256": digest},
            "pages": [
                {"page": 3, "text": "Extracted page text for source review.",
                 "status": "extracted"},
                {"page": 4, "text": "", "status": "ocr_required"},
            ],
        })
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["rejected"], 1)
        self.assertFalse(result["auto_approved"])
        self.assertEqual(e.coverage()["approved_passages"], 0)
        self.assertEqual(e.coverage()["pending_passages"], 1)

    def test_ict_base_conversion(self):
        r = ICTEngine().execute("base_conversion", {"value": "101101", "source_base": 2, "target_base": 16})
        self.assertEqual(r["result"]["result"], "2D")

    def test_ict_truth_table(self):
        r = ICTEngine().execute("truth_table", {"operator": "XOR"})
        self.assertEqual([x["Y"] for x in r["result"]["rows"]], [0, 1, 1, 0])

    def test_statistics_descriptive(self):
        r = StatisticsEngine().execute("descriptive_statistics", {"values": [1, 2, 2, 3]})
        self.assertEqual(r["result"]["mean"], 2)
        self.assertEqual(r["result"]["median"], 2)
        self.assertEqual(r["result"]["modes"], [2])

    def test_statistics_frequency(self):
        r = StatisticsEngine().execute("frequency_table", {"values": [2, 1, 2]})
        self.assertEqual(r["result"]["total"], 3)
        self.assertEqual(r["result"]["table"][1]["frequency"], 2)

    def test_economics_equilibrium(self):
        r = EconomicsEngine().execute("market_equilibrium", {
            "demand_intercept": 100, "demand_slope": 2,
            "supply_intercept": 10, "supply_slope": 1})
        self.assertAlmostEqual(r["result"]["equilibrium_price"], 30)
        self.assertAlmostEqual(r["result"]["equilibrium_quantity"], 40)

    def test_economics_arc_elasticity(self):
        r = EconomicsEngine().execute("price_elasticity", {
            "quantity_initial": 100, "quantity_final": 80,
            "price_initial": 10, "price_final": 12})
        self.assertAlmostEqual(r["result"]["arc_price_elasticity"], -1.2222222222)

    def test_chemistry_declares_lazy_adapters(self):
        e = ChemistryEngine()
        ids = {x["capability_id"] for x in e.capability_manifest()}
        self.assertTrue({"knowledge_search", "molecule_analysis", "reaction_balance",
                         "chemical_equilibrium"}.issubset(ids))
        self.assertTrue(all(x["state"] == "available" for x in e.capability_manifest()))

    def test_physics_projectile(self):
        r = PhysicsEngine().execute("projectile_motion", {"speed_m_s": 20, "angle_deg": 45})
        self.assertAlmostEqual(r["result"]["maximum_height_m"], 10.1971621, places=5)
        self.assertGreater(r["result"]["flight_time_s"], 0)

    def test_math_linear_equation(self):
        r = MathematicsEngine().execute("linear_equation", {"equation": "2x+3=11"})
        self.assertEqual(r["result"]["solutions"], ["4"])

    def test_global_core_lazy_subject_routing(self):
        core = GlobalCore()
        self.assertEqual(core.health()["instantiated_subjects"], [])
        r = core.route("ict", "base_conversion", {"value": "1111", "source_base": 2, "target_base": 10})
        self.assertEqual(r["result"]["result"], "15")
        self.assertEqual(core.health()["instantiated_subjects"], ["ict"])

    def test_global_core_rejects_unknown_subject(self):
        self.assertEqual(GlobalCore().route("astronomy", "x", {})["status"], "unknown_subject")


if __name__ == "__main__":
    unittest.main()
