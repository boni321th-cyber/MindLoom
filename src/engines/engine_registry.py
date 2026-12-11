"""Typed registry for MindLoom's callable engine capabilities.

Only capabilities with an explicit handler are executable. Descriptive candidates
must not be registered as runnable engines.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


EngineHandler = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class EngineCapability:
    name: str
    version: str
    description: str
    subjects: tuple[str, ...]
    input_fields: tuple[str, ...]
    output_fields: tuple[str, ...]
    handler: EngineHandler


class EngineRegistry:
    """In-memory registry with duplicate protection and explicit execution lookup."""

    def __init__(self) -> None:
        self._engines: dict[str, EngineCapability] = {}

    def register(self, capability: EngineCapability) -> None:
        if not isinstance(capability, EngineCapability):
            raise TypeError("Only EngineCapability instances can be registered.")
        name = capability.name.strip()
        if not name or name != capability.name:
            raise ValueError("Capability name must be non-empty and normalized.")
        if name in self._engines:
            raise ValueError(f"Capability already registered: {name}")
        if not callable(capability.handler):
            raise TypeError("An executable capability requires a callable handler.")
        self._engines[name] = capability

    def get(self, name: str) -> EngineCapability | None:
        return self._engines.get(str(name or "").strip())

    def supports(self, name: str, subject: str | None = None) -> bool:
        capability = self.get(name)
        return bool(
            capability
            and (subject is None or not capability.subjects or subject in capability.subjects)
        )

    def list_capabilities(self) -> list[dict[str, Any]]:
        return [
            {
                "name": item.name,
                "version": item.version,
                "description": item.description,
                "subjects": list(item.subjects),
                "input_fields": list(item.input_fields),
                "output_fields": list(item.output_fields),
                "executable": True,
            }
            for item in sorted(self._engines.values(), key=lambda value: value.name)
        ]

    def execute(self, name: str, payload: dict[str, Any], subject: str | None = None) -> dict[str, Any]:
        capability = self.get(name)
        if capability is None:
            return {"ok": False, "status": "capability_unavailable", "error": f"Unknown capability: {name}"}
        if subject and capability.subjects and subject not in capability.subjects:
            return {"ok": False, "status": "subject_not_supported", "error": f"{name} does not support {subject}."}
        if not isinstance(payload, dict):
            return {"ok": False, "status": "invalid_input", "error": "Engine input must be an object."}
        missing = [field for field in capability.input_fields if field not in payload]
        if missing:
            return {
                "ok": False,
                "status": "invalid_input",
                "missing_fields": missing,
                "error": "Required engine input fields are missing.",
            }
        try:
            result = capability.handler(payload)
            if not isinstance(result, dict) or "ok" not in result:
                return {"ok": False, "status": "invalid_engine_output", "error": f"{name} returned an invalid result."}
            return {"ok": bool(result["ok"]), "status": "executed" if result["ok"] else "execution_failed", "capability": name, "result": result}
        except Exception as exc:
            return {"ok": False, "status": "execution_error", "capability": name, "error": str(exc)[:240]}


def build_default_registry() -> EngineRegistry:
    """Register only currently callable, bounded engines; imports stay lazy."""

    registry = EngineRegistry()

    def arithmetic(data):
        from src.engines.safe_math_executor import SafeMathExecutor
        return SafeMathExecutor().evaluate(data.get("expression", ""))

    def symbolic(data):
        from src.engines.symbolic_math_executor import SymbolicMathExecutor
        return SymbolicMathExecutor().solve(data.get("equation", ""))

    def graph(data):
        from src.engines.graph_lesson import graph_lesson_steps
        expression = str(data.get("graph_expression") or "")
        expression = expression.replace("²", "**2").replace("³", "**3")
        steps = graph_lesson_steps(expression)
        return {"ok": bool(steps), "steps": steps or [], "engine": "SymPy graph engine"}

    def chemistry(data):
        from src.engines.chem_lesson import chem_lesson
        lesson = chem_lesson(data.get("chemical_equation", ""), data.get("level", "beginner"))
        return {"ok": bool(isinstance(lesson, dict) and lesson.get("steps")), "lesson": lesson}

    def physics(data):
        from src.engines.physics_lesson import physics_lesson
        lesson = physics_lesson(data.get("question", ""), data.get("level", "beginner"))
        return {"ok": bool(isinstance(lesson, dict) and lesson.get("steps")), "lesson": lesson}

    def statistics(data):
        from src.engines.statistics_engine import StatisticsEngine
        return StatisticsEngine().execute(data.get("question", ""))

    def economics(data):
        from src.engines.economics_engine import EconomicsEngine
        return EconomicsEngine().execute(data.get("question", ""))

    def ict(data):
        from src.engines.ict_engine import ICTEngine
        return ICTEngine().execute(data.get("question", ""))

    def biology(data):
        from src.engines.biology_engine import BiologyEngine
        return BiologyEngine().execute(data.get("question", ""))

    def geography(data):
        from src.engines.geography_engine import GeographyEngine
        return GeographyEngine().execute(data.get("question", ""))

    definitions = [
        EngineCapability("safe_arithmetic", "1.0", "Restricted AST numeric arithmetic.", ("math",), ("expression",), ("value",), arithmetic),
        EngineCapability("symbolic_math", "1.0", "Bounded one-variable polynomial solving with substitution checks.", ("math",), ("equation",), ("solutions", "verification"), symbolic),
        EngineCapability("graph_engine", "1.0", "Validated single-variable function graph lesson.", ("math", "science"), ("graph_expression",), ("steps",), graph),
        EngineCapability("chemical_equation_balancer", "1.0", "Chemical reaction balancing lesson.", ("chemistry",), ("chemical_equation", "level"), ("lesson",), chemistry),
        EngineCapability("physics_projectile_engine", "1.0", "Bounded projectile-motion lesson and simulation.", ("physics",), ("question", "level"), ("lesson",), physics),
        EngineCapability("statistics_engine", "1.0", "Descriptive statistics and elementary classical probability.", ("statistics",), ("question",), ("result", "steps"), statistics),
        EngineCapability("economics_engine", "1.0", "Midpoint price elasticity and break-even analysis.", ("economics",), ("question",), ("result", "steps"), economics),
        EngineCapability("ict_engine", "1.0", "Safe positional number-base conversion.", ("ict",), ("question",), ("result", "steps"), ict),
        EngineCapability("biology_engine", "1.1", "Mendelian genetics, population genetics, enzyme kinetics, cell transport, photosynthesis and respiration stoichiometry, and van't Hoff osmosis models.", ("biology",), ("question",), ("result", "steps"), biology),
        EngineCapability("geography_engine", "1.0", "Great-circle distance and initial bearing from explicit coordinate pairs.", ("geography",), ("question",), ("result", "steps"), geography),
    ]
    for definition in definitions:
        registry.register(definition)
    return registry
