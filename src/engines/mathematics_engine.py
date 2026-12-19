"""Unified Mathematics subject engine with bounded, verified symbolic solving."""
from __future__ import annotations

from typing import Any

from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.symbolic_math_executor import SymbolicMathExecutor


def _solve(p: dict[str, Any]) -> dict[str, Any]:
    equation = p.get("equation")
    if not isinstance(equation, str):
        return {"ok": False, "status": "invalid_input",
                "error": "equation_must_be_text"}
    result = SymbolicMathExecutor().solve(equation)
    if not result.get("ok"):
        return result
    return {
        "ok": True,
        "equation": result["equation"],
        "degree": result["degree"],
        "standard_form": result["standard_form"],
        "solutions": [item["exact"] for item in result["solutions"]],
        "verified_solutions": result["solutions"],
        "verification": result["verification"],
        "method": result["engine"],
        "solver_status": result["status"],
        "scope": "Real roots of single-variable polynomial equations up to degree four.",
    }


def _symbolic_calculus(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.symbolic_calculus_executor import SymbolicCalculusExecutor
    return SymbolicCalculusExecutor().execute(payload)


def _numerical_ode(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.numerical_ode_executor import NumericalODEExecutor
    return NumericalODEExecutor().execute(payload)


def _linear_algebra(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.linear_algebra_executor import LinearAlgebraExecutor
    return LinearAlgebraExecutor().execute(payload)


class MathematicsEngine(SourceGroundedSubjectEngine):
    """One Mathematics engine; no fixed curriculum or topic-specific engines."""

    def __init__(self) -> None:
        super().__init__("mathematics", "Mathematics", version="1.6.0")
        self.declare_capability(CapabilitySpec(
            "linear_equation", "Solve and substitute-check a polynomial equation up to degree four",
            lambda: _solve, ("equation",), version="1.1.0"))
        self.declare_capability(CapabilitySpec(
            "symbolic_calculus",
            "Perform bounded SymPy differentiation, integration, limits and Taylor-series expansion",
            lambda: _symbolic_calculus, ("operation", "expression"), version="1.0.0"))
        self.declare_capability(CapabilitySpec(
            "numerical_ode",
            "Numerically solve a bounded scalar first-order initial-value differential equation using SciPy",
            lambda: _numerical_ode, ("rhs", "t_start", "t_end", "initial_value"),
            version="1.1.0"))
        self.declare_capability(CapabilitySpec(
            "linear_algebra",
            "Compute bounded exact determinants, ranks, inverses, eigenvalues and unique linear-system solutions using SymPy",
            lambda: _linear_algebra, ("operation", "matrix"), version="1.0.0"))


def create_engine() -> MathematicsEngine:
    return MathematicsEngine()
