"""Reusable, subject-neutral deterministic capability adapters."""
from __future__ import annotations
from typing import Any

def _series_resistance(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        values = payload.get("resistances_ohm")
        voltage = float(payload["voltage_v"])
        if not isinstance(values, list) or not values or len(values) > 100:
            raise ValueError
        if any(isinstance(v, bool) for v in values):
            raise ValueError
        resistances = [float(v) for v in values]
        if any(v <= 0 or not __import__("math").isfinite(v) for v in resistances) or voltage < 0 or not __import__("math").isfinite(voltage):
            raise ValueError
        total = sum(resistances)
        current = voltage / total
        return {"ok": True, "total_resistance_ohm": total, "current_a": current,
                "voltage_v": voltage, "model": "ideal DC series resistors; component tolerances ignored"}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_series_circuit_inputs"}
