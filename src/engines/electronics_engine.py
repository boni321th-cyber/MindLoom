"""Electronics engine with bounded circuit calculations; no preset circuits or lessons."""
from __future__ import annotations
import math
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _ohms_law(p):
    try:
        raw = {k: p.get(k) for k in ("voltage_v", "current_a", "resistance_ohm")}
        known = [k for k, v in raw.items() if v is not None]
        if len(known) != 2 or any(
            isinstance(v, bool) or not isinstance(v, (int, float))
            for v in raw.values() if v is not None
        ):
            raise ValueError
        values = {k: float(v) for k, v in raw.items() if v is not None}
        if any(not math.isfinite(v) for v in values.values()) or values.get("resistance_ohm", 1) <= 0:
            raise ValueError
        if "voltage_v" not in values:
            values["voltage_v"] = values["current_a"] * values["resistance_ohm"]
        elif "current_a" not in values:
            values["current_a"] = values["voltage_v"] / values["resistance_ohm"]
        else:
            if values["current_a"] == 0:
                raise ValueError
            values["resistance_ohm"] = values["voltage_v"] / values["current_a"]
            if values["resistance_ohm"] <= 0:
                raise ValueError("derived_resistance_must_be_positive")
        if not all(math.isfinite(v) for v in values.values()):
            raise ValueError
        return {"ok": True, **values, "equation": "V = I × R", "model": "ideal DC Ohm's law"}
    except (TypeError, ValueError, OverflowError, ZeroDivisionError):
        return {"ok": False, "error": "provide_exactly_two_finite_values_and_positive_resistance"}

class ElectronicsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("electronics", "Electronics", version="1.0.0")
        self.declare_capability(CapabilitySpec(
            "ohms_law", "Solve one missing voltage, current or resistance using Ohm's law",
            lambda: _ohms_law, ("voltage_v", "current_a", "resistance_ohm"), version="1.0.0"))

def create_engine():
    return ElectronicsEngine()
