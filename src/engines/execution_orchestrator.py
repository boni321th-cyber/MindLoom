"""Question-route execution coordinator with mandatory output validation."""
from __future__ import annotations
from typing import Any
from src.engines.engine_registry import EngineRegistry, build_default_registry
from src.engines.output_validator import EngineOutputValidator


class ExecutionOrchestrator:
    """Execute registered capabilities and validate every successful result."""
    def __init__(self, registry: EngineRegistry | None = None, validator: EngineOutputValidator | None = None) -> None:
        self.registry = registry or build_default_registry()
        self.validator = validator or EngineOutputValidator()

    def execute(self, route: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(route, dict) or not route.get("ok"):
            return {"ok": False, "status": "invalid_route", "error": "A successful question route is required.", "executions": []}
        subject = str(route.get("subject") or "general").strip().lower()
        question = str(route.get("original_question") or route.get("topic") or "").strip()
        if not question:
            return {"ok": False, "status": "invalid_route", "error": "The student question is missing.", "executions": []}
        candidates: list[tuple[str, dict[str, Any]]] = []
        if subject == "math":
            if route.get("expression"):
                candidates.append(("safe_arithmetic", {"expression": route["expression"]}))
            if route.get("equation"):
                candidates.append(("symbolic_math", {"equation": route["equation"]}))
        if route.get("graph_expression"):
            candidates.append(("graph_engine", {"graph_expression": route["graph_expression"]}))
        if subject == "chemistry" and route.get("chemical_equation"):
            candidates.append(("chemical_equation_balancer", {"chemical_equation": route["chemical_equation"], "level": route.get("level", "beginner")}))
        if subject == "physics":
            candidates.append(("physics_projectile_engine", {"question": question, "level": route.get("level", "beginner")}))
        if subject == "statistics":
            candidates.append(("statistics_engine", {"question": question}))
        if subject == "economics":
            candidates.append(("economics_engine", {"question": question}))
        if subject == "ict":
            candidates.append(("ict_engine", {"question": question}))
        if subject == "biology":
            candidates.append(("biology_engine", {"question": question}))
        if subject == "geography":
            candidates.append(("geography_engine", {"question": question}))
        executions = []
        for name, payload in candidates:
            result = self.registry.execute(name, payload, subject=subject)
            if result.get("ok"):
                validation = self.validator.validate(name, result.get("result"))
                result["validation"] = validation
                result["release_status"] = validation["release_decision"]
                if not validation.get("display_allowed"):
                    result["ok"] = False
                    result["status"] = "blocked_invalid_output"
            executions.append(result)
        succeeded = [item for item in executions if item.get("ok")]
        failed = [item for item in executions if not item.get("ok")]
        if not executions:
            status = "no_matching_capability"
        elif succeeded and failed:
            status = "partially_executed"
        elif succeeded:
            status = "executed"
        else:
            status = "execution_failed"
        return {"ok": bool(succeeded), "status": status, "subject": subject, "question": question,
                "executions": executions, "available_capabilities": [item["name"] for item in self.registry.list_capabilities()]}
