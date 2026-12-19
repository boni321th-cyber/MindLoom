"""Unified Statistics engine with deterministic descriptive calculations."""
from __future__ import annotations

from math import fsum, isfinite, sqrt
from statistics import multimode
from typing import Any

from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


def _numeric_list(raw: Any, *, minimum: int = 1, maximum: int = 100000) -> list[float]:
    if not isinstance(raw, (list, tuple)) or not minimum <= len(raw) <= maximum:
        raise ValueError("invalid_numeric_list")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in raw):
        raise ValueError("measurements_must_be_numeric")
    values = [float(value) for value in raw]
    if any(not isfinite(value) for value in values):
        raise ValueError("non_finite_measurement")
    return values


def _stable_mean(values: list[float]) -> float:
    """Compute a finite-input mean without overflowing the raw sum."""
    scale = max((abs(value) for value in values), default=0.0)
    if scale == 0:
        return 0.0
    return scale * (fsum(value / scale for value in values) / len(values))


def _median_sorted(sorted_values: list[float]) -> float:
    """Return the median without overflowing the midpoint of two finite floats."""
    middle = len(sorted_values) // 2
    if len(sorted_values) % 2:
        return sorted_values[middle]
    left, right = sorted_values[middle - 1], sorted_values[middle]
    # Same-sign subtraction is bounded by the larger magnitude; opposite-sign
    # halving avoids overflowing left + right.
    if (left < 0 < right) or (right < 0 < left):
        return left / 2 + right / 2
    return left + (right - left) / 2


