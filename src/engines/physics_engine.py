"""Unified Physics engine with checked ideal projectile-motion calculations."""
from __future__ import annotations
import math
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


def _finite_measurements(values: list[Any]) -> tuple[float, ...]:
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in values):
        raise ValueError("measurements_must_be_numeric")
    numbers = tuple(float(value) for value in values)
    if not all(math.isfinite(value) for value in numbers):
        raise ValueError("measurements_must_be_finite")
    return numbers


def _finite_product(*values: float) -> float:
    """Multiply finite floats without overflowing/underflowing intermediates."""
    mantissa, exponent = 1.0, 0
    for value in values:
        if value == 0:
            return 0.0
        part, power = math.frexp(value)
        mantissa *= part
        exponent += power
        mantissa, adjustment = math.frexp(mantissa)
        exponent += adjustment
    return math.ldexp(mantissa, exponent)


def _projectile(p:dict[str,Any])->dict[str,Any]:
    try:
        raw_values = [p["speed_m_s"], p["angle_deg"], p.get("gravity_m_s2", 9.80665), p.get("initial_height_m", 0.0)]
        speed, angle, g, height = _finite_measurements(raw_values)
        if speed<0 or g<=0 or height<0 or not 0<=angle<=90: raise ValueError
        theta = math.radians(angle)
        vx = speed * math.cos(theta)
        vy = speed * math.sin(theta)

        # Divide the quadratic flight-time equation by gravity before
        # squaring. The direct discriminant vy**2 + 2*g*h can overflow even
        # when the resulting time is finite.
        vertical_time = vy / g
        height_time = math.sqrt(2.0) * math.sqrt(height) / math.sqrt(g) if height else 0.0
        flight = vertical_time + math.hypot(vertical_time, height_time)
        horizontal_range = _finite_product(vx, flight)

        # h_max = h + vy**2/(2g), evaluated without forming vy**2 or 2*g.
        height_gain_root = vy / (math.sqrt(2.0) * math.sqrt(g))
        height_gain = _finite_product(height_gain_root, height_gain_root)
        maximum_height = height + height_gain
        if not all(math.isfinite(x) for x in (vx, vy, flight, horizontal_range, maximum_height)):
            raise ValueError("derived_projectile_result_not_finite")
        return {"ok":True,"model":"ideal projectile; no air resistance; flat landing surface",
                "horizontal_velocity_m_s":vx,"vertical_velocity_m_s":vy,
                "flight_time_s":flight,"horizontal_range_m":horizontal_range,
                "maximum_height_m":maximum_height,"gravity_m_s2":g}
    except (KeyError,TypeError,ValueError,OverflowError):
        return {"ok":False,"error":"invalid_projectile_inputs"}
def _kinematics(p: dict[str, Any]) -> dict[str, Any]:
    try:
        raw_values = [p[k] for k in ("initial_velocity_m_s", "acceleration_m_s2", "time_s")]
        u, a, t = _finite_measurements(raw_values)
        if t < 0:
            raise ValueError
        # Evaluate the complete sums as exact rational combinations of the
        # supplied binary floats. A separately unrepresentable product can be
        # rescued by cancellation with another term (for example u + a*t).
        # Convert to float only after the full physical expression is summed.
        from fractions import Fraction
        exact_u = Fraction.from_float(u)
        exact_a = Fraction.from_float(a)
        exact_t = Fraction.from_float(t)
        v = float(exact_u + exact_a * exact_t)
        displacement = float(
            exact_u * exact_t + exact_a * exact_t * exact_t / 2
        )
        if not all(math.isfinite(x) for x in (v, displacement)):
            raise ValueError("derived_kinematics_result_not_finite")
        average_velocity = displacement / t if t else None
        if average_velocity is not None and not math.isfinite(average_velocity):
            raise ValueError("derived_average_velocity_not_finite")
        return {"ok": True, "initial_velocity_m_s": u, "acceleration_m_s2": a,
                "time_s": t, "final_velocity_m_s": v,
                "displacement_m": displacement,
                "average_velocity_m_s": average_velocity,
                "equations": ["v = u + at", "s = ut + 1/2 at^2"],
                "assumption": "Constant acceleration in one dimension."}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_kinematics_inputs"}


