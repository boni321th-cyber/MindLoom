"""Astronomy learning engine with optional Astropy/Skyfield integrations."""
from __future__ import annotations
from typing import Any
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.demand_driven_subject_engine import CapabilitySpec

def _distance(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        value = float(payload["value"])
        unit = str(payload.get("unit", "au")).lower()
        if value < 0 or not __import__("math").isfinite(value):
            raise ValueError
        try:
            import astropy.units as u
            units = {"au": u.au, "km": u.km, "m": u.m, "ly": u.lyr, "pc": u.pc}
            if unit not in units:
                raise ValueError
            meters = (value * units[unit]).to_value(u.m)
            return {"ok": True, "input_value": value, "input_unit": unit,
                    "meters": meters, "tool": "Astropy"}
        except ImportError:
            factors = {"au": 149597870700.0, "km": 1000.0, "m": 1.0,
                       "ly": 9.4607304725808e15, "pc": 3.085677581491367e16}
            if unit not in factors:
                raise ValueError
            return {"ok": True, "input_value": value, "input_unit": unit,
                    "meters": value * factors[unit], "tool": "audited_constant_fallback"}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_astronomical_distance"}

class AstronomyEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("astronomy", "Astronomy", version="0.1.0")
        self.declare_capability(CapabilitySpec("distance_to_meters", "Convert astronomical distance units to meters", lambda: _distance, ("value",), version="0.1.0"))

def create_engine() -> AstronomyEngine:
    return AstronomyEngine()
