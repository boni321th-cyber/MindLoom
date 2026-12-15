"""Flat, allowlisted executor for subject-neutral shared capability adapters.

Dispatch is by validated operation ID, never by subject-engine instance. Adapters
are imported lazily so optional scientific packages do not block unrelated lessons.
"""
from __future__ import annotations

import json
from typing import Any, Callable


def _adapter(module: str, function: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def run(payload: dict[str, Any]) -> dict[str, Any]:
        imported = __import__(module, fromlist=[function])
        return getattr(imported, function)(payload)
    # Expose immutable routing metadata for architecture regression tests.
    run.capability_module = module
    run.capability_function = function
    return run


def _linear_equation(payload):
    from src.engines.symbolic_math_executor import SymbolicMathExecutor
    return SymbolicMathExecutor().solve(str(payload.get("equation") or ""))


_HANDLERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "linear_equation": _linear_equation,
    "projectile_motion": _adapter("src.capabilities.physics", "_projectile"),
    "linear_kinematics": _adapter("src.capabilities.physics", "_kinematics"),
    "work_and_energy": _adapter("src.capabilities.physics", "_work_energy"),
    "unit_conversion": _adapter("src.capabilities.physics", "_pint_unit_conversion"),
    "reaction_balance": _adapter("src.capabilities.chemistry", "_chempy"),
    "molecule_analysis": _adapter("src.capabilities.chemistry", "_rdkit"),
    "chemical_equilibrium": _adapter("src.capabilities.chemistry", "_cantera"),
    "dna_sequence_analysis": _adapter("src.capabilities.biology", "_sequence_analysis"),
    "dna_translation": _adapter("src.capabilities.biology", "_biopython_sequence_analysis"),
    "great_circle_distance": _adapter("src.capabilities.geography", "_distance"),
    "spherical_polygon_area": _adapter("src.capabilities.geography", "_polygon_area"),
    "base_conversion": _adapter("src.capabilities.ict", "_convert"),
    "truth_table": _adapter("src.capabilities.ict", "_truth"),
    "boolean_expression_truth_table": _adapter("src.capabilities.ict", "_expression_truth"),
    "descriptive_statistics": _adapter("src.capabilities.statistics", "_describe"),
    "linear_regression": _adapter("src.capabilities.statistics", "_linear_regression"),
    "frequency_table": _adapter("src.capabilities.statistics", "_frequency"),
    "pearson_correlation": _adapter("src.capabilities.statistics", "_correlation"),
    "market_equilibrium": _adapter("src.capabilities.economics", "_equilibrium"),
    "price_elasticity": _adapter("src.capabilities.economics", "_elasticity"),
    "series_resistance": _adapter("src.capabilities.electronics", "_series_resistance"),
    "distance_to_meters": _adapter("src.capabilities.astronomy", "_distance"),
    "bangla_text_analysis": _adapter("src.capabilities.language", "_bangla_analysis"),
    "english_text_analysis": _adapter("src.capabilities.language", "_english_analysis"),
    "multilingual_text_profile": _adapter("src.capabilities.language", "_multilingual_profile"),
    "music_chord_analysis": _adapter("src.capabilities.music", "_chord_analysis"),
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
