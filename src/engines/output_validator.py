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
                    required = {"count", "sum", "mean", "median", "modes", "range", "minimum", "maximum", "population_variance", "population_standard_deviation"}
                    if not required.issubset(result) or not isinstance(result.get("count"), int) or result["count"] < 1:
                        return self._blocked("Descriptive-statistics result is incomplete.")
                    if result["range"] < 0 or result["population_variance"] < 0 or result["population_standard_deviation"] < 0:
                        return self._blocked("Descriptive-statistics dispersion values cannot be negative.")
                elif payload.get("operation") == "classical_probability":
                    if not {"favourable_outcomes", "total_outcomes", "probability", "percentage"}.issubset(result):
                        return self._blocked("Probability result is incomplete.")
                    if result["total_outcomes"] <= 0 or not 0 <= result["probability"] <= 1:
                        return self._blocked("Probability must be within [0, 1].")
                else:
                    return self._blocked("Unknown statistics operation.")
            elif capability == "economics_engine":
                if payload.get("operation") not in {"break_even_analysis", "price_elasticity_midpoint"}:
                    return self._blocked("Unknown economics operation.")
            elif payload.get("operation") != "number_base_conversion":
                return self._blocked("Unknown ICT operation.")
            checks.append("domain_output_contract_checked")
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
