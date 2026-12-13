"""Unified Mathematics subject engine with bounded, verified symbolic solving."""
from __future__ import annotations

from typing import Any

from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.symbolic_math_executor import SymbolicMathExecutor


def _solve(p: dict[str, Any]) -> dict[str, Any]:
    result = SymbolicMathExecutor().solve(str(p.get("equation", "")))
    if not result.get("ok"):
        return result
    if result.get("degree") != 1:
        return {"ok": False, "status": "unsupported_degree",
                "error": "This registered capability currently solves first-degree equations only.",
                "solver_status": result.get("status")}
    return {
        "ok": True,
        "equation": result["equation"],
        "solutions": [item["exact"] for item in result["solutions"]],
        "verified_solutions": result["solutions"],
        "verification": result["verification"],
        "method": result["engine"],
    }


class MathematicsEngine(SourceGroundedSubjectEngine):
    """One Mathematics engine; no fixed curriculum or topic-specific engines."""

    def __init__(self) -> None:
        super().__init__("mathematics", "Mathematics", version="1.0.0")
        self.declare_capability(CapabilitySpec(
            "linear_equation", "Solve and substitute-check a first-degree equation",
            lambda: _solve, ("equation",), version="1.0.0"))


def create_engine() -> MathematicsEngine:
    return MathematicsEngine()
