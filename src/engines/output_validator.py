"""Conservative validation of executable engine outputs before UI release.

Structural validation is not a proof of scientific or factual correctness. Only
bounded arithmetic is independently recomputed here; other domain outputs are
marked for review unless a dedicated deterministic check is available.
"""
from __future__ import annotations
import math
from typing import Any

_SUBJECT_ENGINE_CAPABILITIES = {
    "dna_sequence_analysis", "great_circle_distance", "spherical_polygon_area",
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
