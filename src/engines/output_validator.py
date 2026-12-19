"""Conservative validation of executable engine outputs before UI release.

Structural validation is not a proof of scientific or factual correctness.
Selected deterministic capabilities are recomputed from their original inputs;
other domain outputs remain marked for review unless a dedicated check exists.
"""
from __future__ import annotations
import math
from typing import Any

_SUBJECT_ENGINE_CAPABILITIES = {
    # Shared reviewed-source retrieval capabilities.
    "domain_query", "knowledge_search",
    # Mathematics, Physics, Chemistry, Biology and Geography.
    "linear_equation", "symbolic_calculus", "numerical_ode", "linear_algebra", "projectile_motion", "linear_kinematics",
    "work_and_energy", "unit_conversion", "molecule_analysis",
    "reaction_balance", "chemical_equilibrium", "dna_sequence_analysis",
    "great_circle_distance", "spherical_polygon_area",
    "ellipsoidal_geodesic_distance", "ellipsoidal_polygon_area",
    # ICT, Economics, Statistics, Electronics and Astronomy.
    "base_conversion", "truth_table", "boolean_expression_truth_table",
    "market_equilibrium", "price_elasticity", "descriptive_statistics",
    "frequency_table", "pearson_correlation", "one_sample_t_test",
    "probability_distribution", "hypothesis_test", "ohms_law",
    "kepler_orbital_period",
    # Language, Music and Computer Science.
    "text_profile", "midi_pitch_frequency", "python_static_analysis",
    # History, Business, Accounting, Psychology, Sociology, Politics,
    # Philosophy, Law, Engineering, Health/Sports and Arts/Design.
    "chronology_audit", "timeline_interval_analysis", "break_even_analysis",
    "unit_economics", "discounted_cash_flow", "inventory_turnover",
    "financial_ratios", "straight_line_depreciation", "cash_conversion_cycle",
    "likert_scale_score", "cronbach_alpha", "z_score_standardization",
    "categorical_crosstab", "shannon_diversity", "gini_coefficient",
    "dhondt_seat_allocation", "largest_remainder_allocation", "voter_turnout",
    "argument_structure", "propositional_truth_table",
    "propositional_argument_validity", "legal_citation_completeness",
    "irac_structure_check", "axial_member_analysis",
    "simply_supported_beam_center_load", "thermal_expansion",
    "session_training_load", "weekly_training_load_summary",
    "color_contrast", "hsl_color_harmony", "palette_contrast_audit",
}


def _finite_product(*values: float) -> float:
    """Multiply finite values while combining exponents before materialization."""
    mantissa, exponent = 1.0, 0
    for value in values:
        if value == 0:
            return 0.0
        part, power = math.frexp(value)
        mantissa *= part
        exponent += power
        mantissa, adjustment = math.frexp(mantissa)
        exponent += adjustment
    return math.ldexp(mantissa, exponent)


def _safe_structure(value: Any, depth: int = 0, budget: list[int] | None = None) -> bool:
    """Bound total payload nodes, text bytes and nesting across every capability."""
    if budget is None:
        budget = [20000, 4_000_000]
    budget[0] -= 1
    if budget[0] < 0 or depth > 8:
        return False
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, int):
        return value.bit_length() <= 1024
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, str):
        budget[1] -= len(value)
        return 0 <= budget[1] and len(value) <= 2_000_000
    if isinstance(value, dict):
        if len(value) > 256:
            return False
        for key, item in value.items():
            if not isinstance(key, str) or len(key) > 128:
                return False
            budget[1] -= len(key)
            if budget[1] < 0 or not _safe_structure(item, depth + 1, budget):
                return False
        return True
    if isinstance(value, (list, tuple)):
        return len(value) <= 10000 and all(
            _safe_structure(item, depth + 1, budget) for item in value
        )
    return False


def _valid_step(step: Any) -> bool:
    if (not isinstance(step, dict)
            or not isinstance(step.get("say"), str)
            or not step["say"].strip() or len(step["say"]) > 12000):
        return False
    if "text" in step and (
            not isinstance(step.get("text"), str) or len(step["text"]) > 12000):
        return False
    graph = step.get("graph")
    if graph is not None:
        if not isinstance(graph, dict):
            return False
        xs, ys = graph.get("xs"), graph.get("ys")
        if xs is not None or ys is not None:
            if (not isinstance(xs, list) or not isinstance(ys, list)
                    or not 2 <= len(xs) <= 2000 or len(xs) != len(ys)
                    or any(isinstance(value, bool) or not isinstance(value, (int, float))
                           or not math.isfinite(value) for value in xs + ys)):
                return False
    return _safe_structure(step)


