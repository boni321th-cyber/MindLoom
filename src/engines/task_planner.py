"""Question-driven task planning for MindLoom.

This module creates a constrained execution plan from a validated question route.
It does not execute tools or claim that unavailable capabilities exist.
"""
from __future__ import annotations

class TaskPlanner:
    """Build a small, auditable plan without subject/topic presets."""

    def plan(self, route: dict) -> dict:
        if not isinstance(route, dict) or not route.get("ok"):
            return {"ok": False, "error": "A successful question route is required."}

        question = str(route.get("original_question") or route.get("topic") or "").strip()
        if not question:
            return {"ok": False, "error": "The student's question is missing."}

        intent = str(route.get("intent") or "explain").strip().lower()
        subject = str(route.get("subject") or "general").strip().lower()
        if intent not in {
            "explain", "solve", "calculate", "prove", "compare",
            "analyze", "summarize", "translate", "create", "other",
        }:
            intent = "other"

        actions = [{"capability": "response_generation", "purpose": "Prepare a response grounded in the submitted question."}]
        capabilities = {"response_generation"}

        if intent in {"solve", "calculate", "prove"}:
            if route.get("equation"):
                actions.append({
                    "capability": "symbolic_math",
                    "purpose": "Solve the verbatim single-variable polynomial equation with a restricted parser and substitution checks.",
                    "status": "ready_to_execute",
                })
                capabilities.add("symbolic_math")
            if route.get("expression"):
                actions.append({
                    "capability": "safe_arithmetic",
                    "purpose": "Evaluate the extracted numeric expression with a restricted arithmetic parser.",
                    "status": "available",
                })
                capabilities.add("safe_arithmetic")

        engine_capability = str(route.get("engine_capability") or "").strip()
        engine_payload = route.get("engine_payload")
        if engine_capability and isinstance(engine_payload, dict) and engine_payload:
            actions.append({
                "capability": engine_capability,
                "purpose": f"Execute the {subject} subject engine using explicit inputs extracted from the question.",
                "status": "ready_to_execute",
            })
            capabilities.add(engine_capability)

        if route.get("graph_expression"):
            actions.append({
                "capability": "graph_engine",
                "purpose": "Build a graph lesson from the verbatim function expression using the existing SymPy graph engine.",
                "status": "ready_to_execute",
            })
            capabilities.add("graph_engine")
        return {
            "ok": True,
            "subject": subject,
            "intent": intent,
            "question": question,
            "actions": actions,
            "capabilities": sorted(capabilities),
            "execution_status": "plan_created_not_executed",
            "limitations": [
                "This plan is advisory; it does not execute arbitrary code or external tools.",
                "A capability marked candidate is not a claim that its engine is installed or enabled.",
            ],
        }
