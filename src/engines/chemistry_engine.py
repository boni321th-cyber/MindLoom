"""Unified Chemistry engine with optional, lazy scientific-library adapters."""
from __future__ import annotations
from typing import Any
from functools import lru_cache
import math
import re
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _rdkit(p:dict[str,Any])->dict[str,Any]:
    raw_smiles = p.get("smiles")
    if not isinstance(raw_smiles, str):
        return {"ok": False, "error": "smiles_must_be_text"}
    smiles = raw_smiles.strip()
    if not smiles or len(smiles) > 10000:
        return {"ok": False, "error": "invalid_smiles_length"}
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors, rdMolDescriptors
        mol=Chem.MolFromSmiles(smiles)
        if mol is None: return {"ok":False,"error":"invalid_smiles"}
        return {"ok":True,"canonical_smiles":Chem.MolToSmiles(mol),"formula":rdMolDescriptors.CalcMolFormula(mol),"molar_mass_g_mol":Descriptors.MolWt(mol),"atom_count":mol.GetNumAtoms(),"bond_count":mol.GetNumBonds(),"tool":"RDKit"}
    except ImportError as exc: return {"ok":False,"error":"rdkit_unavailable","detail":type(exc).__name__}
    except Exception as exc: return {"ok":False,"error":"rdkit_runtime_error","detail":type(exc).__name__}
@lru_cache(maxsize=1)
def _periodic_table_elements():
    from periodictable import elements
    return elements


@lru_cache(maxsize=128)
def _is_known_element_symbol(symbol: str) -> bool:
    try:
        _periodic_table_elements().symbol(symbol)
        return True
    except ValueError:
        return False


def _parse_formula(formula: str) -> dict[str, int]:
    """Parse a molecular formula with nested () or [] groups and integer subscripts."""
    if not isinstance(formula, str):
        raise ValueError("formula_must_be_text")
    value = formula.strip()
    # Chemical element symbols and conventional formula syntax are ASCII.
    # Unicode lookalikes and non-ASCII digit classes must not be interpreted
    # as formula tokens or silently normalized by downstream parsers.
    if not value or len(value) > 120 or not value.isascii():
        raise ValueError("invalid_formula")
    index = 0
    max_total_atoms = 1_000_000

    def add_count(counts, element, amount):
        if amount < 1 or sum(counts.values()) + amount > max_total_atoms:
            raise ValueError("formula_atom_count_too_large")
        counts[element] = counts.get(element, 0) + amount

    def group(closing=None, depth=0):
        nonlocal index
        if depth > 32:
            raise ValueError("formula_nesting_too_deep")
        counts = {}
        while index < len(value):
            char = value[index]
            if closing and char == closing:
                index += 1
                return counts
            if char in ")]":
                raise ValueError("unmatched_group")
            if char in "([":
                expected = ")" if char == "(" else "]"
                index += 1
                nested = group(expected, depth + 1)
                if not nested:
                    raise ValueError("empty_formula_group")
                multiplier = number()
                for element, amount in nested.items():
                    add_count(counts, element, amount * multiplier)
                continue
            if not char.isupper():
                raise ValueError("invalid_formula_token")
            element = char
            index += 1
            if index < len(value) and value[index].islower():
                element += value[index]
                index += 1
            if not _is_known_element_symbol(element):
                raise ValueError(f"unknown_element_symbol:{element}")
            multiplier = number()
            add_count(counts, element, multiplier)
        if closing:
            raise ValueError("unclosed_group")
        return counts

    def number():
        nonlocal index
        begin = index
        while index < len(value) and value[index].isdigit():
            index += 1
        result = int(value[begin:index]) if index > begin else 1
        if result < 1 or result > 100000:
            raise ValueError("invalid_atom_count")
        return result

    result = group()
    if not result:
        raise ValueError("empty_formula")
    return result


