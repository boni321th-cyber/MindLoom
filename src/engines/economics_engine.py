"""Unified Economics engine: linear demand/supply equilibrium and elasticity."""
from __future__ import annotations
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _equilibrium(p:dict[str,Any])->dict[str,Any]:
    try:
        # Qd = a - bP; Qs = c + dP
        a,b,c,d=(float(p[k]) for k in ("demand_intercept","demand_slope","supply_intercept","supply_slope"))
        if b<=0 or d<0: raise ValueError
        price=(a-c)/(b+d)
        quantity=a-b*price
        if price<0 or quantity<0: return {"ok":False,"error":"no_nonnegative_market_equilibrium"}
        return {"ok":True,"equilibrium_price":price,"equilibrium_quantity":quantity,
                "demand_at_equilibrium":quantity,"supply_at_equilibrium":quantity,
                "model":"linear; Qd=a-bP; Qs=c+dP"}
    except (KeyError,TypeError,ValueError,ZeroDivisionError):
        return {"ok":False,"error":"invalid_linear_demand_supply_parameters"}
def _elasticity(p:dict[str,Any])->dict[str,Any]:
    try:
        q1,q2,p1,p2=(float(p[k]) for k in ("quantity_initial","quantity_final","price_initial","price_final"))
        if min(q1,q2,p1,p2)<=0 or p1==p2: raise ValueError
        # midpoint/arc elasticity
        e=((q2-q1)/((q1+q2)/2))/((p2-p1)/((p1+p2)/2))
        label="elastic" if abs(e)>1 else "inelastic" if abs(e)<1 else "unit_elastic"
        return {"ok":True,"arc_price_elasticity":e,"classification":label,"method":"midpoint"}
    except (KeyError,TypeError,ValueError,ZeroDivisionError):
        return {"ok":False,"error":"invalid_positive_price_quantity_inputs"}
class EconomicsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("economics","Economics",version="0.1.0")
        self.declare_capability(CapabilitySpec("market_equilibrium","Solve linear demand-supply equilibrium",lambda:_equilibrium,("demand_intercept","demand_slope","supply_intercept","supply_slope")))
        self.declare_capability(CapabilitySpec("price_elasticity","Calculate midpoint price elasticity",lambda:_elasticity,("quantity_initial","quantity_final","price_initial","price_final")))
def create_engine()->EconomicsEngine: return EconomicsEngine()
