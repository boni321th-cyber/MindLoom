"""Chemistry formula validation against a maintained periodic table."""
import unittest

from src.engines.chemistry_engine import ChemistryEngine


class ChemistryFormulaValidationTests(unittest.TestCase):
    def setUp(self):
        self.engine = ChemistryEngine()

    def test_reaction_balance_rejects_unknown_element_symbols(self):
        result = self.engine.execute("reaction_balance", {
            "reactants": ["Xx2", "H2"],
            "products": ["XxH2"],
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "reaction_balance_failed")
        self.assertIn("unknown_element_symbol:Xx", result["detail"])

    def test_reaction_balance_accepts_valid_symbols_and_conserves_atoms(self):
        result = self.engine.execute("reaction_balance", {
            "reactants": ["H2", "O2"],
            "products": ["H2O"],
        })["result"]
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["reactants"], {"H2": 2, "O2": 1})
        self.assertEqual(result["products"], {"H2O": 2})


if __name__ == "__main__":
    unittest.main()
