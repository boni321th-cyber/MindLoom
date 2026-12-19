"""Runtime inventory for optional learning libraries.

This module checks package discoverability without importing heavy/native libraries.
A discoverable package is not proof that its adapter is wired into a subject engine.
"""
from __future__ import annotations

from importlib.util import find_spec
from typing import Any


_LIBRARY_GROUPS: dict[str, dict[str, Any]] = {
    "science-core": {
        "subjects": ["mathematics", "physics", "electronics"],
        "packages": {"sympy": "sympy", "numpy": "numpy", "scipy": "scipy",
                     "pint": "pint", "pymunk": "pymunk", "z3-solver": "z3"},
        "location": "python_worker", "weight": "medium",
    },
    "chemistry": {
        "subjects": ["chemistry"],
        "packages": {"chempy": "chempy", "cantera": "cantera", "rdkit": "rdkit"},
        "location": "python_worker", "weight": "heavy",
    },
    "biology": {
        "subjects": ["biology", "health_sports_science"],
        "packages": {"biopython": "Bio", "scikit-bio": "skbio", "biotite": "biotite"},
        "location": "python_worker", "weight": "medium",
    },
    "data-analytics": {
        "subjects": ["statistics", "economics", "business_management",
                     "accounting_finance", "psychology", "sociology_anthropology",
                     "political_science", "health_sports_science"],
        "packages": {"pandas": "pandas", "statsmodels": "statsmodels",
                     "scikit-learn": "sklearn", "networkx": "networkx",
                     "pingouin": "pingouin", "dask[array]": "dask",
                     "zarr": "zarr"},
        "location": "data_worker", "weight": "medium",
    },
    "language-nlp": {
        "subjects": ["english", "bangla", "history", "law", "philosophy_ethics"],
        "packages": {"spacy": "spacy", "nltk": "nltk", "rapidfuzz": "rapidfuzz",
                     "language-tool-python": "language_tool_python"},
        "location": "python_worker", "weight": "medium",
    },
    "documents-ocr": {
        "subjects": ["history", "law", "arts_design"],
        "packages": {"pypdf": "pypdf", "python-docx": "docx",
                     "python-pptx": "pptx", "openpyxl": "openpyxl",
                     "Pillow": "PIL", "pytesseract": "pytesseract"},
        "location": "python_worker", "weight": "medium",
    },
    "visualization": {
        "subjects": ["mathematics", "statistics", "economics", "engineering",
                     "geography", "arts_design", "electronics"],
        "packages": {"matplotlib": "matplotlib", "plotly": "plotly",
                     "altair": "altair", "seaborn": "seaborn",
                     "schemdraw": "schemdraw", "meshio": "meshio",
                     "trimesh": "trimesh", "pyvista": "pyvista", "vtk": "vtk"},
        "package_weights": {"matplotlib": "medium", "plotly": "medium",
                            "altair": "light", "seaborn": "medium",
                            "schemdraw": "light", "meshio": "light",
                            "trimesh": "light", "pyvista": "heavy", "vtk": "heavy"},
        "location": "split_light_and_heavy_workers", "weight": "mixed",
    },
    "audio-worker": {
        "subjects": ["english", "bangla", "music"],
        "packages": {"edge-tts": "edge_tts", "faster-whisper": "faster_whisper",
                     "soundfile": "soundfile", "librosa": "librosa"},
        "location": "audio_worker", "weight": "heavy",
    },
    "astronomy": {
        "subjects": ["astronomy", "physics"],
        "packages": {"astropy": "astropy", "skyfield": "skyfield"},
        "location": "python_worker", "weight": "medium",
    },
    "music": {
        "subjects": ["music", "arts_design"],
        "packages": {"music21": "music21", "pretty_midi": "pretty_midi"},
        "location": "python_worker", "weight": "medium",
    },
    "embedding-worker": {
        "subjects": ["all"],
        "packages": {"sentence-transformers": "sentence_transformers",
                     "qdrant-client": "qdrant_client", "rank-bm25": "rank_bm25"},
        "location": "retrieval_worker", "weight": "heavy",
    },
    "engineering": {
        "subjects": ["engineering", "electronics", "physics"],
        "packages": {"PySpice": "PySpice", "pybullet": "pybullet"},
        "location": "engineering_worker", "weight": "heavy",
    },
    "geospatial": {
        "subjects": ["geography", "biology", "environment"],
        "packages": {"geopandas": "geopandas", "shapely": "shapely",
                     "rasterio": "rasterio", "cartopy": "cartopy", "xarray": "xarray"},
        "location": "geospatial_worker", "weight": "heavy",
    },
    "computer-vision": {
        "subjects": ["biology", "arts_design", "geography"],
        "packages": {"opencv-python-headless": "cv2", "scikit-image": "skimage",
                     "easyocr": "easyocr"},
        "location": "vision_worker", "weight": "heavy",
    },
    "accessible-content": {
        "subjects": ["all"],
        "packages": {"markdown-it-py": "markdown_it", "bleach": "bleach",
                     "beautifulsoup4": "bs4"},
        "location": "api_or_worker", "weight": "light",
    },
    "learning-science": {
        "subjects": ["all"],
        "packages": {"pyBKT": "pyBKT", "river": "river"},
        "location": "learning_analytics_worker", "weight": "medium",
    },
    "multimodal-models": {
        "subjects": ["all"],
        "packages": {"transformers": "transformers", "datasets": "datasets",
                     "evaluate": "evaluate", "accelerate": "accelerate",
                     "timm": "timm", "safetensors": "safetensors",
                     "huggingface-hub": "huggingface_hub"},
        "location": "isolated_model_worker", "weight": "heavy",
    },
    "animation-rendering": {
        "subjects": ["all"],
        "packages": {"manim": "manim", "CairoSVG": "cairosvg",
                     "svgwrite": "svgwrite"},
        "location": "animation_worker", "weight": "heavy",
    },
    "notebook-sandbox": {
        "subjects": ["computer_science", "ict", "mathematics", "statistics"],
        "packages": {"jupyterlab": "jupyterlab", "ipykernel": "ipykernel",
                     "nbformat": "nbformat", "jupyter-client": "jupyter_client"},
        "location": "isolated_ephemeral_sandbox", "weight": "medium",
    },
    "readability-accessibility": {
        "subjects": ["all"],
        "packages": {"textstat": "textstat", "regex": "regex",
                     "python-bidi": "bidi", "Unidecode": "unidecode"},
        "location": "api_or_worker", "weight": "light",
    },
}