def _quantile(sorted_values: list[float], fraction: float) -> float:
    """Linear interpolation using the (n - 1) * p convention."""
    position = (len(sorted_values) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = position - lower
    left, right = sorted_values[lower], sorted_values[upper]
    # For same-sign endpoints, interpolate from one endpoint: the difference
    # cannot exceed the larger endpoint magnitude. The weighted-sum form can
    # round both terms outward and overflow near the finite float boundary.
    # For opposite signs, the weighted sum is safe because its terms oppose.
    if left == 0 or right == 0 or (left < 0) == (right < 0):
        return left + (right - left) * weight
    return left * (1 - weight) + right * weight


def _describe(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        values = _numeric_list(payload["values"])
        ordered = sorted(values)
        average = _stable_mean(values)
        deviations = [value - average for value in values]
        if any(not isfinite(value) for value in deviations):
            return {"ok": False, "error": "result_exceeds_finite_numeric_range"}
        deviation_scale = max((abs(value) for value in deviations), default=0.0)
        if deviation_scale == 0:
            population_variance = 0.0
            sample_variance = 0.0 if len(values) > 1 else None
        else:
            # Normalize before squaring: raw deviations can overflow even when
            # the final variance is representable (e.g. values around 1e154).
            scaled_square_sum = sum(
                (value / deviation_scale) ** 2 for value in deviations
            )
            population_factor = scaled_square_sum / len(values)
            population_variance = deviation_scale * (
                deviation_scale * population_factor
            )
            sample_factor = (
                scaled_square_sum / (len(values) - 1) if len(values) > 1 else None
            )
            sample_variance = (
                deviation_scale * (deviation_scale * sample_factor)
                if sample_factor is not None else None
            )
            if (population_variance == 0 and population_factor > 0
                    or sample_variance == 0 and sample_factor is not None
                    and sample_factor > 0):
                return {"ok": False, "error": "variance_below_finite_numeric_precision"}
        q1, q3 = _quantile(ordered, 0.25), _quantile(ordered, 0.75)
        middle = _median_sorted(ordered)
        derived = [average, middle, ordered[-1] - ordered[0], q1, q3,
                   population_variance, sqrt(population_variance)]
        if sample_variance is not None:
            derived.extend([sample_variance, sqrt(sample_variance)])
        if any(not isfinite(value) for value in derived):
            return {"ok": False, "error": "result_exceeds_finite_numeric_range"}
        return {
            "ok": True, "n": len(values), "mean": average, "median": middle,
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
        mx, my = _stable_mean(x), _stable_mean(y)
        dx, dy = [value - mx for value in x], [value - my for value in y]
        if any(not isfinite(value) for value in (*dx, *dy)):
            return {"ok": False, "error": "result_exceeds_finite_numeric_range"}
        scale_x = max(abs(value) for value in dx)
        scale_y = max(abs(value) for value in dy)
        if scale_x == 0 or scale_y == 0:
            return {"ok": False, "error": "correlation_undefined_for_constant_variable"}
        normalized_x = [value / scale_x for value in dx]
        normalized_y = [value / scale_y for value in dy]
        sx = sum(value * value for value in normalized_x)
        sy = sum(value * value for value in normalized_y)
        cross = sum(a * b for a, b in zip(normalized_x, normalized_y))
        covariance = (cross / len(x)) * scale_x * scale_y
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


def _one_sample_t_components(payload: dict[str, Any]) -> dict[str, Any]:
    """Run the shared one-sample t-test calculation and confidence interval once."""
    values = _finite_sample(payload["values"], minimum=2, maximum=100000)
    raw_population_mean = payload["population_mean"]
    raw_confidence_level = payload.get("confidence_level", 0.95)
    if (isinstance(raw_population_mean, bool) or not isinstance(raw_population_mean, (int, float))
            or isinstance(raw_confidence_level, bool) or not isinstance(raw_confidence_level, (int, float))):
        raise ValueError("test_parameters_must_be_numeric")
    population_mean = float(raw_population_mean)
    raw_alternative = payload.get("alternative", "two-sided")
    if not isinstance(raw_alternative, str):
        raise ValueError("invalid_test_parameters")
    alternative = raw_alternative.strip().lower()
    confidence_level = float(raw_confidence_level)
    if not isfinite(population_mean) or alternative not in {"two-sided", "less", "greater"}:
        raise ValueError("invalid_test_parameters")
    if not isfinite(confidence_level) or not 0.5 < confidence_level < 1:
        raise ValueError("invalid_confidence_level")
    from scipy import stats
    result = stats.ttest_1samp(values, popmean=population_mean, alternative=alternative)
    interval = result.confidence_interval(confidence_level=confidence_level)
    return {
        "values": values,
        "population_mean": population_mean,
        "alternative": alternative,
        "confidence_level": confidence_level,
        "result": result,
        "interval": interval,
    }


def _one_sample_t_test(payload: dict[str, Any]) -> dict[str, Any]:
    """One-sample t-test details, using the shared calculation path."""
    try:
        calculation = _one_sample_t_components(payload)
        values = calculation["values"]
        population_mean = calculation["population_mean"]
        result = calculation["result"]
        interval = calculation["interval"]
        statistic, p_value = float(result.statistic), float(result.pvalue)
        low, high = float(interval.low), float(interval.high)
        sample_mean = _stable_mean(values)
        sample_deviations = [value - sample_mean for value in values]
        if any(not isfinite(value) for value in sample_deviations):
            return {"ok": False, "error": "test_undefined_for_supplied_sample"}
        deviation_scale = max((abs(value) for value in sample_deviations), default=0.0)
        if deviation_scale == 0:
            sample_sd = 0.0
        else:
            # Scale before squaring so representable standard deviations do
            # not fail because an intermediate deviation**2 overflows.
            scaled_ss = sum((value / deviation_scale) ** 2 for value in sample_deviations)
            sample_sd = deviation_scale * sqrt(scaled_ss / (len(values) - 1))
        effect_size = (
            sample_mean / sample_sd - population_mean / sample_sd
            if sample_sd else None
        )
        derived = [statistic, p_value, low, high, sample_mean, sample_sd]
        if effect_size is not None:
            derived.append(effect_size)
        if not all(isfinite(value) for value in derived):
            return {"ok": False, "error": "test_undefined_for_supplied_sample"}
        return {
            "ok": True,
            "test": "one_sample_t_test",
            "n": len(values),
            "sample_mean": sample_mean,
            "null_hypothesis_mean": population_mean,
            "t_statistic": statistic,
            "degrees_of_freedom": len(values) - 1,
            "p_value": p_value,
            "alternative": calculation["alternative"],
            "confidence_level": calculation["confidence_level"],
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


# SciPy distribution catalogue: explicit allowlist prevents arbitrary attribute access.
_DISCRETE_DISTRIBUTIONS = {"bernoulli", "binom", "geom", "poisson", "hypergeom", "nbinom"}
_DISTRIBUTION_REQUIRED = {
    "bernoulli": {"p"}, "binom": {"n", "p"}, "geom": {"p"},
    "poisson": {"mu"}, "hypergeom": {"M", "n", "N"},
    "nbinom": {"n", "p"}, "uniform": set(), "norm": set(),
    "expon": set(), "gamma": {"a"}, "beta": {"a", "b"},
    "lognorm": {"s"}, "weibull_min": {"c"}, "chi2": {"df"},
    "t": {"df"}, "f": {"dfn", "dfd"},
}
_INTEGER_PARAMETERS = {"n", "M", "N"}
_POSITIVE_PARAMETERS = {"a", "b", "s", "c", "df", "dfn", "dfd"}
_PROBABILITY_PARAMETERS = {"p"}


def _json_number(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if isfinite(result) else None


def _probability_distribution(payload: dict[str, Any]) -> dict[str, Any]:
    """Evaluate an allowlisted discrete/continuous SciPy distribution."""
    try:
        from scipy import stats
        name = payload.get("distribution")
        raw_operation = payload.get("operation", "cdf")
        if not isinstance(raw_operation, str):
            return {"ok": False, "error": "operation_must_be_text"}
        operation = raw_operation.strip().lower()
        if name not in _DISTRIBUTION_REQUIRED:
            return {"ok": False, "error": "unsupported_probability_distribution",
                    "supported": sorted(_DISTRIBUTION_REQUIRED)}
        allowed_ops = {"pdf", "pmf", "logpdf", "logpmf", "cdf", "sf", "ppf", "isf", "stats", "interval"}
        if operation not in allowed_ops:
            return {"ok": False, "error": "unsupported_distribution_operation",
                    "supported": sorted(allowed_ops)}
        discrete = name in _DISCRETE_DISTRIBUTIONS
        if operation in {"pmf", "logpmf"} and not discrete:
            return {"ok": False, "error": "pmf_requires_discrete_distribution"}
        if operation in {"pdf", "logpdf"} and discrete:
            operation = "pmf" if operation == "pdf" else "logpmf"

        raw_params = payload.get("parameters", {})
        if not isinstance(raw_params, dict):
            return {"ok": False, "error": "parameters_must_be_an_object"}
        required = _DISTRIBUTION_REQUIRED[name]
        # SciPy's discrete distributions support a location shift but no scale
        # parameter; accepting it here only defers a schema error to SciPy.
        permitted = required | ({"loc"} if discrete else {"loc", "scale"})
        if not required.issubset(raw_params) or not set(raw_params).issubset(permitted):
            return {"ok": False, "error": "invalid_distribution_parameters",
                    "required_parameters": sorted(required),
                    "allowed_parameters": sorted(permitted)}
        params: dict[str, float | int] = {}
        for key, raw in raw_params.items():
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                return {"ok": False, "error": "distribution_parameters_must_be_numeric",
                        "parameter": key}
            number = float(raw)
            if not isfinite(number):
                return {"ok": False, "error": "distribution_parameters_must_be_finite",
                        "parameter": key}
            if key in _INTEGER_PARAMETERS:
                minimum = 1 if (key == "M" or (name == "nbinom" and key == "n")) else 0
                if number < minimum or not number.is_integer():
                    return {"ok": False, "error": "parameter_must_be_valid_integer",
                            "parameter": key}
                params[key] = int(number)
            elif key == "mu":
                if number < 0:
                    return {"ok": False, "error": "parameter_must_be_nonnegative",
                            "parameter": key}
                params[key] = number
            elif key in _POSITIVE_PARAMETERS:
                if number <= 0:
                    return {"ok": False, "error": "parameter_must_be_positive",
                            "parameter": key}
                params[key] = number
            elif key in _PROBABILITY_PARAMETERS:
                lower_ok = number >= 0 if name in {"bernoulli", "binom"} else number > 0
                if not lower_ok or number > 1:
                    return {"ok": False, "error": "probability_parameter_out_of_range",
                            "parameter": key}
                params[key] = number
            else:
                params[key] = number
        if float(params.get("scale", 1.0)) <= 0:
            return {"ok": False, "error": "scale_must_be_positive"}
        if name == "hypergeom" and params["n"] > params["M"]:
            return {"ok": False, "error": "hypergeometric_success_states_exceed_population"}
        if name == "hypergeom" and params["N"] > params["M"]:
            return {"ok": False, "error": "hypergeometric_draw_exceeds_population"}
        if name == "binom" and params["n"] < 0:
            return {"ok": False, "error": "binomial_trials_must_be_nonnegative"}

        distribution = getattr(stats, name)(**params)
        if operation == "stats":
            moments = distribution.stats(moments="mvsk")
            return {"ok": True, "distribution": name, "kind": "discrete" if discrete else "continuous",
                    "moments": {key: _json_number(value) for key, value in
                                zip(("mean", "variance", "skewness", "excess_kurtosis"), moments)},
                    "parameters": params, "tool": "SciPy"}
        if operation == "interval":
            raw_level = payload.get("confidence_level", 0.95)
            if isinstance(raw_level, bool) or not isinstance(raw_level, (int, float)):
                return {"ok": False, "error": "confidence_level_must_be_numeric"}
            level = float(raw_level)
            if not isfinite(level) or not 0 < level < 1:
                return {"ok": False, "error": "confidence_level_must_be_between_zero_and_one"}
            low, high = distribution.interval(level)
            return {"ok": True, "distribution": name, "confidence_level": level,
                    "interval": {"low": _json_number(low), "high": _json_number(high)},
                    "parameters": params, "tool": "SciPy"}

        argument_key = "q" if operation in {"ppf", "isf"} else "x"
        raw_argument = payload.get(argument_key)
        if raw_argument is None:
            return {"ok": False, "error": f"{argument_key}_must_be_a_number_or_numeric_list"}
        is_sequence = isinstance(raw_argument, (list, tuple))
        arguments = list(raw_argument) if is_sequence else [raw_argument]
        if not 1 <= len(arguments) <= 10000:
            return {"ok": False, "error": "argument_list_size_out_of_range"}
        numeric_arguments = []
        for item in arguments:
            if isinstance(item, bool) or not isinstance(item, (int, float)):
                return {"ok": False, "error": "arguments_must_be_numeric"}
            value = float(item)
            if not isfinite(value):
                return {"ok": False, "error": "arguments_must_be_finite"}
            if argument_key == "q" and not 0 <= value <= 1:
                return {"ok": False, "error": "quantile_probability_out_of_range"}
            numeric_arguments.append(value)
        # SciPy discrete CDF/SF may return NaN for fractional x; the mathematical
        # event X <= x is equivalent to X <= floor(x) for integer-valued X.
        evaluation_arguments = (
            [float(int(value // 1)) for value in numeric_arguments]
            if discrete and operation in {"cdf", "sf"} else numeric_arguments
        )
        result = getattr(distribution, operation)(evaluation_arguments)
        if hasattr(result, "tolist"):
            result = result.tolist()
        if not isinstance(result, list):
            result = [result]
        values = [_json_number(value) for value in result]
        return {"ok": True, "distribution": name,
                "kind": "discrete" if discrete else "continuous",
                "operation": operation, "input": numeric_arguments if is_sequence else numeric_arguments[0],
                "value": values if is_sequence else values[0],
                "parameters": params, "tool": "SciPy",
                "note": "Null denotes a mathematically infinite or undefined result at a boundary."}
    except ImportError:
        return {"ok": False, "error": "scipy_unavailable"}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError):
        return {"ok": False, "error": "invalid_probability_distribution_input"}


def _finite_sample(raw: Any, *, minimum: int = 2, maximum: int = 100000) -> list[float]:
    return _numeric_list(raw, minimum=minimum, maximum=maximum)


def _hypothesis_test(payload: dict[str, Any]) -> dict[str, Any]:
    """Validated frequentist tests; output never equates p-values with H0 probability."""
    try:
        from scipy import stats
        raw_test = payload.get("test", "")
        raw_alternative = payload.get("alternative", "two-sided")
        if not isinstance(raw_test, str) or not isinstance(raw_alternative, str):
            raise ValueError("test_and_alternative_must_be_text")
        test = raw_test.strip().lower()
        alternative = raw_alternative.strip().lower()
        if alternative not in {"two-sided", "less", "greater"}:
            return {"ok": False, "error": "invalid_alternative"}
        supports_directional = {"one_sample_t", "independent_t", "paired_t",
                                "mann_whitney", "wilcoxon", "fisher_exact", "binomial_exact"}
        if test not in supports_directional and alternative != "two-sided":
            return {"ok": False, "error": "alternative_not_supported_for_test"}
        result: Any
        sample_sizes: list[int] = []
        statistic_name = "statistic"
        confidence_interval_override = None
        confidence_level_override = None
        if test == "one_sample_t":
            calculation = _one_sample_t_components(payload)
            values = calculation["values"]
            result = calculation["result"]
            confidence_interval_override = calculation["interval"]
            confidence_level_override = calculation["confidence_level"]
            sample_sizes = [len(values)]
        elif test == "independent_t":
            a, b = _finite_sample(payload["sample_a"]), _finite_sample(payload["sample_b"])
            equal_var = payload.get("equal_var", False)
            if not isinstance(equal_var, bool):
                raise ValueError("equal_var_must_be_boolean")
            result = stats.ttest_ind(a, b, equal_var=equal_var, alternative=alternative)
            sample_sizes = [len(a), len(b)]
        elif test == "paired_t":
            a, b = _finite_sample(payload["sample_a"]), _finite_sample(payload["sample_b"])
            if len(a) != len(b):
                raise ValueError("paired_samples_must_have_equal_length")
            result = stats.ttest_rel(a, b, alternative=alternative)
            sample_sizes = [len(a), len(b)]
        elif test == "mann_whitney":
            a, b = _finite_sample(payload["sample_a"]), _finite_sample(payload["sample_b"])
            result = stats.mannwhitneyu(a, b, alternative=alternative)
            sample_sizes = [len(a), len(b)]
        elif test == "wilcoxon":
            a, b = _finite_sample(payload["sample_a"]), _finite_sample(payload["sample_b"])
            if len(a) != len(b):
                raise ValueError("paired_samples_must_have_equal_length")
            result = stats.wilcoxon(a, b, alternative=alternative)
            sample_sizes = [len(a), len(b)]
        elif test in {"one_way_anova", "kruskal_wallis"}:
            groups = payload["groups"]
            if not isinstance(groups, list) or not 2 <= len(groups) <= 100:
                raise ValueError("groups_must_contain_two_to_one_hundred_samples")
            samples = [_finite_sample(group) for group in groups]
            result = (stats.f_oneway(*samples) if test == "one_way_anova"
                      else stats.kruskal(*samples))
            sample_sizes = [len(group) for group in samples]
            statistic_name = "f_statistic" if test == "one_way_anova" else "h_statistic"
        elif test == "shapiro_wilk":
            values = _finite_sample(payload["values"], minimum=3, maximum=5000)
            result = stats.shapiro(values)
            sample_sizes = [len(values)]
            statistic_name = "w_statistic"
        elif test == "chi_square_gof":
            observed = _finite_sample(payload["observed"], minimum=2)
            expected = _finite_sample(payload["expected"], minimum=2)
            if (len(observed) != len(expected) or any(v < 0 or not v.is_integer() for v in observed)
                    or any(v <= 0 for v in expected)):
                raise ValueError("invalid_observed_expected_counts")
            observed_total = fsum(observed)
            expected_total = fsum(expected)
            if not isfinite(observed_total) or not isfinite(expected_total):
                raise ValueError("chi_square_totals_exceed_finite_range")
            if abs(observed_total - expected_total) > max(1e-8, 1e-8 * observed_total):
                raise ValueError("observed_expected_totals_must_match")
            result = stats.chisquare(observed, f_exp=expected)
            sample_sizes = [len(observed)]
            statistic_name = "chi_square_statistic"
        elif test == "chi_square_independence":
            table = payload["contingency"]
            if not isinstance(table, list) or len(table) < 2 or len(table) > 100:
                raise ValueError("contingency_table_must_have_at_least_two_rows")
            rows = [_finite_sample(row, minimum=2, maximum=100) for row in table]
            if (len({len(row) for row in rows}) != 1 or
                    any(v < 0 or not v.is_integer() for row in rows for v in row)):
                raise ValueError("invalid_contingency_table")
            correction = payload.get("correction", True)
            if not isinstance(correction, bool):
                raise ValueError("correction_must_be_boolean")
            total_count = fsum(value for row in rows for value in row)
            if not isfinite(total_count):
                raise ValueError("contingency_total_exceeds_finite_range")
            result = stats.chi2_contingency(rows, correction=correction)
            sample_sizes = [total_count]
            statistic_name = "chi_square_statistic"
        elif test == "fisher_exact":
            table = payload["contingency"]
            if (not isinstance(table, list) or len(table) != 2 or
                    any(not isinstance(row, list) or len(row) != 2 for row in table)):
                raise ValueError("fisher_exact_requires_two_by_two_table")
            if any(isinstance(value, bool) or not isinstance(value, int) or value < 0
                   for row in table for value in row):
                raise ValueError("counts_must_be_nonnegative_integers")
            rows = [list(row) for row in table]
            result = stats.fisher_exact(rows, alternative=alternative)
            sample_sizes = [sum(map(sum, rows))]
            statistic_name = "odds_ratio"
        elif test == "binomial_exact":
            trials, successes = payload["trials"], payload["successes"]
            if (isinstance(trials, bool) or isinstance(successes, bool) or
                    not isinstance(trials, int) or not isinstance(successes, int) or
                    trials < 1 or not 0 <= successes <= trials):
                raise ValueError("successes_and_trials_must_be_valid_integers")
            raw_p0 = payload.get("null_probability", 0.5)
            if isinstance(raw_p0, bool) or not isinstance(raw_p0, (int, float)):
                raise ValueError("null_probability_must_be_numeric")
            p0 = float(raw_p0)
            if not isfinite(p0) or not 0 <= p0 <= 1:
                raise ValueError("null_probability_out_of_range")
            result = stats.binomtest(successes, trials, p=p0, alternative=alternative)
            sample_sizes = [trials]
            statistic_name = "observed_proportion"
            statistic_override = successes / trials
        else:
            return {"ok": False, "error": "unsupported_hypothesis_test",
                    "supported": ["one_sample_t", "independent_t", "paired_t", "mann_whitney",
                                  "wilcoxon", "one_way_anova", "kruskal_wallis", "shapiro_wilk",
                                  "chi_square_gof", "chi_square_independence", "fisher_exact",
                                  "binomial_exact"]}

        statistic = float(getattr(result, "statistic", float("nan")))
        p_value = float(result.pvalue)
        if test == "binomial_exact":
            statistic = statistic_override
        if not isfinite(statistic) or not isfinite(p_value) or not 0 <= p_value <= 1:
            return {"ok": False, "error": "test_undefined_for_supplied_data"}
        response = {
            "ok": True, "test": test, statistic_name: statistic,
            "p_value": p_value, "alternative": alternative,
            "sample_sizes": sample_sizes,
            "interpretation": (
                "The p-value is calculated under the null model; it is not the probability "
                "that the null hypothesis is true. Check sampling design, independence, "
                "distributional assumptions, multiplicity and practical effect size."
            ),
            "tool": "SciPy", "tool_version": __import__("scipy").__version__,
        }
        degrees = getattr(result, "df", None)
        if degrees is not None and isfinite(float(degrees)):
            response["degrees_of_freedom"] = float(degrees)
        if hasattr(result, "confidence_interval") and test in {
            "one_sample_t", "independent_t", "paired_t"
        }:
            if confidence_level_override is not None:
                confidence_level = confidence_level_override
            else:
                raw_confidence_level = payload.get("confidence_level", 0.95)
                if (isinstance(raw_confidence_level, bool)
                        or not isinstance(raw_confidence_level, (int, float))):
                    raise ValueError("confidence_level_must_be_numeric")
                confidence_level = float(raw_confidence_level)
            if not isfinite(confidence_level) or not 0.5 < confidence_level < 1:
                return {"ok": False, "error": "invalid_confidence_level"}
            ci = (
                confidence_interval_override
                if confidence_interval_override is not None
                else result.confidence_interval(confidence_level=confidence_level)
            )
            response["confidence_level"] = confidence_level
            response["confidence_interval"] = {
                "low": _json_number(ci.low), "high": _json_number(ci.high)
            }
        return response
    except ImportError:
        return {"ok": False, "error": "scipy_unavailable"}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError):
        return {"ok": False, "error": "invalid_hypothesis_test_inputs"}


class StatisticsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("statistics", "Statistics", version="0.5.0")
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
            "probability_distribution",
            "PDF/PMF, CDF, survival, quantile, moments and intervals for common discrete and continuous distributions",
            lambda: _probability_distribution, ("distribution", "parameters", "operation"), version="1.0.0"))
        self.declare_capability(CapabilitySpec(
            "hypothesis_test",
            "Validated parametric and nonparametric tests for means, ranks, proportions, contingency tables and normality",
            lambda: _hypothesis_test, ("test",), version="1.0.0"))
        self.declare_capability(CapabilitySpec(
            "one_sample_t_test",
            "SciPy one-sample t-test with confidence interval and effect-size context",
            lambda: _one_sample_t_test, ("values", "population_mean"), version="1.0.0"))


def create_engine() -> StatisticsEngine:
    return StatisticsEngine()
