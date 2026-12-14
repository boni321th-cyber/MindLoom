"""Shared autonomous capability registry for the three permitted MindLoom subject engines.

The only permitted subject engines are Mathematics Engine, Physics Engine, and Chemistry Engine.
This registry is a shared flat capability catalogue; it is not an engine and does not create
subject-specific toolchains. The permitted engines select tools from the requested operation
(calculation, symbolic algebra, plotting, chemistry structure, mapping, speech, etc.).
A package being installed is not evidence that it has been executed.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

# name, Python import module (or None), npm package (or None), operation keywords.
# Shared capability catalogue; engine adapters own validated execution.
TOOLS: tuple[tuple[str, str | None, str | None, tuple[str, ...]], ...] = (
    ("SymPy", "sympy", None, ("symbolic", "solve equation", "algebra", "calculus", "differentiate", "integrate", "factor", "simplify")),
    ("mathjs", None, "mathjs", ("matrix", "complex number", "unit conversion", "browser math")),
    ("Z3", "z3", None, ("constraint", "satisfiability", "logic solver", "boolean constraint")),
    ("NumPy", "numpy", None, ("array", "numerical", "linear algebra", "vector", "matrix multiplication")),
    ("SciPy", "scipy", None, ("optimization", "numerical integration", "signal processing", "scientific")),
    ("Matplotlib", "matplotlib", None, ("static plot", "plot graph", "chart")),
    ("Plotly", "plotly", None, ("interactive plot", "interactive chart", "3d plot")),
    ("JSXGraph", None, "jsxgraph", ("interactive geometry", "geometric construction")),
    ("GeoGebra", None, None, ("geogebra construction",)),
    ("Manim", "manim", None, ("animated mathematical", "mathematical animation", "math animation")),
    ("Pint", "pint", None, ("physical unit", "dimensional analysis", "unit conversion", "unit of pressure")),
    ("Pymunk", "pymunk", None, ("rigid body physics", "2d physics simulation")),
    ("Matter.js", None, "matter-js", ("browser physics", "collision simulation")),
    ("PhET", None, None, ("interactive science simulation",)),
    ("VPython", "vpython", None, ("3d physics", "vector animation")),
    ("PySpice", "PySpice", None, ("circuit simulation", "spice")),
    ("Schemdraw", "schemdraw", None, ("circuit diagram", "schematic")),
    ("RDKit", "rdkit", None, ("molecule", "molecular structure", "smiles", "chemical fingerprint")),
    ("ChemPy", "chempy", None, ("stoichiometry", "chemical equation", "reaction balancing")),
    ("Cantera", "cantera", None, ("chemical kinetics", "thermodynamics", "combustion")),
    ("3Dmol.js", None, "3dmol", ("molecule viewer", "3d molecular")),
    ("PubChem API", None, None, ("pubchem", "compound lookup")),
    ("Biopython", "Bio", None, ("bioinformatics", "dna sequence", "protein sequence")),
    ("scikit-bio", "skbio", None, ("microbiome", "sequence diversity", "phylogenetic")),
    ("Mol*", None, "molstar", ("macromolecule viewer", "protein structure viewer")),
    ("GeoPandas", "geopandas", None, ("geospatial dataframe", "spatial join")),
    ("Cartopy", "cartopy", None, ("map projection", "cartographic")),
    ("Open-Meteo API", None, None, ("weather forecast", "meteorological data")),
    ("Folium", "folium", None, ("interactive map", "choropleth")),
    ("Leaflet", None, "leaflet", ("web map", "tile layer")),
    ("OpenStreetMap", None, None, ("street map", "osm")),
    ("Astropy", "astropy", None, ("astronomy units", "astronomical coordinates", "fits")),
    ("Skyfield", "skyfield", None, ("planet position", "satellite pass", "ephemeris")),
    ("Stellarium Web", None, None, ("planetarium", "night sky")),
    ("spaCy", "spacy", None, ("named entity", "tokenization", "dependency parsing")),
    ("NLTK", "nltk", None, ("corpus", "stemming", "word frequency")),
    ("LanguageTool", "language_tool_python", None, ("grammar correction", "proofread")),
    ("CMUdict", "cmudict", None, ("english pronunciation", "phoneme")),
    ("BNLP", "bnlp", None, ("bangla tokenize", "bangla stemming", "bangla nlp")),
    ("Lingua", "lingua", None, ("language identification", "multilingual language detection", "detect language")),
    ("Bangla Academy", None, None, ("bangla spelling standard", "bangla dictionary")),
    ("Tesseract ben", "pytesseract", None, ("bangla ocr", "bengali ocr")),
    ("EasyOCR", "easyocr", None, ("multilingual ocr", "image text recognition")),
    ("MMS-TTS", "transformers", None, ("bangla text to speech", "multilingual tts")),
    ("Whisper", "whisper", None, ("speech transcription", "audio transcription")),
    ("pandas", "pandas", None, ("tabular data", "dataframe", "data cleaning")),
    ("statsmodels", "statsmodels", None, ("regression", "econometrics", "time series model")),
    ("World Bank API", None, None, ("world bank indicator", "development indicator")),
    ("Altair", "altair", None, ("declarative chart", "statistical visualization")),
    ("Seaborn", "seaborn", None, ("statistical plot", "distribution plot")),
    ("scikit-learn", "sklearn", None, ("classification", "clustering", "machine learning")),
    ("Pyodide", None, "pyodide", ("browser python", "python in browser")),
    ("JupyterLite", None, None, ("notebook runtime", "jupyter notebook")),
    ("Python Tutor", None, None, ("visualize code execution", "program trace")),
    ("Blockly", None, "blockly", ("block programming", "visual programming")),
    ("music21", "music21", None, ("music theory", "chord analysis", "score analysis")),
    ("pretty-midi", "pretty_midi", None, ("midi file", "midi analysis")),
    ("Tone.js", None, "tone", ("browser audio synthesis", "web audio")),
    ("Mermaid", None, None, ("flowchart", "sequence diagram", "state diagram")),
    ("Graphviz", "graphviz", None, ("graph layout", "dependency graph", "directed graph")),
    ("SVG", None, None, ("diagram", "illustration", "geometry diagram", "concept map", "circuit diagram")),
)

# Every diagram method is global and callable by the same engine for any topic.
COMMON_DIAGRAMS = ("SVG", "Mermaid", "Graphviz", "Plotly")


def _npm_dependencies() -> set[str]:
    try:
        package_file = Path(__file__).resolve().parents[2] / "package.json"
        data = json.loads(package_file.read_text(encoding="utf-8"))
        return set(data.get("dependencies", {})) | set(data.get("devDependencies", {}))
    except (OSError, ValueError, TypeError):
        return set()


def _is_available(python_module: str | None, npm_package: str | None, npm: set[str]) -> bool | None:
    # None means external service/manual integration is required, not that it is installed.
    if python_module:
        try:
            return importlib.util.find_spec(python_module) is not None
        except (ImportError, ValueError, ModuleNotFoundError):
            return False
    if npm_package:
        return npm_package in npm
    return None


def toolkit_context(question: str = "") -> dict[str, Any]:
    """Select relevant capabilities from the global flat catalogue, never by subject."""
    text = str(question or "").casefold()
    npm = _npm_dependencies()
    matches = []
    for name, py_module, npm_package, triggers in TOOLS:
        if any(trigger in text for trigger in triggers):
            matches.append({
                "name": name,
                "available": _is_available(py_module, npm_package, npm),
                "integration": "python" if py_module else ("npm" if npm_package else "external_or_not_installed"),
                "matched_operations": [trigger for trigger in triggers if trigger in text][:3],
            })
    return {
        "architecture": "multi_subject_engines_shared_capability_registry",
        "selection_basis": "requested_operation_and_registered_engine_capability",
        "selected_toolkits": matches[:6],
        "common_diagram_tools": list(COMMON_DIAGRAMS),
        "diagram_scope": "global_all_topics",
        "note": "Availability is not execution. Only a real adapter result can be reported as an executed tool.",
    }
