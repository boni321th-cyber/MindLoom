import unittest
from src.engines.biology_engine import BiologyEngine
from src.engines.chemistry_engine import ChemistryEngine
from src.engines.ict_engine import ICTEngine
from src.engines.statistics_engine import StatisticsEngine
from src.engines.economics_engine import EconomicsEngine

class SubjectEngineBatchTests(unittest.TestCase):
    def test_biology_requires_approved_source(self):
        e=BiologyEngine()
        self.assertEqual(e.coverage()["approved_passages"],0)
        e.ingest_source_passages([{"id":"p1","text":"Cell structure","source":{"title":"Textbook","locator":"p. 10"}}])
        self.assertEqual(e.execute("knowledge_search",{"query":"cell"})["result"]["matches"],[])
        e._knowledge["p1"]["review_status"]="approved"
        self.assertEqual(len(e.execute("knowledge_search",{"query":"cell"})["result"]["matches"]),1)

    def test_ict_base_conversion(self):
        e=ICTEngine()
        r=e.execute("base_conversion",{"value":"101101","source_base":2,"target_base":16})
        self.assertEqual(r["result"]["result"],"2D")

    def test_ict_truth_table(self):
        r=ICTEngine().execute("truth_table",{"operator":"XOR"})
        self.assertEqual([x["Y"] for x in r["result"]["rows"]],[0,1,1,0])

    def test_statistics_descriptive(self):
        r=StatisticsEngine().execute("descriptive_statistics",{"values":[1,2,2,3]})
        self.assertEqual(r["result"]["mean"],2)
        self.assertEqual(r["result"]["median"],2)
        self.assertEqual(r["result"]["modes"],[2])

    def test_statistics_frequency(self):
        r=StatisticsEngine().execute("frequency_table",{"values":[2,1,2]})
        self.assertEqual(r["result"]["total"],3)
        self.assertEqual(r["result"]["table"][1]["frequency"],2)

    def test_economics_equilibrium(self):
        r=EconomicsEngine().execute("market_equilibrium",{"demand_intercept":100,"demand_slope":2,"supply_intercept":10,"supply_slope":1})
        self.assertAlmostEqual(r["result"]["equilibrium_price"],30)
        self.assertAlmostEqual(r["result"]["equilibrium_quantity"],40)

    def test_economics_arc_elasticity(self):
        r=EconomicsEngine().execute("price_elasticity",{"quantity_initial":100,"quantity_final":80,"price_initial":10,"price_final":12})
        self.assertAlmostEqual(r["result"]["arc_price_elasticity"],-1.2222222222)

    def test_chemistry_declares_three_lazy_adapters(self):
        e=ChemistryEngine()
        self.assertEqual({x["capability_id"] for x in e.capability_manifest()},
                         {"molecule_analysis","reaction_balance","chemical_equilibrium"})
        self.assertTrue(all(x["state"]=="available" for x in e.capability_manifest()))

if __name__ == "__main__":
    unittest.main()
