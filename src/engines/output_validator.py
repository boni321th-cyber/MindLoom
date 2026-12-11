"""Conservative validation of executable engine outputs before UI release.

Structural validation is not a proof of scientific or factual correctness. Only
bounded arithmetic is independently recomputed here; other domain outputs are
marked for review unless a dedicated deterministic check is available.
"""
from __future__ import annotations
import math
from typing import Any


def _valid_step(step: Any) -> bool:
    if not isinstance(step, dict) or not isinstance(step.get("say"), str) or not step["say"].strip():
        return False
    if "text" in step and not isinstance(step.get("text"), str):
        return False
    graph = step.get("graph")
    if graph is not None:
        if not isinstance(graph, dict):
            return False
        xs, ys = graph.get("xs"), graph.get("ys")
        if xs is not None or ys is not None:
            if not isinstance(xs, list) or not isinstance(ys, list) or len(xs) != len(ys):
                return False
            try:
                if not all(math.isfinite(float(v)) for v in xs + ys):
                    return False
            except (TypeError, ValueError, OverflowError):
                return False
    return True


class EngineOutputValidator:
    """Validates output shape and performs narrowly-scoped deterministic checks."""
    def validate(self, capability: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict) or payload.get("ok") is not True:
            return self._blocked("Engine output must be a successful object.")
        checks = []
        domain_checked = False
        if capability == "safe_arithmetic":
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
        elif capability in {"statistics_engine", "economics_engine", "ict_engine"}:
            result = payload.get("result")
            steps = payload.get("steps")
            if not isinstance(result, dict) or not result or not isinstance(steps, list) or not steps or not all(isinstance(step, str) and step.strip() for step in steps):
                return self._blocked("Subject-engine result or reasoning steps are malformed.")
            numeric_values = [value for value in result.values() if isinstance(value, (int, float)) and not isinstance(value, bool)]
            if any(not math.isfinite(float(value)) for value in numeric_values):
                return self._blocked("Subject-engine result contains a non-finite numeric value.")
            if capability == "statistics_engine":
                if payload.get("operation") == "descriptive_statistics":
                    import statistics
                    observations = result.get("observations")
                    required = {"count", "sum", "mean", "median", "modes", "range", "minimum", "maximum", "population_variance", "population_standard_deviation"}
                    if not required.issubset(result) or not isinstance(observations, list) or not observations or len(observations) > 500:
                        return self._blocked("Descriptive-statistics result is incomplete.")
                    try:
                        values = [float(value) for value in observations]
                        if not all(math.isfinite(value) for value in values):
                            return self._blocked("Statistics observations must be finite.")
                        expected = {
                            "count": len(values), "sum": math.fsum(values),
                            "mean": statistics.fmean(values), "median": statistics.median(values),
                            "range": max(values) - min(values), "minimum": min(values), "maximum": max(values),
                            "population_variance": statistics.pvariance(values),
                            "population_standard_deviation": statistics.pstdev(values),
                        }
                        for key, value in expected.items():
                            if not math.isclose(float(result[key]), float(value), rel_tol=1e-10, abs_tol=1e-10):
                                return self._blocked("Statistics result failed independent recomputation: " + key)
                        expected_modes = statistics.multimode(values) if max(values.count(v) for v in set(values)) > 1 else []
                        if sorted(result.get("modes", [])) != sorted(expected_modes):
                            return self._blocked("Statistics mode failed independent recomputation.")
                        if len(values) >= 2:
                            for key, value in (("sample_variance", statistics.variance(values)),
                                               ("sample_standard_deviation", statistics.stdev(values))):
                                if key not in result or not math.isclose(float(result[key]), value, rel_tol=1e-10, abs_tol=1e-10):
                                    return self._blocked("Statistics sample measure failed independent recomputation: " + key)
                    except (TypeError, ValueError, OverflowError, statistics.StatisticsError):
                        return self._blocked("Statistics observations or result fields are malformed.")
                elif payload.get("operation") == "classical_probability":
                    required = {"favourable_outcomes", "total_outcomes", "probability", "percentage"}
                    if not required.issubset(result):
                        return self._blocked("Probability result is incomplete.")
                    favourable, total = result["favourable_outcomes"], result["total_outcomes"]
                    if total <= 0 or favourable < 0 or favourable > total:
                        return self._blocked("Probability counts are invalid.")
                    expected = favourable / total
                    if not math.isclose(float(result["probability"]), expected, rel_tol=1e-12, abs_tol=1e-12) or not math.isclose(float(result["percentage"]), expected * 100, rel_tol=1e-12, abs_tol=1e-12):
                        return self._blocked("Probability failed independent recomputation.")
                else:
                    return self._blocked("Unknown statistics operation.")
            elif capability == "economics_engine":
                if payload.get("operation") == "break_even_analysis":
                    try:
                        fixed, price, variable = (float(result[key]) for key in ("fixed_cost", "selling_price_per_unit", "variable_cost_per_unit"))
                        contribution = price - variable
                        if fixed < 0 or contribution <= 0:
                            return self._blocked("Break-even inputs are invalid.")
                        exact = fixed / contribution
                        if not math.isclose(float(result["contribution_per_unit"]), contribution, rel_tol=1e-12, abs_tol=1e-12) or not math.isclose(float(result["break_even_units_exact"]), exact, rel_tol=1e-12, abs_tol=1e-12) or result["break_even_units_to_cover_cost"] != math.ceil(exact):
                            return self._blocked("Break-even result failed independent recomputation.")
                    except (KeyError, TypeError, ValueError, OverflowError):
                        return self._blocked("Break-even result is malformed.")
                elif payload.get("operation") == "price_elasticity_midpoint":
                    try:
                        p1, p2, q1, q2 = (float(result[key]) for key in ("price_initial", "price_final", "quantity_initial", "quantity_final"))
                        expected = ((q2-q1)/((q1+q2)/2)) / ((p2-p1)/((p1+p2)/2))
                        if min(p1, p2, q1, q2) <= 0 or not math.isclose(float(result["elasticity"]), expected, rel_tol=1e-10, abs_tol=1e-10):
                            return self._blocked("Price elasticity failed independent recomputation.")
                    except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
                        return self._blocked("Price-elasticity result is malformed.")
                else:
                    return self._blocked("Unknown economics operation.")
            elif payload.get("operation") == "number_base_conversion":
                try:
                    source_base, target_base = int(result["source_base"]), int(result["target_base"])
                    number = int(result["input"], source_base)
                    expected = {2: format(number, "b"), 8: format(number, "o"),
                                10: str(number), 16: format(number, "X")}[target_base]
                    if int(result["decimal_value"]) != number or result["converted"].upper() != expected.upper():
                        return self._blocked("ICT base conversion failed independent recomputation.")
                except (KeyError, TypeError, ValueError, OverflowError):
                    return self._blocked("ICT conversion result is malformed.")
            else:
                return self._blocked("Unknown ICT operation.")
            checks.append("domain_output_contract_checked")
            domain_checked = True
        elif capability == "biology_engine":
            result = payload.get("result")
            operation = payload.get("operation")
            if not isinstance(result, dict):
                return self._blocked("Biology output is malformed.")
            if operation == "hardy_weinberg":
                try:
                    p, q = float(result["p"]), float(result["q"])
                    frequencies = result["genotype_frequencies"]
                    expected = {"p2_homozygous_dominant": p*p, "2pq_heterozygous_carrier": 2*p*q,
                                "q2_homozygous_recessive": q*q}
                    if not (0 <= p <= 1 and 0 <= q <= 1 and math.isclose(p+q, 1, abs_tol=1e-12)):
                        return self._blocked("Hardy-Weinberg allele frequencies are invalid.")
                    if not isinstance(frequencies, dict) or set(frequencies) != set(expected):
                        return self._blocked("Hardy-Weinberg genotype frequencies are malformed.")
                    if any(not math.isclose(float(frequencies[k]), v, rel_tol=1e-12, abs_tol=1e-12) for k, v in expected.items()):
                        return self._blocked("Hardy-Weinberg genotype frequencies failed recomputation.")
                    if not math.isclose(float(result["carrier_frequency"]), expected["2pq_heterozygous_carrier"], rel_tol=1e-12, abs_tol=1e-12):
                        return self._blocked("Hardy-Weinberg carrier frequency is invalid.")
                    if not math.isclose(float(result["recessive_phenotype_frequency"]), q*q, rel_tol=1e-12, abs_tol=1e-12):
                        return self._blocked("Hardy-Weinberg recessive frequency is invalid.")
                    if not math.isclose(sum(expected.values()), 1, rel_tol=1e-12, abs_tol=1e-12):
                        return self._blocked("Hardy-Weinberg genotype frequencies do not sum to one.")
                    assumptions = result.get("assumptions")
                    if not isinstance(assumptions, list) or "Hardy-Weinberg equilibrium" not in assumptions:
                        return self._blocked("Hardy-Weinberg assumptions are missing.")
                except (KeyError, TypeError, ValueError, OverflowError):
                    return self._blocked("Hardy-Weinberg result is malformed.")
                checks.append("hardy_weinberg_frequencies_recomputed")
                domain_checked = True
            elif operation == "michaelis_menten":
                try:
                    vmax, km, substrate = (float(result[k]) for k in ("vmax", "km", "substrate_concentration"))
                    rate = vmax * substrate / (km + substrate)
                    if vmax <= 0 or km <= 0 or substrate < 0:
                        return self._blocked("Michaelis-Menten inputs are invalid.")
                    if not math.isclose(float(result["initial_rate"]), rate, rel_tol=1e-12, abs_tol=1e-12):
                        return self._blocked("Michaelis-Menten rate failed independent recomputation.")
                    if not math.isclose(float(result["fraction_of_vmax"]), rate/vmax, rel_tol=1e-12, abs_tol=1e-12):
                        return self._blocked("Michaelis-Menten normalized rate is invalid.")
                    if result.get("model") != "v = Vmax[S] / (Km + [S])":
                        return self._blocked("Michaelis-Menten model metadata is invalid.")
                except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
                    return self._blocked("Michaelis-Menten result is malformed.")
                checks.append("michaelis_menten_rate_recomputed")
                domain_checked = True
            elif operation == "genetic_cross":
                parents = result.get("parental_genotypes")
                if not isinstance(parents, list) or len(parents) != 2 or any(not isinstance(x, str) for x in parents):
                    return self._blocked("Biology parental genotypes are malformed.")
                first, second = parents
                if len(first) not in (2, 4) or len(first) != len(second):
                    return self._blocked("Biology cross supports one or two matching loci.")
                locus_count = len(first) // 2
                for genotype in (first, second):
                    for i in range(0, len(genotype), 2):
                        if genotype[i].casefold() != genotype[i+1].casefold():
                            return self._blocked("Biology genotype contains incompatible alleles.")
                for i in range(0, len(first), 2):
                    if first[i].casefold() != second[i].casefold():
                        return self._blocked("Biology parental loci do not match.")
                import itertools
                def gametes(genotype):
                    return ["".join(items) for items in itertools.product(*[list(genotype[i:i+2]) for i in range(0, len(genotype), 2)])]
                def canonical(pair):
                    return "".join(sorted(pair, key=str.islower))
                ga, gb = gametes(first), gametes(second)
                expected = []
                for a in ga:
                    for b in gb:
                        expected.append("".join(canonical(a[i] + b[i]) for i in range(locus_count)))
                from collections import Counter
                counts = dict(sorted(Counter(expected).items()))
                total = len(expected)
                if result.get("offspring") != expected or result.get("genotype_counts") != counts:
                    return self._blocked("Biology offspring/genotype counts failed recomputation.")
                probs = result.get("genotype_probabilities")
                if not isinstance(probs, dict) or set(probs) != set(counts):
                    return self._blocked("Biology genotype probabilities are invalid.")
                try:
                    if any(not math.isclose(float(probs[k]), v/total, rel_tol=1e-12, abs_tol=1e-12) for k, v in counts.items()):
                        return self._blocked("Biology genotype probabilities are invalid.")
                except (TypeError, ValueError, OverflowError):
                    return self._blocked("Biology genotype probabilities are malformed.")
                phenotype_counts = Counter()
                for genotype, count in Counter(expected).items():
                    phenotype = "".join("dominant" if any(ch.isupper() for ch in genotype[i:i+2]) else "recessive"
                                        for i in range(0, len(genotype), 2))
                    phenotype_counts[phenotype] += count
                if result.get("phenotype_counts_under_complete_dominance") != dict(sorted(phenotype_counts.items())):
                    return self._blocked("Biology phenotype grouping failed recomputation.")
                assumption = result.get("assumption")
                if not isinstance(assumption, str) or "complete dominance" not in assumption.lower():
                    return self._blocked("Biology inheritance assumptions are missing.")
                if locus_count == 2 and "independent assortment" not in assumption.lower():
                    return self._blocked("Dihybrid independent-assortment assumption is missing.")
                if result.get("outcome_count") != total or result.get("cross_type") != ("monohybrid" if locus_count == 1 else "dihybrid"):
                    return self._blocked("Biology cross metadata is inconsistent.")
                checks.append("genetic_cross_outcomes_recomputed")
                domain_checked = True
            elif operation == "cell_geometry":
                try:
                    radius = float(result["radius_m"])
                    area, volume = 4*math.pi*radius**2, (4/3)*math.pi*radius**3
                    if radius <= 0 or not all(math.isfinite(v) for v in (radius, area, volume)):
                        return self._blocked("Cell geometry radius is invalid.")
                    for key, expected in (("surface_area_m2", area), ("volume_m3", volume),
                                          ("surface_area_to_volume_per_m", area/volume)):
                        if not math.isclose(float(result[key]), expected, rel_tol=1e-12, abs_tol=1e-24):
                            return self._blocked("Cell geometry failed independent recomputation: " + key)
                    if result.get("geometry") != "sphere" or "Ideal spherical cell" not in result.get("assumption", ""):
                        return self._blocked("Cell geometry model assumptions are missing.")
                except (KeyError, TypeError, ValueError, OverflowError):
                    return self._blocked("Cell geometry output is malformed.")
                checks.append("cell_surface_area_volume_recomputed")
                domain_checked = True
            elif operation == "membrane_diffusion":
                try:
                    D, area, delta_c, thickness = (float(result[k]) for k in
                        ("diffusion_coefficient_m2_s", "area_m2", "concentration_difference_mol_m3", "thickness_m"))
                    expected = D * area * delta_c / thickness
                    if min(D, area, thickness) <= 0 or delta_c < 0 or not all(math.isfinite(v) for v in (D, area, delta_c, thickness, expected)):
                        return self._blocked("Membrane diffusion inputs are invalid.")
                    if not math.isclose(float(result["diffusion_rate_mol_s"]), expected, rel_tol=1e-12, abs_tol=1e-30):
                        return self._blocked("Fick diffusion rate failed independent recomputation.")
                    if result.get("model") != "rate = D × A × ΔC / thickness" or "Steady-state" not in result.get("assumption", ""):
                        return self._blocked("Fick diffusion model assumptions are missing.")
                except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
                    return self._blocked("Membrane diffusion output is malformed.")
                checks.append("fick_membrane_diffusion_recomputed")
                domain_checked = True
            elif operation == "photosynthesis_stoichiometry":
                try:
                    co2, water = float(result["co2_mol"]), float(result["water_mol"])
                    glucose = min(co2, water) / 6
                    if min(co2, water) < 0 or not all(math.isfinite(v) for v in (co2, water)):
                        return self._blocked("Photosynthesis reactant amounts are invalid.")
                    expected = {"glucose_max_mol": glucose, "oxygen_max_mol": 6*glucose,
                                "co2_consumed_mol": 6*glucose, "water_consumed_mol": 6*glucose}
                    for key, value in expected.items():
                        if not math.isclose(float(result[key]), value, rel_tol=1e-12, abs_tol=1e-12):
                            return self._blocked("Photosynthesis stoichiometry failed recomputation: " + key)
                    if result.get("balanced_equation") != "6 CO2 + 6 H2O + light energy -> C6H12O6 + 6 O2":
                        return self._blocked("Photosynthesis equation metadata is invalid.")
                except (KeyError, TypeError, ValueError, OverflowError):
                    return self._blocked("Photosynthesis result is malformed.")
                checks.append("photosynthesis_stoichiometry_recomputed")
                domain_checked = True
            elif operation == "cellular_respiration":
                try:
                    glucose, oxygen = float(result["glucose_mol"]), float(result["oxygen_mol"])
                    reacted = min(glucose, oxygen/6)
                    if min(glucose, oxygen) < 0 or not all(math.isfinite(v) for v in (glucose, oxygen)):
                        return self._blocked("Respiration reactant amounts are invalid.")
                    expected = {"glucose_fully_oxidized_mol": reacted, "co2_produced_mol": 6*reacted,
                                "water_produced_mol": 6*reacted}
                    for key, value in expected.items():
                        if not math.isclose(float(result[key]), value, rel_tol=1e-12, abs_tol=1e-12):
                            return self._blocked("Respiration stoichiometry failed recomputation: " + key)
                    atp = result["atp_estimate_mol_range"]
                    if not isinstance(atp, list) or len(atp) != 2 or not math.isclose(float(atp[0]),30*reacted,rel_tol=1e-12,abs_tol=1e-12) or not math.isclose(float(atp[1]),32*reacted,rel_tol=1e-12,abs_tol=1e-12):
                        return self._blocked("Respiration ATP range is invalid.")
                except (KeyError, TypeError, ValueError, OverflowError):
                    return self._blocked("Respiration result is malformed.")
                checks.append("respiration_stoichiometry_recomputed")
                domain_checked = True
            elif operation == "osmosis_vant_hoff":
                try:
                    factor, concentration, temperature = (float(result[k]) for k in ("van_t_hoff_factor","concentration_mol_L","temperature_K"))
                    pressure = factor*concentration*1000*8.314462618*temperature
                    if factor <= 0 or concentration < 0 or temperature <= 0 or not all(math.isfinite(v) for v in (factor,concentration,temperature,pressure)):
                        return self._blocked("Osmosis inputs are invalid.")
                    for key, value in (("osmotic_pressure_Pa",pressure),("osmotic_pressure_kPa",pressure/1000),("solute_potential_MPa",-pressure/1e6)):
                        if not math.isclose(float(result[key]),value,rel_tol=1e-12,abs_tol=1e-12):
                            return self._blocked("Osmosis calculation failed recomputation: " + key)
                    if result.get("model") != "Pi = i C R T; Psi_s = -Pi":
                        return self._blocked("Osmosis model metadata is invalid.")
                except (KeyError, TypeError, ValueError, OverflowError):
                    return self._blocked("Osmosis result is malformed.")
                checks.append("osmotic_pressure_recomputed")
                domain_checked = True
            else:
                return self._blocked("Unknown Biology operation.")
            if not isinstance(payload.get("steps"), list) or not payload["steps"] or not all(isinstance(s, str) and s.strip() for s in payload["steps"]):
                return self._blocked("Biology reasoning steps are malformed.")
        elif capability == "geography_engine":
            result = payload.get("result")
            if not isinstance(result, dict) or payload.get("operation") != "coordinate_distance":
                return self._blocked("Geography coordinate output is malformed.")
            coords = result.get("coordinates")
            if not isinstance(coords, list) or len(coords) != 2 or any(not isinstance(pair, list) or len(pair) != 2 for pair in coords):
                return self._blocked("Geography coordinate pairs are malformed.")
            try:
                (lat1, lon1), (lat2, lon2) = [[float(v) for v in pair] for pair in coords]
                if not (-90 <= lat1 <= 90 and -90 <= lat2 <= 90 and -180 <= lon1 <= 180 and -180 <= lon2 <= 180):
                    return self._blocked("Geography coordinates are outside valid ranges.")
                radius = 6371.0088
                p1, p2 = math.radians(lat1), math.radians(lat2)
                dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
                a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
                angle = 2 * math.atan2(math.sqrt(max(0.0, min(1.0, a))), math.sqrt(1-max(0.0, min(1.0, a))))
                distance = radius * angle
                y = math.sin(dl) * math.cos(p2)
                x = math.cos(p1)*math.sin(p2) - math.sin(p1)*math.cos(p2)*math.cos(dl)
                bearing = (math.degrees(math.atan2(y, x)) + 360) % 360 if distance > 1e-12 else None
                if not math.isclose(float(result.get("great_circle_distance_km")), distance, rel_tol=1e-10, abs_tol=1e-8):
                    return self._blocked("Geography distance failed independent recomputation.")
                actual_bearing = result.get("initial_bearing_degrees")
                if (bearing is None and actual_bearing is not None) or (bearing is not None and (actual_bearing is None or not math.isclose(float(actual_bearing), bearing, rel_tol=1e-10, abs_tol=1e-8))):
                    return self._blocked("Geography bearing failed independent recomputation.")
                if not math.isclose(float(result.get("earth_mean_radius_km")), radius, rel_tol=0, abs_tol=1e-12):
                    return self._blocked("Geography Earth-radius constant is invalid.")
            except (TypeError, ValueError, OverflowError):
                return self._blocked("Geography result contains invalid numeric values.")
            if not isinstance(payload.get("steps"), list) or not payload["steps"] or not all(isinstance(s, str) and s.strip() for s in payload["steps"]):
                return self._blocked("Geography reasoning steps are malformed.")
            checks.append("haversine_distance_and_bearing_recomputed")
            domain_checked = True
        elif capability == "graph_engine":
            steps = payload.get("steps")
            if not isinstance(steps, list) or not steps or not all(_valid_step(item) for item in steps):
                return self._blocked("Graph lesson structure or plotted data is invalid.")
            checks.append("lesson_and_plot_structure_valid")
        elif capability in {"chemical_equation_balancer", "physics_projectile_engine"}:
            lesson = payload.get("lesson")
            steps = lesson.get("steps") if isinstance(lesson, dict) else None
            if not isinstance(steps, list) or not steps or not all(_valid_step(item) for item in steps):
                return self._blocked("Lesson output structure is invalid.")
            checks.append("lesson_step_structure_valid")
            if capability == "chemical_equation_balancer":
                checks.append("atom_conservation_not_recomputed_from_output")
            else:
                checks.append("formula_simulation_consistency_not_recomputed_from_output")
        else:
            return self._blocked("No validation contract exists for this capability.")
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
