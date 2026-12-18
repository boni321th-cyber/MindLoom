"""Unified Economics engine: linear demand/supply equilibrium and elasticity."""
from __future__ import annotations
from typing import Any
import math
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _equilibrium(p:dict[str,Any])->dict[str,Any]:
    try:
        # Qd = a - bP; Qs = c + dP
        raw = [p[k] for k in ("demand_intercept","demand_slope","supply_intercept","supply_slope")]
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in raw):
            raise ValueError("economic_measurements_must_be_numeric")
        a,b,c,d=(float(value) for value in raw)
        if not all(math.isfinite(x) for x in (a,b,c,d)) or b<=0 or d<0: raise ValueError
        # Scale all four coefficients before subtraction/addition. Direct
        # (a-c)/(b+d) can overflow in its numerator or denominator even when
        # the equilibrium price and quantity are representable.
        scale = max(abs(a), abs(b), abs(c), abs(d))
        if scale == 0:
            raise ValueError("zero_market_coefficients")
        an, bn, cn, dn = a / scale, b / scale, c / scale, d / scale
        denominator = bn + dn
        numerator = an - cn
        if not math.isfinite(denominator) or denominator <= 0 or not math.isfinite(numerator):
            raise ValueError("market_equilibrium_intermediate_not_finite")
        price=numerator/denominator
        normalized_quantity = an - bn * price
        quantity = scale * normalized_quantity
        if not math.isfinite(price) or not math.isfinite(quantity):
            raise ValueError
        if price<0 or quantity<0: return {"ok":False,"error":"no_nonnegative_market_equilibrium"}
        choke_price=a/b
        consumer_surplus=0.5*(choke_price-price)*quantity
        supply_intercept_price=(-c/d) if d>0 else None
        producer_surplus=(0.5*(price-supply_intercept_price)*quantity) if d>0 else None
        derived = [choke_price, consumer_surplus]
        if producer_surplus is not None:
            derived.extend([supply_intercept_price, producer_surplus])
        if any(not math.isfinite(value) for value in derived) or consumer_surplus < -1e-9 or (producer_surplus is not None and producer_surplus < -1e-9):
            raise ValueError("invalid_derived_market_result")
        return {"ok":True,"equilibrium_price":price,"equilibrium_quantity":quantity,
                "demand_at_equilibrium":quantity,"supply_at_equilibrium":quantity,
                "consumer_surplus":consumer_surplus,"producer_surplus":producer_surplus,
                "supply_intercept_price":supply_intercept_price,
                "demand_choke_price":choke_price,
                "model":"linear; Qd=a-bP; Qs=c+dP"}
    except (KeyError,TypeError,ValueError,OverflowError,ZeroDivisionError):
        return {"ok":False,"error":"invalid_linear_demand_supply_parameters"}
def _elasticity(p:dict[str,Any])->dict[str,Any]:
    try:
        raw = [p[k] for k in ("quantity_initial","quantity_final","price_initial","price_final")]
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in raw):
            raise ValueError("economic_measurements_must_be_numeric")
        q1,q2,p1,p2=(float(value) for value in raw)
        if not all(math.isfinite(x) for x in (q1,q2,p1,p2)) or min(q1,q2,p1,p2)<=0 or p1==p2: raise ValueError
        # Midpoint averages are written as half-sums to avoid overflowing
        # q1 + q2 or p1 + p2 when both inputs are large but their mean is finite.
        q_mid = q1 / 2 + q2 / 2
        p_mid = p1 / 2 + p2 / 2
        # midpoint/arc elasticity
        e=((q2-q1)/q_mid)/((p2-p1)/p_mid)
        if not math.isfinite(e):
            raise ValueError("elasticity_result_not_finite")
        label="elastic" if abs(e)>1 else "inelastic" if abs(e)<1 else "unit_elastic"
        return {"ok":True,"arc_price_elasticity":e,"classification":label,"method":"midpoint"}
    except (KeyError,TypeError,ValueError,OverflowError,ZeroDivisionError):
        return {"ok":False,"error":"invalid_positive_price_quantity_inputs"}
class EconomicsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("economics","Economics",version="0.2.0")
        self.declare_capability(CapabilitySpec("market_equilibrium","Solve linear demand-supply equilibrium",lambda:_equilibrium,("demand_intercept","demand_slope","supply_intercept","supply_slope")))
        self.declare_capability(CapabilitySpec("price_elasticity","Calculate midpoint price elasticity",lambda:_elasticity,("quantity_initial","quantity_final","price_initial","price_final")))
def create_engine()->EconomicsEngine: return EconomicsEngine()
