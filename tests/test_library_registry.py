import unittest
from unittest.mock import patch, Mock
from src.engines.library_registry import inspect_libraries, load_library
from src.engines.biology_engine import BiologyEngine
from src.engines.chemistry_engine import ChemistryEngine
from src.engines.economics_engine import EconomicsEngine
from src.engines.geography_engine import GeographyEngine
from src.engines.ict_engine import ICTEngine
from src.engines.mathematics_engine import MathematicsEngine
from src.engines.physics_engine import PhysicsEngine
from src.engines.statistics_engine import StatisticsEngine

class LibraryRegistryTests(unittest.TestCase):
    def test_all_eight_engines_expose_library_status(self):
        engines=(BiologyEngine(),ChemistryEngine(),EconomicsEngine(),GeographyEngine(),
                 ICTEngine(),MathematicsEngine(),PhysicsEngine(),StatisticsEngine())
        for engine in engines:
            with self.subTest(subject=engine.subject_id):
                status=engine.library_status()
                self.assertTrue(status["ok"])
                self.assertEqual(status["subject"],engine.subject_id)
                self.assertEqual(status["startup_imports"],0)
                self.assertFalse(status["auto_install"])
                self.assertIsInstance(status["libraries"],list)

    def test_unknown_subject_is_rejected(self):
        self.assertEqual(inspect_libraries("unknown")["error"],"unknown_subject")

    def test_library_loader_imports_only_when_called(self):
        module=Mock()
        with patch("src.engines.library_registry.importlib.import_module",return_value=module) as importer:
            self.assertIs(load_library("optional.package"),module)
            importer.assert_called_once_with("optional.package")

    def test_chemistry_reports_wired_adapters(self):
        capabilities={row["capability"] for row in inspect_libraries("chemistry")["libraries"]}
        self.assertTrue({"molecule_analysis","reaction_balance","chemical_equilibrium"} <= capabilities)

    def test_unintegrated_engines_do_not_claim_external_adapters(self):
        for subject in ("biology","geography","physics","ict","economics"):
            with self.subTest(subject=subject):
                self.assertEqual(inspect_libraries(subject)["libraries"],[])

    def test_pearson_correlation_falls_back_without_scipy(self):
        from src.engines.statistics_engine import _correlation
        with patch("src.engines.statistics_engine.load_library",side_effect=ImportError("missing")):
            result=_correlation({"x":[1,2,3,4],"y":[2,4,6,8]})
        self.assertTrue(result["ok"])
        self.assertEqual(result["pearson_r"],1.0)
        self.assertFalse(result["significance"]["available"])

    def test_pearson_correlation_uses_scipy_when_available(self):
        from src.engines.statistics_engine import _correlation
        scipy_stats=Mock()
        scipy_stats.pearsonr.return_value=Mock(pvalue=0.0)
        with patch("src.engines.statistics_engine.load_library",return_value=scipy_stats):
            result=_correlation({"x":[1,2,3,4],"y":[2,4,6,8]})
        self.assertTrue(result["ok"])
        self.assertTrue(result["significance"]["available"])
        self.assertEqual(result["significance"]["method"],"scipy.stats.pearsonr")

if __name__=="__main__":
    unittest.main()
