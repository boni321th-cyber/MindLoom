"""Deterministic descriptive-statistics and elementary-probability engine.

The parser requires explicit data labels or an unambiguous probability statement;
it never guesses a dataset from arbitrary numbers elsewhere in a question.
"""
from __future__ import annotations
import math
import re
import statistics
from typing import Any

_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _normalise(text: str) -> str:
    return str(text or "").translate(_DIGITS).replace("−", "-")


class StatisticsEngine:
    VERSION = "1.0"

    def execute(self, question: str) -> dict[str, Any]:
        q = _normalise(question)
        if not q.strip() or len(q) > 6000:
            return {"ok": False, "error": "Question must contain 1–6000 characters."}

        probability = re.search(
            r"(?:probability|সম্ভাবনা)[^0-9]{0,60}(\d+(?:\.\d+)?)\s*(?:(?:favourable|favorable|success(?:ful)?|অনুকূল)\s+(?:outcomes?|ফলাফল)\s*)?(?:out of|/|এর মধ্যে)\s*(\d+(?:\.\d+)?)",
            q, re.I,
        )
        if probability:
            favourable, total = map(float, probability.groups())
            if total <= 0 or favourable < 0 or favourable > total:
                return {"ok": False, "error": "Probability counts must satisfy 0 ≤ favourable ≤ total and total > 0."}
            value = favourable / total
            return {"ok": True, "engine": "statistics", "version": self.VERSION,
                    "operation": "classical_probability",
                    "result": {"favourable_outcomes": favourable, "total_outcomes": total,
                               "probability": value, "percentage": value * 100},
                    "steps": ["Identify favourable and total equally-likely outcomes.",
                              "Compute P(A) = favourable / total.",
                              f"P(A) = {favourable:g} / {total:g} = {value:.10g}"]}

        match = re.search(r"(?:data(?:set)?|উপাত্ত|তথ্য)\s*[:=]\s*([0-9,\s.\-]+)", q, re.I)
        if not match:
            return {"ok": False, "error": "Dataset not identified. Provide it explicitly, e.g. 'data: 2, 4, 4, 6'."}
        raw = match.group(1).strip().rstrip(" .")
        try:
            values = [float(token) for token in re.findall(r"-?\d+(?:\.\d+)?", raw)]
        except ValueError:
            values = []
        if not 1 <= len(values) <= 500 or not all(math.isfinite(v) for v in values):
            return {"ok": False, "error": "Provide 1–500 finite numeric observations."}

        ordered = sorted(values)
        counts = statistics.multimode(values) if max(values.count(value) for value in set(values)) > 1 else []
        result = {
            "observations": values, "count": len(values), "sum": math.fsum(values),
            "mean": statistics.fmean(values), "median": statistics.median(values),
            "modes": sorted(counts), "range": ordered[-1] - ordered[0],
            "minimum": ordered[0], "maximum": ordered[-1],
            "population_variance": statistics.pvariance(values),
            "population_standard_deviation": statistics.pstdev(values),
        }
        if len(values) >= 2:
            result["sample_variance"] = statistics.variance(values)
            result["sample_standard_deviation"] = statistics.stdev(values)
        return {"ok": True, "engine": "statistics", "version": self.VERSION,
                "operation": "descriptive_statistics", "result": result,
                "steps": [f"Sort observations: {ordered}",
                          f"Count n = {len(values)}; sum = {result['sum']:g}.",
                          f"Mean = sum / n = {result['mean']:.10g}.",
                          f"Median = middle observation(s) = {result['median']:.10g}.",
                          "Variance and standard deviation are reported separately for population and sample."]}
