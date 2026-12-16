import unittest
from unittest.mock import patch

from src.engines.library_readiness import library_readiness


class LibraryReadinessTests(unittest.TestCase):
    def test_inventory_is_non_empty_and_explicitly_not_integration_proof(self):
        result = library_readiness()
        self.assertEqual(result["status"], "inventory_only")
        self.assertGreater(result["total_packages"], 20)
        self.assertIn("does not prove adapter integration", result["important_limit"])

    def test_subject_filter_returns_matching_groups(self):
        result = library_readiness("chemistry")
        self.assertIn("chemistry", result["groups"])
        self.assertNotIn("astronomy", result["groups"])
        self.assertIn("embedding-worker", result["groups"])
        self.assertIn("learning-science", result["groups"])
        self.assertIn("multimodal-models", result["groups"])

    def test_learning_science_inventory_is_available_to_all_subjects(self):
        result = library_readiness("history")
        self.assertIn("learning-science", result["groups"])
        self.assertIn("multimodal-models", result["groups"])
        self.assertIn("pyBKT", result["groups"]["learning-science"]["packages"])

    def test_unknown_package_is_reported_missing_without_importing_it(self):
        with patch("src.engines.library_readiness.find_spec", return_value=None):
            result = library_readiness("chemistry")
        self.assertEqual(result["available_packages"], 0)
        self.assertTrue(all(
            not package["available"]
            for group in result["groups"].values()
            for package in group["packages"].values()
        ))

    def test_heavy_package_spec_errors_fail_closed(self):
        with patch("src.engines.library_readiness.find_spec", side_effect=ModuleNotFoundError):
            result = library_readiness("biology")
        self.assertEqual(result["available_packages"], 0)


if __name__ == "__main__":
    unittest.main()
