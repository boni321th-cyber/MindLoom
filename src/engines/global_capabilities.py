"""Flat, allowlisted capability executor for the single Global Learning Engine.

This module dispatches by validated operation ID, never by subject-engine instance.
Only deterministic, bounded adapters are registered here. Unknown capabilities are
reported as unavailable and are never executed dynamically.
"""
from __future__ import annotations

import json
from typing import Any, Callable


def _linear_equation(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.symbolic_math_executor import SymbolicMathExecutor
    return SymbolicMathExecutor().solve(str(payload.get("equation") or ""))


def _projectile(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.physics_engine import _projectile as run
    return run(payload)


def _kinematics(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.physics_engine import _kinematics as run
    return run(payload)


def _work_energy(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.physics_engine import _work_energy as run
    return run(payload)


def _unit_conversion(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.physics_engine import _pint_unit_conversion as run
    return run(payload)


def _reaction_balance(payload: dict[str, Any]) -> dict[str, Any]:
    from src.engines.chemistry_engine import _chempy as run
    return run(payload)


_HANDLERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "linear_equation": _linear_equation,
    "projectile_motion": _projectile,
    "linear_kinematics": _kinematics,
    "work_and_energy": _work_energy,
    "unit_conversion": _unit_conversion,
    "reaction_balance": _reaction_balance,
}


def execute_global_capability(capability_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Execute one registered operation with strict input/output boundaries."""
    key = str(capability_id or "").strip().lower()
    if not key:
        return {"ok": False, "status": "not_requested"}
    if not isinstance(payload, dict):
        return {"ok": False, "status": "invalid_payload"}
    try:
        if len(json.dumps(payload, ensure_ascii=False, default=str)) > 12000:
            return {"ok": False, "status": "payload_too_large"}
    except (TypeError, ValueError):
        return {"ok": False, "status": "invalid_payload"}
    handler = _HANDLERS.get(key)
    if handler is None:
        return {"ok": False, "status": "capability_not_implemented", "capability": key}
    try:
        result = handler(payload)
    except Exception as exc:
        return {"ok": False, "status": "execution_error", "error": type(exc).__name__}
    if not isinstance(result, dict) or not isinstance(result.get("ok"), bool):
        return {"ok": False, "status": "invalid_adapter_output", "capability": key}
    return {
        "ok": result["ok"],
        "status": "executed" if result["ok"] else "execution_failed",
        "capability": key,
        "adapter_result": result,
    }
