"""Unified Physics engine with checked ideal projectile-motion calculations."""
from __future__ import annotations
import math
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _projectile(p:dict[str,Any])->dict[str,Any]:
    try:
        speed=float(p["speed_m_s"]); angle=float(p["angle_deg"]); g=float(p.get("gravity_m_s2",9.80665))
        height=float(p.get("initial_height_m",0.0))
        if not all(math.isfinite(x) for x in (speed,angle,g,height)) or speed<0 or g<=0 or height<0 or not 0<=angle<=90: raise ValueError
        theta=math.radians(angle); vx=speed*math.cos(theta); vy=speed*math.sin(theta)
        flight=(vy+math.sqrt(vy*vy+2*g*height))/g
        return {"ok":True,"model":"ideal projectile; no air resistance; flat landing surface",
                "horizontal_velocity_m_s":vx,"vertical_velocity_m_s":vy,
                "flight_time_s":flight,"horizontal_range_m":vx*flight,
                "maximum_height_m":height+vy*vy/(2*g),"gravity_m_s2":g}
    except (KeyError,TypeError,ValueError,OverflowError):
        return {"ok":False,"error":"invalid_projectile_inputs"}
class PhysicsEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("physics","Physics",version="0.1.0")
        self.declare_capability(CapabilitySpec("projectile_motion","Ideal projectile motion with explicit assumptions",lambda:_projectile,("speed_m_s","angle_deg")))
def create_engine()->PhysicsEngine: return PhysicsEngine()