def _available(module_name: str) -> bool:
    try:
        return find_spec(module_name) is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def library_readiness(subject: str | None = None) -> dict[str, Any]:
    """Return package discoverability, not claims of adapter integration."""
    selected = str(subject or "").strip().lower()
    groups: dict[str, Any] = {}
    for group_id, spec in _LIBRARY_GROUPS.items():
        subjects = spec["subjects"]
        if selected and "all" not in subjects and selected not in subjects:
            continue
        packages = {
            package: {
                "module": module,
                "available": _available(module),
                "weight": spec.get("package_weights", {}).get(
                    package, spec.get("weight", "medium")
                ),
            }
            for package, module in spec["packages"].items()
        }
        groups[group_id] = {
            "subjects": subjects,
            "weight": spec.get("weight", "medium"),
            "execution_location": spec["location"],
            "packages": packages,
            "available_count": sum(1 for item in packages.values() if item["available"]),
            "package_count": len(packages),
        }
    available = sum(group["available_count"] for group in groups.values())
    total = sum(group["package_count"] for group in groups.values())
    return {
        "status": "inventory_only",
        "subject_filter": selected or None,
        "available_packages": available,
        "total_packages": total,
        "groups": groups,
        "important_limit": (
            "Package discoverability does not prove adapter integration, runtime compatibility, "
            "model/data availability, licence approval, or production readiness."
        ),
    }
