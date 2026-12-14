"""Lightweight, task-aware toolkit catalogue for MindLoom's single Global AI Engine.

This module does not create subject-specific engines and never imports every package.
It selects a small set of relevant tool hints; execution adapters are added only where
the repository has a tested implementation. Diagram capability is shared by all subjects.
"""
from __future__ import annotations

import json
from importlib.util import find_spec
from pathlib import Path
from typing import Any

# (display name, import module, capability tags)
_TOOLKITS: dict[str, tuple[tuple[str, str, tuple[str, ...]], ...]] = {
    "mathematics": (
        ("SymPy", "sympy", ("symbolic", "equation", "algebra", "calculus")),
        ("NumPy", "numpy", ("numeric", "array", "sampling", "graph")),
        ("SciPy", "scipy", ("scientific", "optimization", "statistics")),
        ("mathjs", "mathjs", ("browser_math",)),
        ("Plotly", "plotly", ("interactive_plot",)),
        ("Matplotlib", "matplotlib", ("static_plot",)),
        ("JSXGraph", "jsxgraph", ("geometry", "interactive_geometry")),
    ),
    "physics": (
        ("Pint", "pint", ("units", "dimensional_analysis")),
        ("SciPy", "scipy", ("numeric", "simulation")),
        ("NumPy", "numpy", ("numeric", "simulation")),
        ("Matter.js", "matter-js", ("browser_physics",)),
        ("VPython", "vpython", ("3d_physics",)),
    ),
    "chemistry": (
        ("ChemPy", "chempy", ("stoichiometry", "reaction")),
        ("RDKit", "rdkit", ("molecule", "structure")),
        ("Cantera", "cantera", ("thermodynamics", "kinetics")),
        ("3Dmol.js", "3dmol", ("molecule_viewer",)),
    ),
    "biology": (
        ("Biopython", "Bio", ("sequence", "bioinformatics")),
        ("scikit-bio", "skbio", ("sequence_analysis", "ecology")),
        ("Mol*", "molstar", ("molecular_visualization",)),
    ),
    "geography": (
        ("GeoPandas", "geopandas", ("geospatial",)),
        ("Cartopy", "cartopy", ("mapping",)),
        ("Folium", "folium", ("interactive_map",)),
        ("Leaflet", "leaflet", ("browser_map",)),
    ),
    "astronomy": (
        ("Astropy", "astropy", ("astronomy", "units")),
        ("Skyfield", "skyfield", ("ephemeris",)),
    ),
    "english": (
        ("spaCy", "spacy", ("nlp",)),
        ("NLTK", "nltk", ("language_analysis",)),
        ("LanguageTool", "language_tool_python", ("grammar",)),
        ("CMUdict", "cmudict", ("pronunciation",)),
    ),
    "bangla": (
        ("BNLP", "bnlp", ("bangla_nlp",)),
        ("Tesseract", "pytesseract", ("ocr",)),
        ("EasyOCR", "easyocr", ("ocr",)),
        ("MMS-TTS", "transformers", ("speech",)),
        ("Whisper", "whisper", ("speech_recognition",)),
    ),
    "economics": (
        ("pandas", "pandas", ("data", "econometrics")),
        ("statsmodels", "statsmodels", ("econometrics",)),
        ("Plotly", "plotly", ("interactive_plot",)),
    ),
    "statistics": (
        ("SciPy", "scipy", ("statistics",)),
        ("scikit-learn", "sklearn", ("machine_learning",)),
        ("pandas", "pandas", ("data",)),
        ("Altair", "altair", ("visualization",)),
    ),
    "ict": (
        ("Pyodide", "pyodide", ("browser_python",)),
        ("Blockly", "blockly", ("visual_programming",)),
    ),
    "music": (
        ("music21", "music21", ("music_theory",)),
        ("pretty-midi", "pretty_midi", ("midi",)),
        ("Tone.js", "tone", ("browser_audio",)),
    ),
}

# Diagram is deliberately global: every subject may request the same output contract.
_COMMON_DIAGRAMS = (
    "SVG (native browser renderer)",
    "Mermaid (flowcharts and sequences)",
    "Graphviz (relationship/layout graphs)",
    "Plotly (data plots where relevant)",
)

_SUBJECT_ALIASES = {"math": "mathematics", "geo": "geography", "computer": "ict"}


_JS_PACKAGES = {
    "mathjs": "mathjs", "jsxgraph": "jsxgraph", "plotly": "plotly.js",
    "matter-js": "matter-js", "3dmol": "3dmol", "molstar": "molstar",
    "leaflet": "leaflet", "tone": "tone", "blockly": "blockly",
    "pyodide": "pyodide",
}


def _available(module: str) -> bool:
    """Check Python imports and browser packages without loading either runtime."""
    try:
        if find_spec(module) is not None:
            return True
    except (ImportError, ValueError, ModuleNotFoundError):
        pass
    package_name = _JS_PACKAGES.get(module)
    if not package_name:
        return False
    try:
        package_file = Path(__file__).resolve().parents[2] / "package.json"
        package_data = json.loads(package_file.read_text(encoding="utf-8"))
        dependencies = {
            **package_data.get("dependencies", {}),
            **package_data.get("devDependencies", {}),
        }
        return package_name in dependencies
    except (OSError, ValueError, TypeError):
        return False


def toolkit_context(subject: str, question: str = "") -> dict[str, Any]:
    """Return a small honest capability summary; availability is not execution proof."""
    key = _SUBJECT_ALIASES.get(str(subject or "").strip().lower(), str(subject or "").strip().lower())
    question_l = str(question or "").lower()
    selected = []
    for name, module, tags in _TOOLKITS.get(key, ()):
        # Select only tools relevant to the question's likely operation.
        if not question_l or any(tag.replace("_", " ") in question_l for tag in tags):
            selected.append({"name": name, "available": _available(module), "capabilities": list(tags)})
    # Keep the default context small; graph/math primitives are first when available.
    if not selected:
        selected = [
            {"name": name, "available": _available(module), "capabilities": list(tags)}
            for name, module, tags in _TOOLKITS.get(key, ())[:2]
        ]
    return {
        "architecture": "single_global_engine",
        "subject_context": key or "general",
        "selected_toolkits": selected[:4],
        "common_diagram_tools": list(_COMMON_DIAGRAMS),
        "diagram_scope": "shared_by_all_subjects",
        "note": "Availability means the package can be imported; it does not mean it was executed for this answer.",
    }
