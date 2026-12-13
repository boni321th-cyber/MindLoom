"""Unified Chemistry engine with optional, lazy scientific-library adapters."""
from __future__ import annotations
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _rdkit(p:dict[str,Any])->dict[str,Any]:
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors, rdMolDescriptors
        mol=Chem.MolFromSmiles(str(p["smiles"]))
        if mol is None: return {"ok":False,"error":"invalid_smiles"}
        return {"ok":True,"canonical_smiles":Chem.MolToSmiles(mol),"formula":rdMolDescriptors.CalcMolFormula(mol),"molar_mass_g_mol":Descriptors.MolWt(mol),"atom_count":mol.GetNumAtoms(),"bond_count":mol.GetNumBonds(),"tool":"RDKit"}
    except ImportError as exc: return {"ok":False,"error":"rdkit_unavailable","detail":type(exc).__name__}
    except Exception as exc: return {"ok":False,"error":"rdkit_runtime_error","detail":type(exc).__name__}
def _chempy(p:dict[str,Any])->dict[str,Any]:
    try:
        from chempy import balance_stoichiometry
        left=set(p["reactants"]); right=set(p["products"])
        r,prod=balance_stoichiometry(left,right)
        return {"ok":True,"reactants":dict(r),"products":dict(prod),"tool":"ChemPy"}
    except ImportError as exc: return {"ok":False,"error":"chempy_unavailable","detail":type(exc).__name__}
    except Exception as exc: return {"ok":False,"error":"chempy_calculation_failed","detail":type(exc).__name__}
def _cantera(p:dict[str,Any])->dict[str,Any]:
    try:
        import cantera as ct
        gas=ct.Solution(str(p.get("mechanism","gri30.yaml")))
        gas.TPX=float(p["temperature_k"]),float(p["pressure_atm"])*ct.one_atm,str(p["composition"])
        gas.equilibrate("TP")
        return {"ok":True,"temperature_k":gas.T,"pressure_pa":gas.P,"mole_fractions":{name:float(gas[name].X[0]) for name in gas.species_names if gas[name].X[0]>1e-10},"tool":"Cantera"}
    except ImportError as exc: return {"ok":False,"error":"cantera_unavailable","detail":type(exc).__name__}
    except Exception as exc: return {"ok":False,"error":"cantera_calculation_failed","detail":type(exc).__name__}
class ChemistryEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("chemistry","Chemistry",version="0.1.0")
        self.declare_capability(CapabilitySpec("molecule_analysis","SMILES molecule formula and descriptors",lambda:_rdkit,("smiles",)))
        self.declare_capability(CapabilitySpec("reaction_balance","Balance a chemical reaction using ChemPy",lambda:_chempy,("reactants","products")))
        self.declare_capability(CapabilitySpec("chemical_equilibrium","Calculate gas equilibrium using Cantera",lambda:_cantera,("temperature_k","pressure_atm","composition")))
def create_engine()->ChemistryEngine: return ChemistryEngine()
