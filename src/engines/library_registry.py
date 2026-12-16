"""Lazy, explicit optional scientific-library routing for subject engines.

Only adapters wired into capabilities are reported. No installation or startup imports.
"""
from __future__ import annotations
import importlib
import importlib.util
from importlib import metadata
from typing import Any

_LIBRARY_POLICIES: dict[str, tuple[dict[str, Any], ...]] = {
    "biology": (
        {"module":"Bio.Seq","distribution":"biopython","capability":"dna_sequence_analysis","required":False,"fallback":("stdlib",)},
    ),
    "geography": (
        {"module":"pyproj","distribution":"pyproj","capability":"ellipsoidal_geodesic_distance","required":False,"fallback":("spherical_haversine",)},
    ),
    "chemistry": (
        {"module":"rdkit","distribution":"rdkit","capability":"molecule_analysis","required":False,"fallback":()},
        {"module":"chempy","distribution":"ChemPy","capability":"reaction_balance","required":False,"fallback":("sympy",)},
        {"module":"cantera","distribution":"Cantera","capability":"chemical_equilibrium","required":False,"fallback":()},
        {"module":"sympy","distribution":"sympy","capability":"reaction_balance","required":False,"fallback":(),"role":"fallback"},
    ),
    "physics": (
        {"module":"pint","distribution":"Pint","capability":"unit_conversion","required":False,"fallback":()},
    ),
    "mathematics": (
        {"module":"sympy","distribution":"sympy","capability":"polynomial_equation_solver","required":True,"fallback":()},
    ),
    "ict": (),
    "statistics": (
        {"module":"scipy","distribution":"scipy","capability":"pearson_correlation","required":False,"fallback":("stdlib",)},
    ),
    "economics": (),
}

def load_library(module_name: str):
    """Import one optional dependency only when its capability is executed."""
    if not isinstance(module_name, str) or not module_name or len(module_name) > 80:
        raise ValueError("invalid_library_module")
    return importlib.import_module(module_name)

def inspect_libraries(subject: str) -> dict[str, Any]:
    """Report adapter readiness without importing the dependency."""
    key = str(subject or "").strip().lower()
    if key not in _LIBRARY_POLICIES:
        return {"ok":False,"error":"unknown_subject","subject":key}
    rows=[]
    for policy in _LIBRARY_POLICIES[key]:
        module=policy["module"]
        try: available=importlib.util.find_spec(module) is not None
        except (ImportError,ValueError,ModuleNotFoundError): available=False
        try: version=metadata.version(policy["distribution"]) if available else None
        except metadata.PackageNotFoundError: version="installed_version_unavailable" if available else None
        rows.append({"module":module,"capability":policy["capability"],
            "role":policy.get("role","primary"),"required":policy["required"],
            "available":available,"version":version,"fallback":list(policy["fallback"]),
            "status":"available" if available else ( "required_dependency_missing" if policy["required"] else "optional_fallback_or_unavailable")})
    return {"ok":True,"subject":key,"libraries":rows,"startup_imports":0,
            "auto_install":False,
            "note":"Availability is not proof that a capability executed successfully."}
