"""Unified ICT engine: exact number-system conversion and Boolean truth tables."""
from __future__ import annotations
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _convert(p: dict[str, Any]) -> dict[str, Any]:
    raw, source, target = str(p.get("value", "")).strip(), str(p.get("source_base", "")).strip(), str(p.get("target_base", "")).strip()
    try:
        a, b = int(source), int(target)
        if a not in (2, 8, 10, 16) or b not in (2, 8, 10, 16): raise ValueError
        value = int(raw, a)
        if value < 0: raise ValueError
        digits = "0123456789ABCDEF"; n=value; out="0"
        if n:
            chars=[]
            while n: n, rem=divmod(n,b); chars.append(digits[rem])
            out="".join(reversed(chars))
        return {"ok": True, "decimal": value, "result": out, "source_base": a, "target_base": b}
    except (ValueError, TypeError):
        return {"ok": False, "error": "invalid_number_or_base", "supported_bases": [2,8,10,16]}

def _truth(p: dict[str, Any]) -> dict[str, Any]:
    op=str(p.get("operator","")).upper()
    if op not in ("AND","OR","NOT","XOR","NAND","NOR","XNOR"):
        return {"ok":False,"error":"unsupported_operator"}
    rows=[]
    for a in (0,1):
        for b in ((0,1) if op!="NOT" else (None,)):
            if op=="NOT": out=1-a
            elif op=="AND": out=a & b
            elif op=="OR": out=a | b
            elif op=="XOR": out=a ^ b
            elif op=="NAND": out=1-(a & b)
            elif op=="NOR": out=1-(a | b)
            else: out=1-(a ^ b)
            rows.append({"A":a, **({"B":b} if b is not None else {}), "Y":out})
    return {"ok":True,"operator":op,"rows":rows}
class ICTEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("ict","ICT",version="0.1.0")
        self.declare_capability(CapabilitySpec("base_conversion","Convert binary/octal/decimal/hex",lambda:_convert,("value","source_base","target_base")))
        self.declare_capability(CapabilitySpec("truth_table","Generate Boolean logic truth table",lambda:_truth,("operator",)))
def create_engine()->ICTEngine: return ICTEngine()
