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
        if not isinstance(route, dict) or route.get("ok") is not True:
            return {"ok": False, "status": "invalid_route", "error": "A successful question route is required.", "executions": []}

        raw_subject = route.get("subject", "general")
        raw_question = route.get("original_question", route.get("topic", ""))
        if (not isinstance(raw_subject, str) or not raw_subject.strip()
                or not isinstance(raw_question, str) or not raw_question.strip()):
            return {"ok": False, "status": "invalid_route",
                    "error": "Route subject and student question must be non-empty text.", "executions": []}
        subject = raw_subject.strip().lower()
        question = raw_question.strip()

        # Optional extracted expressions must remain text. Do not stringify
        # arbitrary model/JSON values into executable expressions.
        for field in ("expression", "equation", "graph_expression"):
            if field in route and route[field] is not None and not isinstance(route[field], str):
                return {"ok": False, "status": "invalid_route",
                        "error": f"Route field {field} must be text.", "executions": []}
        raw_capability = route.get("engine_capability", "")
        if not isinstance(raw_capability, str):
            return {"ok": False, "status": "invalid_route",
                    "error": "Engine capability must be text.", "executions": []}
        engine_capability = raw_capability.strip().lower()
        engine_payload = route.get("engine_payload")
        if engine_capability and not isinstance(engine_payload, dict):
            return {"ok": False, "status": "invalid_route",
                    "error": "Engine payload must be an object when a capability is selected.", "executions": []}

        candidates: list[tuple[str, dict[str, Any]]] = []
        # Select reusable tools from validated extracted inputs, not subject labels.
        if isinstance(route.get("expression"), str) and route["expression"].strip():
            candidates.append(("safe_arithmetic", {"expression": route["expression"]}))
        if isinstance(route.get("equation"), str) and route["equation"].strip() and engine_capability != "linear_equation":
            candidates.append(("symbolic_math", {"equation": route["equation"]}))
        if isinstance(route.get("graph_expression"), str) and route["graph_expression"].strip():
            candidates.append(("graph_engine", {"graph_expression": route["graph_expression"]}))
        executions = []
        for name, payload in candidates:
            result = self.registry.execute(name, payload, subject=subject)
            if result.get("ok") is True:
                validation = self.validator.validate(name, result.get("result"), payload)
                result["validation"] = validation
                result["release_status"] = validation["release_decision"]
                if not validation.get("display_allowed"):
                    result["ok"] = False
                    result["status"] = "blocked_invalid_output"
            executions.append(result)

        # Subject-specific computation is dispatched to the single unified subject engine.
        if engine_capability:
            from src.engines.global_core import get_global_core
            subject_result = get_global_core().route(subject, engine_capability, engine_payload)
            if subject_result.get("ok") is True:
                validation = self.validator.validate(engine_capability, subject_result.get("result"), engine_payload)
                subject_result["validation"] = validation
                subject_result["release_status"] = validation["release_decision"]
                if not validation.get("display_allowed"):
                    subject_result["ok"] = False
                    subject_result["status"] = "blocked_invalid_output"
            executions.append(subject_result)
        succeeded = [item for item in executions if item.get("ok") is True]
        failed = [item for item in executions if item.get("ok") is not True]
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