def _balance_internal(reactants, products) -> dict[str, Any]:
    import sympy as sp
    if not isinstance(reactants, (list, tuple)) or not isinstance(products, (list, tuple)):
        raise ValueError("reactants_and_products_must_be_lists")
    if not reactants or not products or len(reactants) + len(products) > 24:
        raise ValueError("invalid_reaction_size")
    raw_formulas = [*reactants, *products]
    if any(not isinstance(item, str) for item in raw_formulas):
        raise ValueError("reaction_formulas_must_be_text")
    formulas = [item.strip() for item in raw_formulas]
    if any(not x or len(x) > 120 for x in formulas) or len(set(formulas)) != len(formulas):
        raise ValueError("empty_or_duplicate_formula")
    compositions = [_parse_formula(formula) for formula in formulas]
    elements = sorted({element for composition in compositions for element in composition})
    matrix = []
    for element in elements:
        matrix.append([
            composition.get(element, 0) * (1 if i < len(reactants) else -1)
            for i, composition in enumerate(compositions)
        ])
    nullspace = sp.Matrix(matrix).nullspace()
    if not nullspace:
        raise ValueError("no_stoichiometric_solution")
    vector = next((item for item in nullspace
                   if all(value > 0 for value in item) or all(value < 0 for value in item)), None)
    if vector is None:
        raise ValueError("ambiguous_stoichiometric_solution")
    if all(value < 0 for value in vector):
        vector = -vector
    denominator = math.lcm(*(int(value.q) for value in vector))
    integers = [int(value * denominator) for value in vector]
    divisor = math.gcd(*integers)
    coefficients = [value // divisor for value in integers]
    if any(value <= 0 for value in coefficients):
        raise ValueError("nonpositive_stoichiometric_coefficient")
    return {
        "ok": True,
        "reactants": {formula: coefficient for formula, coefficient in zip(reactants, coefficients[:len(reactants)])},
        "products": {formula: coefficient for formula, coefficient in zip(products, coefficients[len(reactants):])},
        "coefficients": coefficients,
        "elements": elements,
        "tool": "MindLoom stoichiometric matrix solver (SymPy)",
        "verification": "Every element has equal atom counts on both sides.",
    }


def _chempy(p:dict[str,Any])->dict[str,Any]:
    try:
        left_values, right_values = p["reactants"], p["products"]
        if (not isinstance(left_values, (list, tuple)) or not isinstance(right_values, (list, tuple))
                or not left_values or not right_values or len(left_values) + len(right_values) > 24):
            raise ValueError("invalid_reaction_size")
        raw_formulas = [*left_values, *right_values]
        if any(not isinstance(item, str) for item in raw_formulas):
            raise ValueError("reaction_formulas_must_be_text")
        left_values = [item.strip() for item in left_values]
        right_values = [item.strip() for item in right_values]
        formulas = [*left_values, *right_values]
        if any(not item or len(item) > 120 for item in formulas):
            raise ValueError("invalid_reaction_formula_list")
        if len(set(formulas)) != len(formulas):
            raise ValueError("empty_or_duplicate_formula")
        # Validate element symbols before either library or fallback solver runs.
        for formula in formulas:
            _parse_formula(formula)
        try:
            from chempy import balance_stoichiometry
        except ImportError:
            return _balance_internal(left_values, right_values)
        r, prod = balance_stoichiometry(set(left_values), set(right_values))
        return {"ok": True, "reactants": dict(r), "products": dict(prod), "tool": "ChemPy"}
    except (ImportError, KeyError, TypeError, ValueError, ArithmeticError, RecursionError) as exc:
        return {"ok": False, "error": "reaction_balance_failed", "detail": str(exc)[:160]}

def _cantera(p:dict[str,Any])->dict[str,Any]:
    # Validate the public JSON contract before importing the optional native
    # dependency, so malformed inputs fail consistently on every deployment.
    raw_temperature = p.get("temperature_k")
    raw_pressure = p.get("pressure_atm")
    raw_composition = p.get("composition")
    mechanism = p.get("mechanism", "gri30.yaml")
    if (isinstance(raw_temperature, bool) or not isinstance(raw_temperature, (int, float))
            or isinstance(raw_pressure, bool) or not isinstance(raw_pressure, (int, float))
            or not isinstance(raw_composition, str) or not isinstance(mechanism, str)):
        return {"ok": False, "error": "invalid_thermodynamic_state"}
    try:
        temperature = float(raw_temperature)
        pressure = float(raw_pressure)
    except (TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_thermodynamic_state"}
    composition = raw_composition.strip()
    mechanism = mechanism.strip()
    if (not math.isfinite(temperature) or not math.isfinite(pressure)
            or temperature <= 0 or pressure <= 0 or not composition
            or len(composition) > 1000):
        return {"ok": False, "error": "invalid_thermodynamic_state"}
    if mechanism not in {"gri30.yaml", "h2o2.yaml", "air.yaml"}:
        return {"ok": False, "error": "unsupported_builtin_mechanism"}
    try:
        import cantera as ct
        gas=ct.Solution(mechanism)
        gas.TPX = temperature, pressure * ct.one_atm, composition
        gas.equilibrate("TP")
        try:
            result_temperature = float(gas.T)
            result_pressure = float(gas.P)
            all_fractions = {
                name: float(gas[name].X[0]) for name in gas.species_names
            }
            fraction_total = math.fsum(all_fractions.values())
            if (not math.isfinite(result_temperature) or result_temperature <= 0
                    or not math.isfinite(result_pressure) or result_pressure <= 0
                    or not all_fractions
                    or any(not math.isfinite(value) or value < 0 or value > 1
                           for value in all_fractions.values())
                    or not math.isclose(fraction_total, 1.0, rel_tol=0, abs_tol=1e-6)):
                raise ValueError("invalid_equilibrium_output")
        except (TypeError, ValueError, OverflowError, KeyError, IndexError):
            return {"ok": False, "error": "cantera_invalid_result"}
        return {
            "ok": True,
            "temperature_k": result_temperature,
            "pressure_pa": result_pressure,
            "mole_fractions": {
                name: value for name, value in all_fractions.items() if value > 1e-10
            },
            "tool": "Cantera",
        }
    except ImportError as exc: return {"ok":False,"error":"cantera_unavailable","detail":type(exc).__name__}
    except Exception as exc: return {"ok":False,"error":"cantera_calculation_failed","detail":type(exc).__name__}
class ChemistryEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("chemistry","Chemistry",version="0.2.0")
        self.declare_capability(CapabilitySpec("molecule_analysis","SMILES molecule formula and descriptors",lambda:_rdkit,("smiles",)))
        self.declare_capability(CapabilitySpec("reaction_balance","Balance a chemical reaction using ChemPy",lambda:_chempy,("reactants","products")))
        self.declare_capability(CapabilitySpec("chemical_equilibrium","Calculate gas equilibrium using Cantera",lambda:_cantera,("temperature_k","pressure_atm","composition")))
def create_engine()->ChemistryEngine: return ChemistryEngine()
