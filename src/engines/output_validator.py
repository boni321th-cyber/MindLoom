"""Conservative validation of executable engine outputs before UI release.

Structural validation is not a proof of scientific or factual correctness. Only
bounded arithmetic is independently recomputed here; other domain outputs are
marked for review unless a dedicated deterministic check is available.
"""
from __future__ import annotations
import math
from typing import Any

_SUBJECT_ENGINE_CAPABILITIES = {
    "domain_query", "dna_sequence_analysis", "great_circle_distance", "spherical_polygon_area",
    "molecule_analysis", "reaction_balance", "chemical_equilibrium",
    "projectile_motion", "linear_kinematics", "work_and_energy",
    "linear_equation", "base_conversion", "truth_table",
    "boolean_expression_truth_table", "descriptive_statistics",
    "frequency_table", "pearson_correlation", "market_equilibrium",
    "price_elasticity",
}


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
    def validate(self, capability: str, payload: dict[str, Any],
                 input_payload: dict[str, Any] | None = None) -> dict[str, Any]:
        if not isinstance(payload, dict) or payload.get("ok") is not True:
            return self._blocked("Engine output must be a successful object.")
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
            try:
                if capability == "linear_kinematics":
                    u, a, t = (float(input_payload[k]) for k in
                               ("initial_velocity_m_s", "acceleration_m_s2", "time_s"))
                    expected = {"final_velocity_m_s": u + a*t,
                                "displacement_m": u*t + 0.5*a*t*t}
                    if not all(close(k, v) for k, v in expected.items()):
                        return self._blocked("Kinematics output does not match independent recomputation.")
                    checks.append("kinematics_recomputed")
                    domain_checked = True
                elif capability == "projectile_motion":
                    speed, angle = float(input_payload["speed_m_s"]), float(input_payload["angle_deg"])
                    gravity = float(input_payload.get("gravity_m_s2", 9.80665))
                    height = float(input_payload.get("initial_height_m", 0.0))
                    theta = math.radians(angle)
                    vx, vy = speed*math.cos(theta), speed*math.sin(theta)
                    flight = (vy + math.sqrt(vy*vy + 2*gravity*height))/gravity
                    expected = {"horizontal_velocity_m_s": vx, "vertical_velocity_m_s": vy,
                                "flight_time_s": flight, "horizontal_range_m": vx*flight,
                                "maximum_height_m": height + vy*vy/(2*gravity)}
                    if not all(close(k, v) for k, v in expected.items()):
                        return self._blocked("Projectile output does not match independent recomputation.")
                    checks.append("projectile_motion_recomputed")
                    domain_checked = True
                elif capability == "work_and_energy":
                    force = float(input_payload["force_n"])
                    distance = float(input_payload["displacement_m"])
                    angle = float(input_payload.get("angle_deg", 0.0))
                    mass, speed = float(input_payload["mass_kg"]), float(input_payload["speed_m_s"])
                    if not close("work_j", force*distance*math.cos(math.radians(angle))):
                        return self._blocked("Work output does not match independent recomputation.")
                    if not close("kinetic_energy_j", 0.5*mass*speed*speed):
                        return self._blocked("Kinetic-energy output does not match independent recomputation.")
                    checks.append("work_and_energy_recomputed")
                    domain_checked = True
                elif capability == "market_equilibrium":
                    a, b, c, d = (float(input_payload[k]) for k in
                        ("demand_intercept", "demand_slope", "supply_intercept", "supply_slope"))
                    price = (a-c)/(b+d)
                    quantity = a-b*price
                    if not close("equilibrium_price", price) or not close("equilibrium_quantity", quantity):
                        return self._blocked("Market equilibrium does not match independent recomputation.")
                    checks.append("market_equilibrium_recomputed")
                    domain_checked = True
                elif capability == "price_elasticity":
                    q1, q2, p1, p2 = (float(input_payload[k]) for k in
                        ("quantity_initial", "quantity_final", "price_initial", "price_final"))
                    elasticity = ((q2-q1)/((q1+q2)/2))/((p2-p1)/((p1+p2)/2))
                    if not close("arc_price_elasticity", elasticity):
                        return self._blocked("Elasticity does not match independent recomputation.")
                    checks.append("price_elasticity_recomputed")
                    domain_checked = True
                elif capability == "great_circle_distance":
                    lat1, lon1, lat2, lon2 = (math.radians(float(input_payload[k])) for k in
                        ("lat1", "lon1", "lat2", "lon2"))
                    dlat, dlon = lat2-lat1, lon2-lon1
                    h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
                    central = 2*math.atan2(math.sqrt(min(1.0, max(0.0, h))),
                                           math.sqrt(1-min(1.0, max(0.0, h))))
                    distance_m = 6371008.8*central
                    if not close("great_circle_distance_m", distance_m):
                        return self._blocked("Geographic distance does not match independent recomputation.")
                    checks.append("great_circle_distance_recomputed")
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
            def safe_structure(value, depth=0):
                if depth > 8:
                    return False
                if value is None or isinstance(value, (bool, int)):
                    return True
                if isinstance(value, float):
                    return math.isfinite(value)
                if isinstance(value, str):
                    return len(value) <= 2_000_000
                if isinstance(value, dict):
                    return len(value) <= 256 and all(
                        isinstance(key, str) and len(key) <= 128 and safe_structure(item, depth + 1)
                        for key, item in value.items()
                    )
                if isinstance(value, (list, tuple)):
                    return len(value) <= 10000 and all(safe_structure(item, depth + 1) for item in value)
                return False
            if not safe_structure(payload):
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
