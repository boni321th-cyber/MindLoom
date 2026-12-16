"""Tests for capability-driven lazy optional scientific-library adapters."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.engines.biology_engine import BiologyEngine
from src.engines.geography_engine import GeographyEngine
from src.engines.physics_engine import PhysicsEngine
from src.engines.library_registry import inspect_libraries


class ScientificAdapterRoutingTests(unittest.TestCase):
    def test_biology_uses_biopython_when_available(self):
        sequence = Mock()
        sequence.complement.return_value = "TGCAN"
        sequence.reverse_complement.return_value = "NACGT"
        module = SimpleNamespace(Seq=Mock(return_value=sequence))
        with patch("src.engines.biology_engine.load_library", return_value=module) as loader:
            result = BiologyEngine().execute("dna_sequence_analysis", {"sequence": "ACGTN"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["tool"], "Biopython")
        self.assertEqual(result["result"]["reverse_complement"], "NACGT")
        loader.assert_called_once_with("Bio.Seq")

    def test_biology_falls_back_if_biopython_is_missing(self):
        with patch("src.engines.biology_engine.load_library", side_effect=ImportError):
            result = BiologyEngine().execute("dna_sequence_analysis", {"sequence": "ACGTN"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["tool"], "MindLoom standard-library implementation")
        self.assertEqual(result["result"]["reverse_complement"], "NACGT")

    def test_physics_uses_pint_only_for_unit_conversion(self):
        quantity = Mock()
        quantity.to.return_value = SimpleNamespace(
            magnitude=20.0, units="meter / second", dimensionality="[length] / [time]")
        registry = Mock()
        registry.Quantity.return_value = quantity
        pint = SimpleNamespace(UnitRegistry=Mock(return_value=registry))
        with patch("src.engines.physics_engine.load_library", return_value=pint) as loader:
            result = PhysicsEngine().execute("unit_conversion", {
                "value": 72, "from_unit": "kilometer/hour", "to_unit": "meter/second"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["value"], 20.0)
        self.assertEqual(result["result"]["tool"], "Pint")
        loader.assert_called_once_with("pint")

    def test_physics_unit_conversion_reports_missing_optional_library(self):
        with patch("src.engines.physics_engine.load_library", side_effect=ImportError):
            result = PhysicsEngine().execute("unit_conversion", {
                "value": 1, "from_unit": "meter", "to_unit": "centimeter"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["result"]["error"], "optional_dependency_unavailable")

    def test_geography_uses_pyproj_wgs84_geodesic(self):
        geod = Mock()
        geod.inv.return_value = (90.0, -90.0, 111319.49)
        pyproj = SimpleNamespace(Geod=Mock(return_value=geod))
        with patch("src.engines.geography_engine.load_library", return_value=pyproj) as loader:
            result = GeographyEngine().execute("ellipsoidal_geodesic_distance", {
                "lat1": 0, "lon1": 0, "lat2": 0, "lon2": 1})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["ellipsoid"], "WGS84")
        self.assertAlmostEqual(result["result"]["ellipsoidal_distance_km"], 111.31949)
        loader.assert_called_once_with("pyproj")
        geod.inv.assert_called_once_with(0.0, 0.0, 1.0, 0.0)

    def test_geography_optional_library_failure_is_explicit(self):
        with patch("src.engines.geography_engine.load_library", side_effect=ImportError):
            result = GeographyEngine().execute("ellipsoidal_geodesic_distance", {
                "lat1": 0, "lon1": 0, "lat2": 1, "lon2": 1})
        self.assertFalse(result["ok"])
        self.assertEqual(result["result"]["library"], "PyProj")

    def test_registry_reports_only_newly_wired_adapters(self):
        expected = {
            "biology": {"dna_sequence_analysis"},
            "physics": {"unit_conversion"},
            "geography": {"ellipsoidal_geodesic_distance"},
        }
        for subject, capabilities in expected.items():
            with self.subTest(subject=subject):
                status = inspect_libraries(subject)
                self.assertTrue(status["ok"])
                self.assertEqual({row["capability"] for row in status["libraries"]}, capabilities)
                self.assertEqual(status["startup_imports"], 0)


if __name__ == "__main__":
    unittest.main()
