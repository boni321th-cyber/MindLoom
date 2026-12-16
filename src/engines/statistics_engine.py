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


def _one_sample_t_test(payload: dict[str, Any]) -> dict[str, Any]:
    """One-sample t-test with confidence interval and explicit interpretation limits."""
    try:
        values = _numeric_list(payload["values"], minimum=2, maximum=100000)
        if isinstance(payload["population_mean"], bool):
            raise ValueError("boolean_is_not_a_measurement")
        population_mean = float(payload["population_mean"])
        alternative = str(payload.get("alternative", "two-sided")).strip().lower()
        confidence_level = float(payload.get("confidence_level", 0.95))
        if not isfinite(population_mean) or alternative not in {"two-sided", "less", "greater"}:
            raise ValueError("invalid_test_parameters")
        if not isfinite(confidence_level) or not 0.5 < confidence_level < 1:
            raise ValueError("invalid_confidence_level")
        from scipy import stats
        result = stats.ttest_1samp(values, popmean=population_mean, alternative=alternative)
        interval = result.confidence_interval(confidence_level=confidence_level)
        statistic, p_value = float(result.statistic), float(result.pvalue)
        low, high = float(interval.low), float(interval.high)
        if not all(isfinite(value) for value in (statistic, p_value, low, high)):
            return {"ok": False, "error": "test_undefined_for_supplied_sample"}
        sample_mean = mean(values)
        sample_sd = sqrt(sum((value - sample_mean) ** 2 for value in values) / (len(values) - 1))
        effect_size = (sample_mean - population_mean) / sample_sd if sample_sd else None
        return {
            "ok": True,
            "test": "one_sample_t_test",
            "n": len(values),
            "sample_mean": sample_mean,
            "null_hypothesis_mean": population_mean,
            "t_statistic": statistic,
            "degrees_of_freedom": len(values) - 1,
            "p_value": p_value,
            "alternative": alternative,
            "confidence_level": confidence_level,
            "confidence_interval": {"low": low, "high": high},
            "cohens_d": effect_size,
            "interpretation_limit": (
                "A p-value is not the probability that the null hypothesis is true. "
                "Check independence, sampling design and distribution/large-sample assumptions; "
                "statistical significance does not establish practical importance or causation."
            ),
            "tool": "SciPy",
            "tool_version": __import__("scipy").__version__,
        }
    except ImportError:
        return {"ok": False, "error": "scipy_unavailable"}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError):
        return {"ok": False, "error": "invalid_one_sample_t_test_inputs"}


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
            "one_sample_t_test",
            "SciPy one-sample t-test with confidence interval and effect-size context",
            lambda: _one_sample_t_test, ("values", "population_mean"), version="1.0.0"))


def create_engine() -> StatisticsEngine:
    return StatisticsEngine()
