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

        if route.get("graph_expression"):
            actions.append({
                "capability": "graph_engine",
                "purpose": "Build a graph lesson from the verbatim function expression using the existing SymPy graph engine.",
                "status": "ready_to_execute",
            })
            capabilities.add("graph_engine")
        elif any(cue in question.lower() for cue in _VISUAL_CUES):
            actions.append({
                "capability": "visualization_candidate",
                "purpose": "A visual request was detected, but no verbatim supported function expression was extracted.",
                "status": "not_executed",
            })
            capabilities.add("visualization_candidate")

        if subject == "physics" and any(token in question.lower() for token in ("projectile", "throw", "প্রক্ষেপ", "নিক্ষেপ", "ছোড়", "ছুড়")):
            actions.append({
                "capability": "physics_projectile_engine",
                "purpose": "Attempt the bounded projectile-motion engine; it runs only when speed, angle and units are parseable.",
                "status": "ready_to_execute",
            })
            capabilities.add("physics_projectile_engine")

        if subject == "chemistry" and route.get("chemical_equation"):
            actions.append({
                "capability": "chemical_equation_balancer",
                "purpose": "Balance the verbatim chemical reaction and verify atom counts on both sides.",
                "status": "ready_to_execute",
            })
            capabilities.add("chemical_equation_balancer")

        subject_capabilities = {
            "statistics": ("statistics_engine", "Run deterministic descriptive statistics or classical probability when the question contains explicit inputs."),
            "economics": ("economics_engine", "Run labelled break-even or midpoint price-elasticity calculations when required values are present."),
            "ict": ("ict_engine", "Run safe number-base conversion when source numeral and bases are explicit."),
            "biology": ("biology_engine", "Execute supported Biology calculations only with explicit inputs: Mendelian inheritance, Hardy-Weinberg frequencies, Michaelis-Menten kinetics, spherical cell geometry, Fick membrane diffusion, overall photosynthesis and aerobic-respiration stoichiometry, or van't Hoff osmotic pressure. These bounded models are not full pathway simulations; assumptions are disclosed and outputs independently recomputed."),
            "geography": ("geography_engine", "Compute great-circle distance and initial bearing only from two explicit latitude/longitude pairs."),
        }
        if subject in subject_capabilities:
            capability, purpose = subject_capabilities[subject]
            actions.append({"capability": capability, "purpose": purpose, "status": "ready_to_execute"})
            capabilities.add(capability)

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
