"""Astronomy engine with explicit two-body Kepler calculations."""
from __future__ import annotations
import math
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

_G = 6.67430e-11
_AU = 149_597_870_700.0
_SOLAR_MASS = 1.98847e30
_YEAR = 365.25 * 86400.0

def _kepler_period(p):
    try:
        a, mass = p["semi_major_axis_au"], p["central_mass_solar"]
        if (isinstance(a, bool) or not isinstance(a, (int, float))
                or isinstance(mass, bool) or not isinstance(mass, (int, float))):
            raise ValueError
        a, mass = float(a), float(mass)
        if not math.isfinite(a) or not math.isfinite(mass) or a <= 0 or mass <= 0:
            raise ValueError
        period = 2 * math.pi * math.sqrt((a * _AU) ** 3 / (_G * mass * _SOLAR_MASS))
        if not math.isfinite(period) or period <= 0:
            raise ValueError
        return {"ok": True, "orbital_period_seconds": period, "orbital_period_days": period / 86400,
                "orbital_period_years": period / _YEAR,
                "model": "Newtonian two-body Kepler period; orbit assumed bound and semi-major axis supplied"}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_semi_major_axis_or_central_mass"}

class AstronomyEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("astronomy", "Astronomy", version="1.0.0")
        self.declare_capability(CapabilitySpec(
            "kepler_orbital_period", "Calculate orbital period from semi-major axis and central mass",
            lambda: _kepler_period, ("semi_major_axis_au", "central_mass_solar"), version="1.0.0"))

def create_engine():
    return AstronomyEngine()
