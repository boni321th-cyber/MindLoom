"""Unified Statistics engine with deterministic descriptive calculations."""
from __future__ import annotations
from statistics import mean, median, multimode
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _describe(p:dict[str,Any])->dict[str,Any]:
    try:
        values=[float(x) for x in p["values"]]
        if not values or len(values)>100000: raise ValueError
        if any(not __import__("math").isfinite(x) for x in values): raise ValueError
        from math import sqrt
        avg=mean(values)
        return {"ok":True,"n":len(values),"mean":avg,"median":median(values),
                "modes":multimode(values),"minimum":min(values),"maximum":max(values),
                "range":max(values)-min(values),
                "population_variance":sum((x-avg)**2 for x in values)/len(values),
                "population_stddev":sqrt(sum((x-avg)**2 for x in values)/len(values))}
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
class StatisticsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("statistics","Statistics",version="0.1.0")
        self.declare_capability(CapabilitySpec("descriptive_statistics","Mean, median, mode, variance and standard deviation",lambda:_describe,("values",)))
        self.declare_capability(CapabilitySpec("frequency_table","Ungrouped frequency distribution",lambda:_frequency,("values",)))
def create_engine()->StatisticsEngine: return StatisticsEngine()
