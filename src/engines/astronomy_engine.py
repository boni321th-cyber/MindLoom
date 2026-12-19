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
        # Evaluate Kepler's third law in log space. The direct a**3 / M
        # expression can overflow in an intermediate even when the final
        # period is representable (for example a=1e100 AU, M=1 solar mass).
        log_period = (
            math.log(2 * math.pi)
            + 1.5 * (math.log(a) + math.log(_AU))
            - 0.5 * (math.log(_G) + math.log(mass) + math.log(_SOLAR_MASS))
        )
        period = math.exp(log_period)
        period_days = period / 86400.0
        period_years = period / _YEAR
        if not all(math.isfinite(value) and value > 0
                   for value in (period, period_days, period_years)):
            raise ValueError
        return {"ok": True, "orbital_period_seconds": period, "orbital_period_days": period_days,
                "orbital_period_years": period_years,
                "model": "Newtonian central-mass-dominant Kepler approximation; orbiting-body mass is assumed negligible and the supplied semi-major axis describes a bound orbit"}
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
