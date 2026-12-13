"""Unified Statistics engine with deterministic descriptive calculations."""
from __future__ import annotations

from math import isfinite, sqrt
from statistics import mean, median, multimode
from typing import Any

from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


def _numeric_list(raw: Any, *, minimum: int = 1, maximum: int = 100000) -> list[float]:
    if not isinstance(raw, (list, tuple)) or not minimum <= len(raw) <= maximum:
        raise ValueError("invalid_numeric_list")
    if any(isinstance(value, bool) for value in raw):
        raise ValueError("boolean_is_not_a_measurement")
    values = [float(value) for value in raw]
    if any(not isfinite(value) for value in values):
        raise ValueError("non_finite_measurement")
    return values


def _quantile(sorted_values: list[float], fraction: float) -> float:
    """Linear interpolation using the (n - 1) * p convention."""
    position = (len(sorted_values) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = position - lower
    return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight


def _describe(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        values = _numeric_list(payload["values"])
        ordered = sorted(values)
        average = mean(values)
        squared_deviations = [(value - average) ** 2 for value in values]
        population_variance = sum(squared_deviations) / len(values)
        sample_variance = (
            sum(squared_deviations) / (len(values) - 1) if len(values) > 1 else None
        )
        q1, q3 = _quantile(ordered, 0.25), _quantile(ordered, 0.75)
        derived = [average, median(values), ordered[-1] - ordered[0], q1, q3,
                   population_variance, sqrt(population_variance)]
        if sample_variance is not None:
            derived.extend([sample_variance, sqrt(sample_variance)])
        if any(not isfinite(value) for value in derived):
            return {"ok": False, "error": "result_exceeds_finite_numeric_range"}
        return {
            "ok": True, "n": len(values), "mean": average, "median": median(values),
            "modes": multimode(values), "minimum": ordered[0], "maximum": ordered[-1],
            "range": ordered[-1] - ordered[0], "first_quartile": q1,
            "third_quartile": q3, "interquartile_range": q3 - q1,
            "population_variance": population_variance,
            "population_stddev": sqrt(population_variance),
            "sample_variance": sample_variance,
            "sample_stddev": sqrt(sample_variance) if sample_variance is not None else None,
            "quartile_method": "linear interpolation at (n - 1) * p",
        }
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "values_must_be_a_nonempty_finite_numeric_list"}


def _frequency(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        values = _numeric_list(payload["values"])
        from collections import Counter
        counts = Counter(values)
        table = [
            {"value": value, "frequency": counts[value],
             "relative_frequency": counts[value] / len(values)}
            for value in sorted(counts)
        ]
        return {"ok": True, "total": len(values), "table": table}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "values_must_be_a_nonempty_finite_numeric_list"}


def _correlation(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        x = _numeric_list(payload["x"], minimum=2)
        y = _numeric_list(payload["y"], minimum=2)
        if len(x) != len(y):
            raise ValueError("unequal_pair_count")
        mx, my = mean(x), mean(y)
        dx, dy = [value - mx for value in x], [value - my for value in y]
        sx, sy = sum(value * value for value in dx), sum(value * value for value in dy)
        if sx == 0 or sy == 0:
            return {"ok": False, "error": "correlation_undefined_for_constant_variable"}
        cross = sum(a * b for a, b in zip(dx, dy))
        covariance = cross / len(x)
        coefficient = cross / sqrt(sx * sy)
        if not isfinite(covariance) or not isfinite(coefficient):
            return {"ok": False, "error": "result_exceeds_finite_numeric_range"}
        # Floating-point rounding can put a mathematically bounded coefficient
        # a few ulps outside [-1, 1].
        coefficient = min(1.0, max(-1.0, coefficient))
        return {
            "ok": True, "n": len(x), "pearson_r": coefficient,
            "population_covariance": covariance,
            "interpretation_limit": "Correlation measures linear association; it does not establish causation.",
        }
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "x_and_y_must_be_equal_length_finite_numeric_lists"}



def _grouped_statistics(payload: dict[str, Any]) -> dict[str, Any]:
    """Estimate descriptive statistics from explicit, non-overlapping classes."""
    try:
        intervals, frequencies = payload["intervals"], payload["frequencies"]
        if (not isinstance(intervals, (list, tuple)) or not isinstance(frequencies, (list, tuple)) or not intervals or len(intervals) != len(frequencies) or len(intervals) > 10000): raise ValueError
        classes, total, previous_upper = [], 0, None
        for interval, raw_frequency in zip(intervals, frequencies):
            if not isinstance(interval, (list, tuple)) or len(interval) != 2: raise ValueError
            lo_raw, hi_raw = interval
            if any(isinstance(v, bool) for v in (lo_raw, hi_raw, raw_frequency)): raise ValueError
            lo, hi, freq = float(lo_raw), float(hi_raw), float(raw_frequency)
            if not all(isfinite(v) for v in (lo, hi, freq)) or lo >= hi or freq < 0 or not freq.is_integer(): raise ValueError
            if previous_upper is not None and lo < previous_upper: raise ValueError
            previous_upper = hi
            mid = lo + (hi - lo) / 2
            classes.append((lo, hi, mid, int(freq)))
            total += int(freq)
        if total <= 0: raise ValueError
        average = sum(mid * freq for _, _, mid, freq in classes) / total
        variance = sum(freq * (mid - average) ** 2 for _, _, mid, freq in classes) / total
        if not isfinite(average) or not isfinite(variance): raise ValueError
        cumulative, table = 0, []
        for lo, hi, mid, freq in classes:
            cumulative += freq
            table.append({"lower": lo, "upper": hi, "midpoint": mid, "frequency": freq, "cumulative_frequency": cumulative, "relative_frequency": freq / total})
        return {"ok": True, "n": total, "grouped_mean": average, "grouped_population_variance": variance, "grouped_population_stddev": sqrt(variance), "table": table, "method": "class-midpoint approximation; grouped results are estimates"}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_grouped_intervals_or_frequencies"}


class StatisticsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("statistics", "Statistics", version="0.3.0")
        self.declare_capability(CapabilitySpec(
            "descriptive_statistics", "Mean, median, mode, variance and standard deviation",
            lambda: _describe, ("values",), version="1.1.0"))
        self.declare_capability(CapabilitySpec(
            "frequency_table", "Ungrouped frequency distribution",
            lambda: _frequency, ("values",), version="1.1.0"))
        self.declare_capability(CapabilitySpec(
            "pearson_correlation", "Pearson correlation and covariance",
            lambda: _correlation, ("x", "y"), version="1.1.0"))
        self.declare_capability(CapabilitySpec(
            "grouped_data_statistics", "Grouped frequency table and estimated descriptive statistics",
            lambda: _grouped_statistics, ("intervals", "frequencies"), version="1.0.0"))


def create_engine() -> StatisticsEngine:
    return StatisticsEngine()
