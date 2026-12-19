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
        if not isinstance(capability.name, str):
            raise TypeError("Capability name must be text.")
        name = capability.name.strip()
        if not name or name != capability.name:
            raise ValueError("Capability name must be non-empty and normalized.")
        if not isinstance(capability.version, str) or not capability.version.strip():
            raise ValueError("Capability version must be non-empty text.")
        if not isinstance(capability.description, str) or not capability.description.strip():
            raise ValueError("Capability description must be non-empty text.")
        for field_name in ("subjects", "input_fields", "output_fields"):
            values = getattr(capability, field_name)
            if not isinstance(values, tuple) or any(
                not isinstance(value, str) or not value or value != value.strip()
                for value in values
            ):
                raise TypeError(f"Capability {field_name} must be a tuple of normalized text.")
            if len(values) != len(set(values)):
                raise ValueError(f"Capability {field_name} must not contain duplicates.")
        if name in self._engines:
            raise ValueError(f"Capability already registered: {name}")
        if not callable(capability.handler):
            raise TypeError("An executable capability requires a callable handler.")
        self._engines[name] = capability

    def get(self, name: str) -> EngineCapability | None:
        if not isinstance(name, str):
            return None
        return self._engines.get(name.strip())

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
        if subject is not None and (not isinstance(subject, str) or not subject.strip()):
            return {"ok": False, "status": "invalid_input", "error": "Subject must be non-empty text when provided."}
        capability = self.get(name)
        if capability is None:
            return {"ok": False, "status": "capability_unavailable", "error": "Unknown or invalid capability name."}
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
            if not isinstance(result, dict) or type(result.get("ok")) is not bool:
                return {"ok": False, "status": "invalid_engine_output", "error": f"{name} returned an invalid result."}
            if result["ok"]:
                missing_outputs = [field for field in capability.output_fields if field not in result]
                if missing_outputs:
                    return {
                        "ok": False,
                        "status": "invalid_engine_output",
                        "capability": name,
                        "missing_output_fields": missing_outputs,
                        "error": f"{name} omitted declared output fields.",
                    }
            return {"ok": result["ok"], "status": "executed" if result["ok"] else "execution_failed", "capability": name, "result": result}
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
        raw_expression = data.get("graph_expression")
        if not isinstance(raw_expression, str) or not raw_expression.strip():
            return {"ok": False, "error": "graph_expression_must_be_non_empty_text"}
        expression = raw_expression.replace("²", "**2").replace("³", "**3")
        steps = graph_lesson_steps(expression)
        return {"ok": bool(steps), "steps": steps or [], "engine": "SymPy graph engine"}

    definitions = [
        EngineCapability("safe_arithmetic", "1.0", "Restricted AST numeric arithmetic; reusable across domains.", (), ("expression",), ("value",), arithmetic),
        EngineCapability("symbolic_math", "1.0", "Bounded one-variable polynomial solving with substitution checks; reusable across domains.", (), ("equation",), ("solutions", "verification"), symbolic),
        EngineCapability("graph_engine", "1.0", "Validated single-variable function visualization.", (), ("graph_expression",), ("steps",), graph),
    ]
    for definition in definitions:
        registry.register(definition)
    return registry
