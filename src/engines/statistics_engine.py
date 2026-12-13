"""Unified Statistics engine with deterministic descriptive calculations."""
from __future__ import annotations
from statistics import mean, median, multimode
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _quantile(sorted_values: list[float], fraction: float) -> float:
    position = (len(sorted_values) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = position - lower
    return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight


def _describe(p:dict[str,Any])->dict[str,Any]:
    try:
        values=[float(x) for x in p["values"]]
        if not values or len(values)>100000:
            raise ValueError
        from math import isfinite, sqrt
        if any(not isfinite(x) for x in values):
            raise ValueError
        ordered=sorted(values)
        avg=mean(values)
        population_variance=sum((x-avg)**2 for x in values)/len(values)
        sample_variance=(sum((x-avg)**2 for x in values)/(len(values)-1)
                         if len(values)>1 else None)
        return {"ok":True,"n":len(values),"mean":avg,"median":median(values),
                "modes":multimode(values),"minimum":ordered[0],"maximum":ordered[-1],
                "range":ordered[-1]-ordered[0],
                "first_quartile":_quantile(ordered,0.25),
                "third_quartile":_quantile(ordered,0.75),
                "interquartile_range":_quantile(ordered,0.75)-_quantile(ordered,0.25),
                "population_variance":population_variance,
                "population_stddev":sqrt(population_variance),
                "sample_variance":sample_variance,
                "sample_stddev":sqrt(sample_variance) if sample_variance is not None else None}
    except (KeyError,TypeError,ValueError,OverflowError):
        return {"ok":False,"error":"values_must_be_a_nonempty_finite_numeric_list"}


def _frequency(p:dict[str,Any])->dict[str,Any]:
    try:
        values=[float(x) for x in p["values"]]
        if not values or len(values)>100000: raise ValueError
        from collections import Counter
        counts=Counter(values)
        return {"ok":True,"total":len(values),"table":[{"value":k,"frequency":counts[k],"relative_frequency":counts[k]/len(values)} for k in sorted(counts)]}
    except (KeyError,TypeError,ValueError):
        return {"ok":False,"error":"invalid_values"}
def _correlation(p:dict[str,Any])->dict[str,Any]:
    try:
        x=[float(v) for v in p["x"]]
        y=[float(v) for v in p["y"]]
        from math import isfinite, sqrt
        if len(x)!=len(y) or len(x)<2 or len(x)>100000:
            raise ValueError
        if any(not isfinite(v) for v in x+y):
            raise ValueError
        mx,my=mean(x),mean(y)
        dx=[v-mx for v in x]
        dy=[v-my for v in y]
        sx=sum(v*v for v in dx)
        sy=sum(v*v for v in dy)
        if sx==0 or sy==0:
            return {"ok":False,"error":"correlation_undefined_for_constant_variable"}
        covariance=sum(a*b for a,b in zip(dx,dy))/len(x)
        return {"ok":True,"n":len(x),"pearson_r":sum(a*b for a,b in zip(dx,dy))/sqrt(sx*sy),
                "population_covariance":covariance,
                "interpretation_limit":"Correlation measures linear association; it does not establish causation."}
    except (KeyError,TypeError,ValueError,OverflowError):
        return {"ok":False,"error":"x_and_y_must_be_equal_length_finite_numeric_lists"}


class StatisticsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("statistics","Statistics",version="0.1.0")
        self.declare_capability(CapabilitySpec("descriptive_statistics","Mean, median, mode, variance and standard deviation",lambda:_describe,("values",)))
        self.declare_capability(CapabilitySpec("frequency_table","Ungrouped frequency distribution",lambda:_frequency,("values",)))
        self.declare_capability(CapabilitySpec("pearson_correlation","Pearson correlation and covariance",lambda:_correlation,("x","y")))
def create_engine()->StatisticsEngine: return StatisticsEngine()