def _work_energy(p: dict[str, Any]) -> dict[str, Any]:
    try:
        raw_values = [p["force_n"], p["displacement_m"], p.get("angle_deg", 0.0), p["mass_kg"], p["speed_m_s"]]
        force, displacement, angle, mass, speed = _finite_measurements(raw_values)
        if not all(math.isfinite(x) for x in (force, displacement, angle, mass, speed)):
            raise ValueError
        if displacement < 0 or mass <= 0 or speed < 0:
            raise ValueError
        # Combine exponents before materializing products. A naive
        # left-to-right product can overflow before a small cosine or mass
        # brings the mathematically correct final result back into range.
        work = _finite_product(force, math.cos(math.radians(angle)), displacement)
        kinetic = _finite_product(0.5, mass, speed, speed)
        if not math.isfinite(work) or not math.isfinite(kinetic):
            raise ValueError("derived_energy_result_not_finite")
        return {"ok": True, "work_j": work, "kinetic_energy_j": kinetic,
                "work_angle_deg": angle,
                "assumptions": ["Constant force over the stated displacement.",
                                "Kinetic energy is translational and non-relativistic."]}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_work_energy_inputs"}


from functools import lru_cache

@lru_cache(maxsize=1)
def _pint_registry():
    import pint
    return pint, pint.UnitRegistry(autoconvert_offset_to_baseunit=True)


def _unit_conversion(payload: dict[str, Any]) -> dict[str, Any]:
    value = payload.get("value")
    source_unit = payload.get("source_unit")
    target_unit = payload.get("target_unit")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return {"ok": False, "error": "value_must_be_finite_number"}
    try:
        numeric_value = float(value)
    except (TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "value_must_be_finite_number"}
    if not math.isfinite(numeric_value):
        return {"ok": False, "error": "value_must_be_finite_number"}
    if (not isinstance(source_unit, str) or not source_unit.strip()
            or len(source_unit) > 80 or not isinstance(target_unit, str)
            or not target_unit.strip() or len(target_unit) > 80):
        return {"ok": False, "error": "source_and_target_units_required"}
    try:
        pint, registry = _pint_registry()
        converted = registry.Quantity(numeric_value, source_unit.strip()).to(
            target_unit.strip()
        )
        magnitude = float(converted.magnitude)
        if not math.isfinite(magnitude):
            raise ValueError("converted_value_not_finite")
        return {
            "ok": True,
            "input_value": numeric_value,
            "input_unit": source_unit.strip(),
            "converted_value": magnitude,
            "target_unit": str(converted.units),
            "dimensionality": str(converted.dimensionality),
            "tool": "Pint",
            "tool_version": pint.__version__,
        }
    except ImportError:
        return {"ok": False, "error": "pint_unavailable"}
    except Exception as exc:
        return {"ok": False, "error": "incompatible_or_invalid_units",
                "detail": type(exc).__name__}


class PhysicsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("physics","Physics",version="0.2.0")
        self.declare_capability(CapabilitySpec("projectile_motion","Ideal projectile motion with explicit assumptions",lambda:_projectile,("speed_m_s","angle_deg")))
        self.declare_capability(CapabilitySpec(
            "linear_kinematics", "One-dimensional constant-acceleration motion",
            lambda: _kinematics, ("initial_velocity_m_s", "acceleration_m_s2", "time_s")))
        self.declare_capability(CapabilitySpec(
            "work_and_energy", "Work by a constant force and translational kinetic energy",
            lambda: _work_energy, ("force_n", "displacement_m", "mass_kg", "speed_m_s")))
        self.declare_capability(CapabilitySpec(
            "unit_conversion", "Convert compatible physical quantities with Pint and report dimensionality",
            lambda: _unit_conversion, ("value", "source_unit", "target_unit"),
            version="1.0.0"))
def create_engine()->PhysicsEngine: return PhysicsEngine()