class EngineOutputValidator:
    """Validates output shape and performs narrowly-scoped deterministic checks."""
    def validate(self, capability: str, payload: dict[str, Any],
                 input_payload: dict[str, Any] | None = None) -> dict[str, Any]:
        if (not isinstance(payload, dict) or payload.get("ok") is not True):
            return self._blocked("Engine output must be a successful object.")
        if not _safe_structure(payload):
            return self._blocked("Engine output exceeds the bounded structural contract.")
        checks = []
        domain_checked = False

        # Independently recompute deterministic subject calculations from the
        # original validated inputs. Shape checks alone are not enough.
        if input_payload is not None and isinstance(input_payload, dict):
            def close(field, expected):
                actual = payload.get(field)
                return (not isinstance(actual, bool) and isinstance(actual, (int, float))
                        and math.isfinite(float(actual))
                        and math.isclose(float(actual), float(expected), rel_tol=1e-9, abs_tol=1e-9))
            def close_frequency_value(actual, expected):
                return (not isinstance(actual, bool) and isinstance(actual, (int, float))
                        and math.isfinite(float(actual))
                        and math.isclose(float(actual), float(expected), rel_tol=1e-12, abs_tol=1e-12))
            def close_fraction(field, expected):
                actual = payload.get("mole_fractions", {}).get(field)
                return (not isinstance(actual, bool) and isinstance(actual, (int, float))
                        and math.isfinite(float(actual))
                        and math.isclose(float(actual), float(expected), rel_tol=1e-8, abs_tol=1e-12))
            try:
                if capability == "linear_algebra":
                    from src.engines.linear_algebra_executor import LinearAlgebraExecutor
                    recomputed = LinearAlgebraExecutor().execute(input_payload)
                    if recomputed.get("ok") is not True:
                        return self._blocked("SymPy could not recompute the submitted linear-algebra operation.")
                    for field in ("operation", "matrix", "result", "method", "scope"):
                        if payload.get(field) != recomputed.get(field):
                            return self._blocked(f"Linear-algebra field {field} does not match recomputation.")
                    checks.append("sympy_linear_algebra_recomputed_from_original_input")
                    domain_checked = True
                elif capability == "symbolic_calculus":
                    from src.engines.symbolic_calculus_executor import SymbolicCalculusExecutor
                    recomputed = SymbolicCalculusExecutor().execute(input_payload)
                    if recomputed.get("ok") is not True:
                        return self._blocked("SymPy could not recompute the submitted calculus operation.")
                    if recomputed.get("operation") == "definite_integral":
                        for field in ("operation", "expression", "variable", "lower_bound", "upper_bound",
                                      "function_evaluations", "method", "tool", "tool_version"):
                            if payload.get(field) != recomputed.get(field):
                                return self._blocked(f"Numerical calculus field {field} does not match recomputation.")
                        if not close("result", recomputed["result"]) or not close("estimated_error", recomputed["estimated_error"]):
                            return self._blocked("Numerical integral or its error estimate does not match recomputation.")
                        checks.append("scipy_definite_integral_recomputed_from_original_input")
                    else:
                        for field in ("operation", "expression", "variable", "result", "order", "point", "direction", "method"):
                            if payload.get(field) != recomputed.get(field):
                                return self._blocked(f"Symbolic calculus field {field} does not match recomputation.")
                        checks.append("sympy_calculus_recomputed_from_original_input")
                    domain_checked = True
                elif capability == "numerical_ode":
                    from src.engines.numerical_ode_executor import NumericalODEExecutor
                    recomputed = NumericalODEExecutor().execute(input_payload)
                    if recomputed.get("ok") is not True:
                        return self._blocked("SciPy could not recompute the submitted differential equation.")
                    for field in ("equation", "method", "initial_value", "t_start", "t_end",
                                  "sample_points", "function_evaluations", "evaluation_budget", "solver_status",
                                  "tool", "tool_version", "tolerances"):
                        if payload.get(field) != recomputed.get(field):
                            return self._blocked(f"Numerical ODE field {field} does not match recomputation.")
                    expected_time = recomputed.get("time", [])
                    expected_values = recomputed.get("value", [])
                    actual_time = payload.get("time")
                    actual_values = payload.get("value")
                    if (not isinstance(actual_time, list) or not isinstance(actual_values, list)
                            or len(actual_time) != len(expected_time)
                            or len(actual_values) != len(expected_values)
                            or not all(
                                not isinstance(actual, bool) and isinstance(actual, (int, float))
                                and math.isfinite(float(actual))
                                and math.isclose(float(actual), float(expected), rel_tol=1e-8, abs_tol=1e-10)
                                for actual, expected in zip(actual_time, expected_time)
                            )
                            or not all(
                                not isinstance(actual, bool) and isinstance(actual, (int, float))
                                and math.isfinite(float(actual))
                                and math.isclose(float(actual), float(expected), rel_tol=1e-8, abs_tol=1e-10)
                                for actual, expected in zip(actual_values, expected_values)
                            )):
                        return self._blocked("Numerical ODE trajectory does not match recomputation.")
                    checks.append("scipy_ode_trajectory_recomputed_from_original_input")
                    domain_checked = True
                elif capability == "chemical_equilibrium":
                    raw_temperature = input_payload.get("temperature_k")
                    raw_pressure = input_payload.get("pressure_atm")
                    composition = input_payload.get("composition")
                    mechanism = input_payload.get("mechanism", "gri30.yaml")
                    if (isinstance(raw_temperature, bool) or not isinstance(raw_temperature, (int, float))
                            or isinstance(raw_pressure, bool) or not isinstance(raw_pressure, (int, float))
                            or not isinstance(composition, str) or not composition.strip()
                            or len(composition.strip()) > 1000
                            or mechanism not in {"gri30.yaml", "h2o2.yaml", "air.yaml"}):
                        return self._blocked("Cantera equilibrium inputs are malformed.")
                    temperature = float(raw_temperature)
                    pressure_pa = float(raw_pressure) * 101325.0
                    if (not math.isfinite(temperature) or temperature <= 0
                            or not math.isfinite(pressure_pa) or pressure_pa <= 0):
                        return self._blocked("Cantera equilibrium inputs must be finite and positive.")
                    try:
                        import cantera as ct
                        independent_gas = ct.Solution(mechanism)
                        independent_gas.TPX = temperature, pressure_pa, composition.strip()
                        independent_gas.equilibrate("TP")
                        expected_fractions = {
                            name: float(independent_gas[name].X[0])
                            for name in independent_gas.species_names
                            if float(independent_gas[name].X[0]) > 1e-10
                        }
                        expected_pressure = float(independent_gas.P)
                        expected_temperature = float(independent_gas.T)
                    except Exception:
                        return self._blocked("Cantera could not independently recompute the submitted TP equilibrium.")
                    if (not math.isfinite(expected_temperature) or not math.isfinite(expected_pressure)
                            or not close("temperature_k", expected_temperature)
                            or not close("pressure_pa", expected_pressure)):
                        return self._blocked("Cantera equilibrium state does not match independent recomputation.")
                    fractions = payload.get("mole_fractions")
                    if (not isinstance(fractions, dict) or set(fractions) != set(expected_fractions)
                            or any(not isinstance(name, str) or not name.strip()
                                   or isinstance(value, bool) or not isinstance(value, (int, float))
                                   or not math.isfinite(float(value)) or not 0 <= float(value) <= 1
                                   for name, value in fractions.items())):
                        return self._blocked("Cantera mole-fraction output is malformed.")
                    if any(not close_fraction(name, value) for name, value in expected_fractions.items()):
                        return self._blocked("Cantera mole fractions do not match independent recomputation.")
                    if payload.get("tool") != "Cantera":
                        return self._blocked("Chemical-equilibrium tool provenance is invalid.")
                    checks.append("cantera_tp_equilibrium_recomputed_with_fresh_solution")
                    domain_checked = True
                elif capability == "unit_conversion":
                    raw_value = input_payload.get("value")
                    source_unit = input_payload.get("source_unit")
                    target_unit = input_payload.get("target_unit")
                    if (isinstance(raw_value, bool) or not isinstance(raw_value, (int, float))
                            or not math.isfinite(float(raw_value))
                            or not isinstance(source_unit, str) or not source_unit.strip()
                            or len(source_unit) > 80
                            or not isinstance(target_unit, str) or not target_unit.strip()
                            or len(target_unit) > 80):
                        return self._blocked("Unit-conversion inputs are malformed.")
                    try:
                        import pint
                        independent_registry = pint.UnitRegistry(autoconvert_offset_to_baseunit=True)
                        independently_converted = independent_registry.Quantity(
                            float(raw_value), source_unit.strip()
                        ).to(target_unit.strip())
                        expected_magnitude = float(independently_converted.magnitude)
                        expected_target = str(independently_converted.units)
                        expected_dimensions = str(independently_converted.dimensionality)
                    except Exception:
                        return self._blocked("Pint could not independently recompute the requested unit conversion.")
                    actual_magnitude = payload.get("converted_value")
                    if (not math.isfinite(expected_magnitude)
                            or isinstance(actual_magnitude, bool)
                            or not isinstance(actual_magnitude, (int, float))
                            or not math.isfinite(float(actual_magnitude))
                            or not math.isclose(float(actual_magnitude), expected_magnitude,
                                                rel_tol=1e-9, abs_tol=1e-9)
                            or not close("input_value", float(raw_value))
                            or payload.get("input_unit") != source_unit.strip()
                            or payload.get("target_unit") != expected_target
                            or payload.get("dimensionality") != expected_dimensions
                            or payload.get("tool") != "Pint"
                            or payload.get("tool_version") != pint.__version__):
                        return self._blocked("Unit-conversion output does not match independent Pint recomputation.")
                    checks.append("unit_conversion_recomputed_with_fresh_pint_registry")
                    domain_checked = True
                elif capability == "molecule_analysis":
                    smiles = input_payload.get("smiles")
                    if not isinstance(smiles, str) or not smiles.strip() or len(smiles.strip()) > 10000:
                        return self._blocked("RDKit molecule input is malformed.")
                    try:
                        from rdkit import Chem
                        from rdkit.Chem import Descriptors, rdMolDescriptors
                        molecule = Chem.MolFromSmiles(smiles.strip())
                        if molecule is None:
                            return self._blocked("RDKit could not parse the submitted SMILES.")
                        expected = {
                            "canonical_smiles": Chem.MolToSmiles(molecule),
                            "formula": rdMolDescriptors.CalcMolFormula(molecule),
                            "molar_mass_g_mol": float(Descriptors.MolWt(molecule)),
                            "atom_count": molecule.GetNumAtoms(),
                            "bond_count": molecule.GetNumBonds(),
                        }
                    except Exception:
                        return self._blocked("RDKit could not independently recompute molecule descriptors.")
                    if (payload.get("tool") != "RDKit"
                            or payload.get("canonical_smiles") != expected["canonical_smiles"]
                            or payload.get("formula") != expected["formula"]
                            or type(payload.get("atom_count")) is not int
                            or payload.get("atom_count") != expected["atom_count"]
                            or type(payload.get("bond_count")) is not int
                            or payload.get("bond_count") != expected["bond_count"]
                            or not close("molar_mass_g_mol", expected["molar_mass_g_mol"])):
                        return self._blocked("RDKit molecule descriptors do not match independent recomputation.")
                    checks.append("rdkit_molecule_descriptors_recomputed")
                    domain_checked = True
                elif capability == "reaction_balance":
                    from src.engines.chemistry_engine import _parse_formula
                    reactants = input_payload.get("reactants")
                    products = input_payload.get("products")
                    if (not isinstance(reactants, (list, tuple))
                            or not isinstance(products, (list, tuple))
                            or not reactants or not products
                            or len(reactants) + len(products) > 24
                            or any(not isinstance(item, str) or not item.strip()
                                   or len(item) > 120 for item in [*reactants, *products])):
                        return self._blocked("Reaction-balance inputs are malformed.")
                    left_expected, right_expected = set(reactants), set(products)
                    if (len(left_expected) != len(reactants) or len(right_expected) != len(products)
                            or left_expected & right_expected):
                        return self._blocked("Reaction-balance inputs contain duplicate or overlapping species.")
                    left = payload.get("reactants")
                    right = payload.get("products")
                    if (not isinstance(left, dict) or not isinstance(right, dict)
                            or set(left) != left_expected or set(right) != right_expected):
                        return self._blocked("Balanced reaction species do not match the submitted reaction.")
                    coefficients = []
                    for side in (left, right):
                        for formula, coefficient in side.items():
                            if type(coefficient) is not int or coefficient <= 0:
                                return self._blocked("Reaction coefficients must be positive integers.")
                            coefficients.append(coefficient)
                    atom_balance = {}
                    for side, sign in ((left, 1), (right, -1)):
                        for formula, coefficient in side.items():
                            for element, count in _parse_formula(formula).items():
                                atom_balance[element] = atom_balance.get(element, 0) + sign * count * coefficient
                    if any(total != 0 for total in atom_balance.values()):
                        return self._blocked("Balanced reaction does not conserve every element.")
                    divisor = math.gcd(*coefficients)
                    if divisor != 1:
                        return self._blocked("Reaction coefficients are not in lowest whole-number ratio.")
                    checks.append("reaction_stoichiometry_recomputed")
                    domain_checked = True
                elif capability == "dna_sequence_analysis":
                    raw_sequence = input_payload.get("sequence")
                    if not isinstance(raw_sequence, str) or not raw_sequence.isascii() or len(raw_sequence) > 4_000_000:
                        return self._blocked("DNA sequence input is outside the independent verification contract.")
                    sequence = "".join(raw_sequence.upper().split()).replace("U", "T")
                    alphabet = "ACGTRYSWKMBDHVN"
                    if not sequence or len(sequence) > 2_000_000 or any(base not in alphabet for base in sequence):
                        return self._blocked("DNA sequence input is invalid for independent verification.")
                    from collections import Counter
                    counts = {base: 0 for base in alphabet}
                    counts.update(Counter(sequence))
                    known = sum(counts[base] for base in "ACGT")
                    ambiguous = len(sequence) - known
                    gc_percent = ((counts["G"] + counts["C"]) / known * 100) if known else None
                    complement_map = str.maketrans(alphabet, "TGCAYRSWMKVHDBN")
                    complement = sequence.translate(complement_map)
                    expected_counts = counts
                    actual_counts = payload.get("base_counts")
                    if (not isinstance(actual_counts, dict)
                            or set(actual_counts) != set(alphabet)
                            or any(type(actual_counts.get(base)) is not int for base in alphabet)
                            or actual_counts != expected_counts
                            or payload.get("length_bases") != len(sequence)
                            or type(payload.get("length_bases")) is not int
                            or type(payload.get("known_bases")) is not int
                            or payload.get("known_bases") != known
                            or type(payload.get("ambiguous_bases")) is not int
                            or payload.get("ambiguous_bases") != ambiguous
                            or payload.get("complement") != complement
                            or payload.get("reverse_complement") != complement[::-1]
                            or payload.get("rna_transcript") != sequence.replace("T", "U")):
                        return self._blocked("DNA sequence output does not match independent recomputation.")
                    actual_gc = payload.get("gc_percent_of_known_bases")
                    if gc_percent is None:
                        if actual_gc is not None:
                            return self._blocked("GC percentage must be null when no canonical bases are present.")
                    elif (isinstance(actual_gc, bool) or not isinstance(actual_gc, (int, float))
                            or not math.isfinite(float(actual_gc))
                            or not math.isclose(float(actual_gc), round(gc_percent, 6), rel_tol=1e-9, abs_tol=1e-9)):
                        return self._blocked("GC percentage does not match independent recomputation.")
                    checks.append("dna_sequence_analysis_recomputed")
                    domain_checked = True
                elif capability == "linear_kinematics":
                    from fractions import Fraction
                    raw = tuple(input_payload[k] for k in
                                ("initial_velocity_m_s", "acceleration_m_s2", "time_s"))
                    if any(isinstance(value, bool) or not isinstance(value, (int, float))
                           or not math.isfinite(float(value)) for value in raw):
                        return self._blocked("Kinematics inputs must be finite numeric values.")
                    u, a, t = (float(value) for value in raw)
                    if t < 0:
                        return self._blocked("Kinematics time cannot be negative.")
                    exact_u, exact_a, exact_t = (
                        Fraction.from_float(value) for value in (u, a, t)
                    )
                    final_velocity = float(exact_u + exact_a * exact_t)
                    displacement = float(exact_u * exact_t + exact_a * exact_t * exact_t / 2)
                    if not math.isfinite(final_velocity) or not math.isfinite(displacement):
                        return self._blocked("Kinematics recomputation is outside the finite numeric range.")
                    expected = {"final_velocity_m_s": final_velocity, "displacement_m": displacement}
                    if t and "average_velocity_m_s" in payload:
                        average = displacement / t
                        if not math.isfinite(average):
                            return self._blocked("Kinematics average velocity is outside the finite numeric range.")
                        expected["average_velocity_m_s"] = average
                    elif not t and "average_velocity_m_s" in payload and payload["average_velocity_m_s"] is not None:
                        return self._blocked("Average velocity must be null when elapsed time is zero.")
                    if not all(close(k, v) for k, v in expected.items()):
                        return self._blocked("Kinematics output does not match independent recomputation.")
                    checks.append("kinematics_recomputed")
                    domain_checked = True
                elif capability == "projectile_motion":
                    raw = (
                        input_payload["speed_m_s"], input_payload["angle_deg"],
                        input_payload.get("gravity_m_s2", 9.80665),
                        input_payload.get("initial_height_m", 0.0),
                    )
                    if any(isinstance(value, bool) or not isinstance(value, (int, float))
                           or not math.isfinite(float(value)) for value in raw):
                        return self._blocked("Projectile inputs must be finite numeric values.")
                    speed, angle, gravity, height = (float(value) for value in raw)
                    if speed < 0 or not 0 <= angle <= 90 or gravity <= 0 or height < 0:
                        return self._blocked("Projectile inputs violate the supported physical domain.")
                    theta = math.radians(angle)
                    vx, vy = speed * math.cos(theta), speed * math.sin(theta)
                    vertical_time = vy / gravity
                    height_time = math.sqrt(2.0) * math.sqrt(height) / math.sqrt(gravity) if height else 0.0
                    flight = vertical_time + math.hypot(vertical_time, height_time)
                    height_root = vy / (math.sqrt(2.0) * math.sqrt(gravity))
                    expected = {
                        "horizontal_velocity_m_s": vx, "vertical_velocity_m_s": vy,
                        "flight_time_s": flight,
                        "horizontal_range_m": _finite_product(vx, flight),
                        "maximum_height_m": height + _finite_product(height_root, height_root),
                        "gravity_m_s2": gravity,
                    }
                    if not all(math.isfinite(value) for value in expected.values()):
                        return self._blocked("Projectile recomputation is outside the finite numeric range.")
                    if not all(close(k, v) for k, v in expected.items()):
                        return self._blocked("Projectile output does not match independent recomputation.")
                    checks.append("projectile_motion_recomputed")
                    domain_checked = True
                elif capability == "work_and_energy":
                    raw = (
                        input_payload["force_n"], input_payload["displacement_m"],
                        input_payload.get("angle_deg", 0.0), input_payload["mass_kg"],
                        input_payload["speed_m_s"],
                    )
                    if any(isinstance(value, bool) or not isinstance(value, (int, float))
                           or not math.isfinite(float(value)) for value in raw):
                        return self._blocked("Work-and-energy inputs must be finite numeric values.")
                    force, distance, angle, mass, speed = (float(value) for value in raw)
                    if distance < 0 or mass <= 0 or speed < 0:
                        return self._blocked("Work-and-energy inputs violate the supported physical domain.")
                    expected_work = _finite_product(force, distance, math.cos(math.radians(angle)))
                    expected_kinetic = _finite_product(0.5, mass, speed, speed)
                    if not math.isfinite(expected_work) or not math.isfinite(expected_kinetic):
                        return self._blocked("Work-and-energy recomputation is outside the finite numeric range.")
                    if (not close("work_j", expected_work)
                            or not close("kinetic_energy_j", expected_kinetic)
                            or not close("work_angle_deg", angle)):
                        return self._blocked("Work-and-energy output does not match independent recomputation.")
                    checks.append("work_and_energy_recomputed")
                    domain_checked = True
                elif capability == "market_equilibrium":
                    a, b, c, d = (float(input_payload[k]) for k in
                        ("demand_intercept", "demand_slope", "supply_intercept", "supply_slope"))
                    price = (a-c)/(b+d)
                    quantity = a-b*price
                    if not math.isfinite(price) or not math.isfinite(quantity):
                        return self._blocked("Market equilibrium inputs produce non-finite results.")
                    if (not close("equilibrium_price", price)
                            or not close("equilibrium_quantity", quantity)):
                        return self._blocked("Market equilibrium does not match independent recomputation.")
                    # Older callers may return only equilibrium price/quantity.
                    # Verify every extended field whenever the engine supplies it.
                    for field in ("demand_at_equilibrium", "supply_at_equilibrium"):
                        if field in payload and not close(field, quantity):
                            return self._blocked("Market equilibrium quantity fields do not match recomputation.")
                    choke_price = a / b
                    consumer_surplus = 0.5 * (choke_price - price) * quantity
                    for field, expected in (
                            ("demand_choke_price", choke_price),
                            ("consumer_surplus", consumer_surplus)):
                        if field in payload and not close(field, expected):
                            return self._blocked("Demand-side surplus does not match independent recomputation.")
                    if d > 0:
                        supply_intercept = -c / d
                        producer_surplus = 0.5 * (price - supply_intercept) * quantity
                        for field, expected in (
                                ("supply_intercept_price", supply_intercept),
                                ("producer_surplus", producer_surplus)):
                            if field in payload and not close(field, expected):
                                return self._blocked("Supply-side surplus does not match independent recomputation.")
                    elif (payload.get("supply_intercept_price") is not None
                            or payload.get("producer_surplus") is not None):
                        return self._blocked("A horizontal supply curve must not report a finite supply-intercept surplus.")
                    checks.append("market_equilibrium_recomputed")
                    domain_checked = True
                elif capability == "price_elasticity":
                    q1, q2, p1, p2 = (float(input_payload[k]) for k in
                        ("quantity_initial", "quantity_final", "price_initial", "price_final"))
                    q_mid = q1 / 2 + q2 / 2
                    p_mid = p1 / 2 + p2 / 2
                    elasticity = ((q2-q1)/q_mid)/((p2-p1)/p_mid)
                    if not close("arc_price_elasticity", elasticity):
                        return self._blocked("Elasticity does not match independent recomputation.")
                    classification = (
                        "elastic" if abs(elasticity) > 1
                        else "inelastic" if abs(elasticity) < 1
                        else "unit_elastic"
                    )
                    if payload.get("classification") != classification:
                        return self._blocked("Price-elasticity classification does not match its coefficient.")
                    checks.append("price_elasticity_and_classification_recomputed")
                    domain_checked = True
                elif capability == "ohms_law":
                    raw = {key: input_payload.get(key)
                           for key in ("voltage_v", "current_a", "resistance_ohm")}
                    known = {key: value for key, value in raw.items() if value is not None}
                    if (len(known) != 2 or any(
                            isinstance(value, bool) or not isinstance(value, (int, float))
                            or not math.isfinite(float(value))
                            for value in known.values())):
                        return self._blocked("Ohm's-law inputs are malformed.")
                    values = {key: float(value) for key, value in known.items()}
                    if values.get("resistance_ohm", 1.0) <= 0:
                        return self._blocked("Ohm's-law resistance must be positive.")
                    if "voltage_v" not in values:
                        values["voltage_v"] = values["current_a"] * values["resistance_ohm"]
                    elif "current_a" not in values:
                        values["current_a"] = values["voltage_v"] / values["resistance_ohm"]
                    else:
                        if values["current_a"] == 0:
                            return self._blocked("Ohm's-law current cannot be zero when solving resistance.")
                        values["resistance_ohm"] = values["voltage_v"] / values["current_a"]
                        if values["resistance_ohm"] <= 0:
                            return self._blocked("Derived resistance must be positive.")
                    if (not all(math.isfinite(value) for value in values.values())
                            or not all(close(key, value) for key, value in values.items())):
                        return self._blocked("Ohm's-law output does not match independent recomputation.")
                    checks.append("ohms_law_recomputed")
                    domain_checked = True
                elif capability == "great_circle_distance":
                    lat1, lon1, lat2, lon2 = (math.radians(float(input_payload[k])) for k in
                        ("lat1", "lon1", "lat2", "lon2"))
                    sin_lat1, sin_lat2 = math.sin(lat1), math.sin(lat2)
                    cos_lat1, cos_lat2 = math.cos(lat1), math.cos(lat2)
                    sin_dlon, cos_dlon = math.sin(lon2 - lon1), math.cos(lon2 - lon1)
                    cross_x = -sin_lat1 * cos_lat2 * sin_dlon
                    cross_y = sin_lat1 * cos_lat2 * cos_dlon - cos_lat1 * sin_lat2
                    cross_z = cos_lat1 * cos_lat2 * sin_dlon
                    cross_norm = math.hypot(cross_x, cross_y, cross_z)
                    dot = sin_lat1 * sin_lat2 + cos_lat1 * cos_lat2 * cos_dlon
                    central = math.atan2(cross_norm, dot)
                    distance_m = 6371008.8 * central
                    if not close("great_circle_distance_m", distance_m):
                        return self._blocked("Geographic distance does not match independent recomputation.")
                    expected_bearing = None
                    if 1e-12 < central < math.pi - 1e-12:
                        expected_bearing = (math.degrees(math.atan2(
                            sin_dlon * cos_lat2,
                            cos_lat1 * sin_lat2 - sin_lat1 * cos_lat2 * cos_dlon,
                        )) + 360) % 360
                    actual_bearing = payload.get("initial_bearing_deg")
                    if expected_bearing is None:
                        if actual_bearing is not None:
                            return self._blocked("Geographic bearing must be undefined at coincident or antipodal points.")
                    elif not close("initial_bearing_deg", expected_bearing):
                        return self._blocked("Geographic bearing does not match independent recomputation.")
                    checks.append("great_circle_distance_and_bearing_recomputed")
                    domain_checked = True
                elif capability == "frequency_table":
                    from collections import Counter
                    values = input_payload.get("values")
                    if (not isinstance(values, (list, tuple)) or not values
                            or any(isinstance(value, bool) or not isinstance(value, (int, float))
                                   or not math.isfinite(float(value)) for value in values)):
                        return self._blocked("Frequency-table inputs are malformed.")
                    counts = Counter(float(value) for value in values)
                    table = payload.get("table")
                    if (type(payload.get("total")) is not int or payload.get("total") != len(values)
                            or not isinstance(table, list) or len(table) != len(counts)):
                        return self._blocked("Frequency table totals or row count do not match the supplied data.")
                    for row, value in zip(table, sorted(counts)):
                        if (not isinstance(row, dict)
                                or not close_frequency_value(row.get("value"), value)
                                or type(row.get("frequency")) is not int
                                or row.get("frequency") != counts[value]
                                or not close_frequency_value(row.get("relative_frequency"), counts[value] / len(values))):
                            return self._blocked("Frequency-table rows do not match independent counts.")
                    checks.append("frequency_table_recomputed")
                    domain_checked = True
                elif capability == "pearson_correlation":
                    from statistics import correlation
                    x_values, y_values = input_payload.get("x"), input_payload.get("y")
                    if (not isinstance(x_values, (list, tuple))
                            or not isinstance(y_values, (list, tuple))
                            or len(x_values) != len(y_values) or len(x_values) < 2
                            or any(isinstance(value, bool) or not isinstance(value, (int, float))
                                   or not math.isfinite(float(value))
                                   for value in (*x_values, *y_values))):
                        return self._blocked("Correlation inputs are malformed.")
                    expected_r = correlation(
                        [float(value) for value in x_values],
                        [float(value) for value in y_values],
                    )
                    if (type(payload.get("n")) is not int or payload.get("n") != len(x_values)
                            or not close("pearson_r", expected_r)):
                        return self._blocked("Pearson correlation does not match independent recomputation.")
                    checks.append("pearson_correlation_recomputed")
                    domain_checked = True
                elif capability == "base_conversion":
                    value = int(str(input_payload["value"]), int(input_payload["source_base"]))
                    target = int(input_payload["target_base"])
                    alphabet = "0123456789ABCDEF"
                    number, digits = value, "0"
                    if number:
                        out = []
                        while number:
                            number, remainder = divmod(number, target)
                            out.append(alphabet[remainder])
                        digits = "".join(reversed(out))
                    if payload.get("decimal") != value or payload.get("result") != digits:
                        return self._blocked("Number-base conversion does not match independent recomputation.")
                    checks.append("base_conversion_recomputed")
                    domain_checked = True
            except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
                return self._blocked("Independent verification could not safely evaluate the supplied inputs.")

        if domain_checked:
            pass
        elif capability == "safe_arithmetic":
            from src.engines.safe_math_executor import SafeMathExecutor
            expression, value = payload.get("expression"), payload.get("value")
            if not isinstance(expression, str) or isinstance(value, bool) or not isinstance(value, (int, float)):
                return self._blocked("Arithmetic output fields are malformed.")
            if not math.isfinite(float(value)):
                return self._blocked("Arithmetic result is not finite.")
            recomputed = SafeMathExecutor().evaluate(expression)
            if not recomputed.get("ok") or not math.isclose(float(recomputed["value"]), float(value), rel_tol=1e-12, abs_tol=1e-12):
                return self._blocked("Arithmetic result did not match independent recomputation.")
            checks.append("arithmetic_recomputed")
            domain_checked = True
        elif capability == "symbolic_math":
            solutions = payload.get("solutions")
            if payload.get("status") != "solved" or not isinstance(solutions, list) or not isinstance(payload.get("equation"), str):
                return self._blocked("Symbolic solver output is malformed.")
            for solution in solutions:
                if not isinstance(solution, dict) or not isinstance(solution.get("exact"), str) or not isinstance(solution.get("decimal"), str):
                    return self._blocked("Symbolic solution entry is malformed.")
                try:
                    if not math.isfinite(float(solution["decimal"])):
                        raise ValueError
                except (TypeError, ValueError, OverflowError):
                    return self._blocked("Symbolic solution decimal is invalid.")
            if not isinstance(payload.get("verification"), str) or not payload["verification"].strip():
                return self._blocked("Symbolic substitution-check record is missing.")
            checks.append("solver_substitution_check_record_present")
            domain_checked = True
        elif capability == "graph_engine":
            steps = payload.get("steps")
            if not isinstance(steps, list) or not steps or not all(_valid_step(item) for item in steps):
                return self._blocked("Graph lesson structure or plotted data is invalid.")
            checks.append("lesson_and_plot_structure_valid")
        else:
            if capability not in _SUBJECT_ENGINE_CAPABILITIES:
                return self._blocked("No validation contract exists for this capability.")
            if not _safe_structure(payload):
                return self._blocked("Subject-engine output contains an invalid or non-finite structure.")
            checks.append("bounded_output_structure_and_finite_numeric_values")
        if domain_checked:
            return {"ok": True, "status": "ready_with_checks", "release_decision": "ready_with_checks",
                    "display_allowed": True, "checks": checks, "independent_truth_verification": False,
                    "warning": "Checks validate bounded computation/output structure only; they do not prove general factual truth."}
        return {"ok": True, "status": "needs_review", "release_decision": "needs_review",
                "display_allowed": True, "checks": checks, "independent_truth_verification": False,
                "warning": "Output structure passed, but domain correctness has not been independently verified."}

    @staticmethod
    def _blocked(message: str) -> dict[str, Any]:
        return {"ok": False, "status": "blocked_invalid_output", "release_decision": "blocked_invalid_output",
                "display_allowed": False, "checks": [], "error": message,
                "independent_truth_verification": False}
