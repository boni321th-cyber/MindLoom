"""Chemistry formula validation against a maintained periodic table."""
import unittest
import types
from unittest.mock import patch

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


    def test_reaction_balance_rejects_empty_parenthesis_or_bracket_groups(self):
        for formula in ("H2()", "H2[]", "Ca(OH)2[]", "H2([ ])"):
            with self.subTest(formula=formula):
                result = self.engine.execute("reaction_balance", {
                    "reactants": [formula], "products": ["H2"],
                })["result"]
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["error"], "reaction_balance_failed")
                self.assertIn("empty_formula_group", result["detail"])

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

    def test_cantera_adapter_executes_tp_equilibrium_and_validates_result(self):
        class FakeSpecies:
            def __init__(self, fraction):
                self.X = [fraction]

        class FakeGas:
            species_names = ["H2", "O2", "H2O"]

            def __init__(self):
                self.T = 300.0
                self.P = 101325.0
                self.equilibrium_pair = None
                self.initial_state = None

            @property
            def TPX(self):
                return self.initial_state

            @TPX.setter
            def TPX(self, state):
                self.initial_state = state

            def equilibrate(self, pair):
                self.equilibrium_pair = pair

            def __getitem__(self, name):
                return FakeSpecies({"H2": 0.2, "O2": 0.3, "H2O": 0.5}[name])

        gas = FakeGas()
        fake_cantera = types.SimpleNamespace(one_atm=101325.0, Solution=lambda mechanism: gas)
        with patch.dict("sys.modules", {"cantera": fake_cantera}):
            result = self.engine.execute("chemical_equilibrium", {
                "temperature_k": 900,
                "pressure_atm": 2,
                "composition": "H2:2,O2:1",
                "mechanism": "h2o2.yaml",
            })["result"]

        self.assertTrue(result["ok"], result)
        self.assertEqual(gas.initial_state, (900.0, 202650.0, "H2:2,O2:1"))
        self.assertEqual(gas.equilibrium_pair, "TP")
        self.assertEqual(result["mole_fractions"], {"H2": 0.2, "O2": 0.3, "H2O": 0.5})
        self.assertEqual(result["pressure_pa"], 101325.0)

    def test_cantera_adapter_rejects_non_normalized_solver_output(self):
        class FakeSpecies:
            X = [0.25]

        class FakeGas:
            T = 300.0
            P = 101325.0
            species_names = ["H2", "O2"]

            @property
            def TPX(self):
                return None

            @TPX.setter
            def TPX(self, state):
                pass

            def equilibrate(self, pair):
                pass

            def __getitem__(self, name):
                return FakeSpecies()

        fake_cantera = types.SimpleNamespace(one_atm=101325.0, Solution=lambda mechanism: FakeGas())
        with patch.dict("sys.modules", {"cantera": fake_cantera}):
            result = self.engine.execute("chemical_equilibrium", {
                "temperature_k": 300, "pressure_atm": 1, "composition": "H2:1,O2:1"
            })["result"]
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["error"], "cantera_invalid_result")

    def test_native_cantera_equilibrium_when_optional_dependency_is_installed(self):
        try:
            import cantera  # noqa: F401
        except ImportError:
            self.skipTest("Cantera optional native dependency is not installed")

        result = self.engine.execute("chemical_equilibrium", {
            "temperature_k": 1000,
            "pressure_atm": 1,
            "composition": "H2:2,O2:1",
            "mechanism": "h2o2.yaml",
        })["result"]
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["tool"], "Cantera")
        self.assertAlmostEqual(result["temperature_k"], 1000, places=6)
        self.assertAlmostEqual(result["pressure_pa"], 101325, places=3)
        self.assertAlmostEqual(sum(result["mole_fractions"].values()), 1.0, places=6)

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
