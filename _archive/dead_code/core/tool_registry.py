"""
MindLoom Tool Registry
এই ফাইলটি নির্ধারণ করে কোন বিষয়ের জন্য কোন লাইব্রেরি ব্যবহার করা হবে।
শিক্ষার্থীরা এই নামগুলো দেখবে না, সিস্টেম গোপনে এগুলো ব্যবহার করবে।
"""

TOOL_REGISTRY = {
    "math": {
        "compute": ["SymPy", "NumPy", "SciPy", "Z3", "mathjs"],
        "visualize": ["Matplotlib", "Plotly", "JSXGraph", "GeoGebra", "Manim"]
    },
    "physics": {
        "compute": ["Pint", "Pymunk"],
        "visualize": ["Matter.js", "PhET", "VPython"]
    },
    "chemistry": {
        "compute": ["RDKit", "ChemPy", "Cantera"],
        "visualize": ["3Dmol.js", "PubChem API"]
    },
    "biology": {
        "compute": ["Biopython", "scikit-bio"],
        "visualize": ["Mol", "Three.js"]
    },
    "bangla": {
        "compute": ["BNLP", "Bangla-academy"],
        "visualize": ["Tesseract(ben)", "EasyOCR", "MMS-TTS", "Whisper"]
    },
    "english": {
        "compute": ["spaCy", "NLTK", "LanguageTool"],
        "visualize": ["CMUdict", "espeak-ng"]
    },
    "history": {
        "compute": ["Wikipedia API"],
        "visualize": ["TimelineJS", "Map"]
    },
    "geography": {
        "compute": ["GeoPandas", "cartopy", "Open-Meteo API"],
        "visualize": ["Folium", "Leaflet", "OpenStreetMap"]
    },
    "economics": {
        "compute": ["pandas", "statsmodels", "World Bank API"],
        "visualize": ["Plotly", "Vega-Lite"]
    },
    "statistics": {
        "compute": ["scipy.stats", "scikit-learn"],
        "visualize": ["Altair", "Seaborn"]
    },
    "computer": {
        "compute": ["Pyodide/Jupyterlite", "sandbox"],
        "visualize": ["Python Tutor", "Blockly"]
    },
    "music": {
        "compute": ["music21", "pretty-midi"],
        "visualize": ["Tone.js"]
    },
    "diagram": {
        "compute": ["Mermaid", "Graphviz"],
        "visualize": ["SVG", "text"]
    }
}

def get_tools(subject: str) -> dict:
    """
    বিষয়ের নাম দিলে তার জন্য নির্ধারিত কম্পিউটেশন ও ভিজ্যুয়ালাইজেশন টুলস ফেরত দেয়।
    """
    subject = subject.lower()
    return TOOL_REGISTRY.get(subject, {
        "compute": ["Generic Python"],
        "visualize": ["Generic Plotly"]
    })

def list_all_subjects() -> list:
    """সকল সাপোর্টেড বিষয়ের তালিকা দেয়।"""
    return list(TOOL_REGISTRY.keys())