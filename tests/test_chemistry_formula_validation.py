"""Chemistry formula validation against a maintained periodic table."""
import unittest

from src.engines.chemistry_engine import ChemistryEngine


class ChemistryFormulaValidationTests(unittest.TestCase):
    def setUp(self):
        self.engine = ChemistryEngine()

    def test_molecule_analysis_rejects_non_text_smiles_before_optional_import(self):
        for bad_value in (123, True, {"smiles": "CCO"}, ["CCO"]):
            with self.subTest(value=bad_value):
                result = self.engine.execute("molecule_analysis", {"smiles": bad_value})["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "smiles_must_be_text")

    def test_reaction_balance_rejects_non_text_formula_values(self):
        for bad_value in (123, True, {"formula": "H2"}, ["H2"]):
            with self.subTest(value=bad_value):
                result = self.engine.execute("reaction_balance", {
                    "reactants": [bad_value, "O2"],
                    "products": ["H2O"],
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "reaction_balance_failed")
                self.assertIn("reaction_formulas_must_be_text", result["detail"])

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

    def test_cantera_rejects_coerced_thermodynamic_inputs_before_optional_import(self):
        invalid_cases = (
            {"temperature_k": "300", "pressure_atm": 1, "composition": "H2:2,O2:1"},
            {"temperature_k": 300, "pressure_atm": "1", "composition": "H2:2,O2:1"},
            {"temperature_k": True, "pressure_atm": 1, "composition": "H2:2,O2:1"},
            {"temperature_k": 300, "pressure_atm": 1, "composition": {"H2": 2}},
            {"temperature_k": 300, "pressure_atm": 1, "composition": "H2:2", "mechanism": ["gri30.yaml"]},
            {"temperature_k": float("inf"), "pressure_atm": 1, "composition": "H2:2"},
            {"temperature_k": 300, "pressure_atm": 1, "composition": " "},
            {"temperature_k": 300, "pressure_atm": 1, "composition": "H2:2", "mechanism": "unknown.yaml"},
        )
        for payload in invalid_cases:
            with self.subTest(payload=payload):
                result = self.engine.execute("chemical_equilibrium", payload)["result"]
                self.assertFalse(result["ok"], result)
                self.assertIn(
                    result["error"],
                    {"invalid_thermodynamic_state", "unsupported_builtin_mechanism"},
                )

    def test_cantera_rejects_oversized_composition_before_optional_import(self):
        result = self.engine.execute("chemical_equilibrium", {
            "temperature_k": 300,
            "pressure_atm": 1,
            "composition": "H2:1," + ("X" * 1000),
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "invalid_thermodynamic_state")


if __name__ == "__main__":
    unittest.main()
