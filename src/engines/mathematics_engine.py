"""Unified Mathematics engine for safe linear-equation solving."""
from __future__ import annotations
import re
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _linear(p:dict[str,Any])->dict[str,Any]:
    # Deliberately narrow grammar; do not pass arbitrary user code to SymPy.
    text=str(p.get("equation","")).replace(" ","")
    if len(text)>120 or text.count("=")!=1 or not re.fullmatch(r"[0-9xX+*/().-]+=[0-9xX+*/().-]+",text):
        return {"ok":False,"error":"unsupported_equation_syntax"}
    try:
        import sympy as sp
        from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application
        trans=standard_transformations+(implicit_multiplication_application,)
        x=sp.Symbol("x")
        left,right=text.replace("X","x").split("=")
        L=parse_expr(left,local_dict={"x":x},transformations=trans)
        R=parse_expr(right,local_dict={"x":x},transformations=trans)
        expr=sp.expand(L-R)
        if sp.Poly(expr,x).degree()>1: return {"ok":False,"error":"only_linear_equations_supported"}
        solutions=sp.solve(sp.Eq(L,R),x)
        return {"ok":True,"equation":text,"solutions":[str(v) for v in solutions],
                "classification":"unique" if len(solutions)==1 else "none_or_identity"}
    except Exception as exc:
        return {"ok":False,"error":"equation_parse_or_solve_failed","detail":type(exc).__name__}
class MathematicsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("mathematics","Mathematics",version="0.1.0")
        self.declare_capability(CapabilitySpec("linear_equation","Solve a first-degree equation",lambda:_linear,("equation",)))
def create_engine()->MathematicsEngine: return MathematicsEngine()
