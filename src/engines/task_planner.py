"""Question-driven task planning for MindLoom.

This module creates a constrained execution plan from a validated question route.
It does not execute tools or claim that unavailable capabilities exist.
"""
from __future__ import annotations

_VISUAL_CUES = (
    "graph", "plot", "diagram", "draw", "চিত্র", "গ্রাফ", "অঙ্কন",
    "চিত্র আঁক", "গ্রাফ আঁক",
)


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

        actions = [{"capability": "lesson_generation", "purpose": "Prepare a response grounded in the submitted question."}]
        capabilities = {"lesson_generation"}

        if intent in {"solve", "calculate", "prove"} and subject == "math":
            if route.get("equation"):
                actions.append({
                    "capability": "symbolic_math",
                    "purpose": "Solve the verbatim single-variable polynomial equation with a restricted parser and substitution checks.",
                    "status": "ready_to_execute",
                })
                capabilities.add("symbolic_math")
            else:
                actions.append({
                    "capability": "symbolic_math_candidate",
                    "purpose": "No verbatim supported equation was extracted; symbolic execution is not attempted.",
                    "status": "not_executed",
                })
                capabilities.add("symbolic_math_candidate")
            if route.get("expression"):
                actions.append({
                    "capability": "safe_arithmetic",
                    "purpose": "Evaluate the extracted numeric expression with a restricted arithmetic parser.",
                    "status": "available",
                })
                capabilities.add("safe_arithmetic")

        if any(cue in question.lower() for cue in _VISUAL_CUES):
            actions.append({
                "capability": "visualization_candidate",
                "purpose": "Determine whether a supported graph or diagram can clarify the answer.",
                "status": "available_only_if_output_is_supported",
            })
            capabilities.add("visualization_candidate")

        if subject in {"biology", "geography", "history"}:
            actions.append({
                "capability": "checked_knowledge",
                "purpose": "Use teacher-checked notes when available; otherwise do not present the topic as verified.",
                "status": "required_for_current_grounded_lesson_flow",
            })
            capabilities.add("checked_knowledge")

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
