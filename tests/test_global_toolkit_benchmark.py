"""128-topic capability-routing benchmark for the three permitted subject engines.

Deterministic tests validate topic-to-operation capability selection only.
They do not claim model factual accuracy or execution of optional third-party
services. Optional packages are reported separately as available/unavailable.
Run: python -m unittest tests.test_global_toolkit_benchmark -v
"""
import unittest

from src.engines.tool_registry import COMMON_DIAGRAMS, toolkit_context

TOPIC_CASES = [
    [
        "Solve x squared minus five x plus six equals zero using symbolic algebra",
        "SymPy"
    ],
    [
        "Differentiate x cubed using symbolic calculus",
        "SymPy"
    ],
    [
        "Integrate sine x using symbolic calculus",
        "SymPy"
    ],
    [
        "Factor the quadratic polynomial using algebra",
        "SymPy"
    ],
    [
        "Simplify a symbolic algebraic fraction",
        "SymPy"
    ],
    [
        "Solve a system of symbolic equations",
        "SymPy"
    ],
    [
        "Find the eigenvalues with linear algebra",
        "NumPy"
    ],
    [
        "Multiply a matrix using matrix multiplication",
        "NumPy"
    ],
    [
        "Compute a vector dot product",
        "NumPy"
    ],
    [
        "Create a numerical array and calculate its mean",
        "NumPy"
    ],
    [
        "Find the numerical determinant of a matrix",
        "NumPy"
    ],
    [
        "Optimize a nonlinear function with optimization",
        "SciPy"
    ],
    [
        "Estimate a definite integral with numerical integration",
        "SciPy"
    ],
    [
        "Filter a noisy signal with signal processing",
        "SciPy"
    ],
    [
        "Find roots of a nonlinear scientific equation",
        "SciPy"
    ],
    [
        "Create a static plot of a parabola",
        "Matplotlib"
    ],
    [
        "Make a static plot of measured data",
        "Matplotlib"
    ],
    [
        "Draw a static plot comparing two series",
        "Matplotlib"
    ],
    [
        "Build an interactive plot of a sine curve",
        "Plotly"
    ],
    [
        "Create an interactive chart from student marks",
        "Plotly"
    ],
    [
        "Show a 3d plot of a surface",
        "Plotly"
    ],
    [
        "Construct an interactive geometry triangle",
        "JSXGraph"
    ],
    [
        "Explore an interactive geometry circle",
        "JSXGraph"
    ],
    [
        "Create a GeoGebra construction",
        "GeoGebra"
    ],
    [
        "Make a mathematical animation of a rotating graph",
        "Manim"
    ],
    [
        "Convert a physical unit from kilometres to metres",
        "Pint"
    ],
    [
        "Check dimensional analysis of a force formula",
        "Pint"
    ],
    [
        "Convert a unit of pressure",
        "Pint"
    ],
    [
        "Simulate a rigid body physics collision",
        "Pymunk"
    ],
    [
        "Model a 2d physics simulation of bouncing objects",
        "Pymunk"
    ],
    [
        "Run a browser physics collision simulation",
        "Matter.js"
    ],
    [
        "Create a browser physics gravity simulation",
        "Matter.js"
    ],
    [
        "Explore an interactive science simulation of waves",
        "PhET"
    ],
    [
        "Show a 3d physics vector animation",
        "VPython"
    ],
    [
        "Create a 3d physics projectile visualization",
        "VPython"
    ],
    [
        "Run a spice circuit simulation of a resistor network",
        "PySpice"
    ],
    [
        "Perform a spice transient circuit simulation",
        "PySpice"
    ],
    [
        "Draw a circuit diagram of a battery and resistor",
        "Schemdraw"
    ],
    [
        "Create an electronic schematic circuit diagram",
        "Schemdraw"
    ],
    [
        "Inspect a molecule structure from a SMILES string",
        "RDKit"
    ],
    [
        "Calculate a chemical fingerprint for a molecule",
        "RDKit"
    ],
    [
        "Balance a chemical equation using stoichiometry",
        "ChemPy"
    ],
    [
        "Calculate a chemical reaction stoichiometry",
        "ChemPy"
    ],
    [
        "Model chemical kinetics for a reaction",
        "Cantera"
    ],
    [
        "Calculate combustion thermodynamics",
        "Cantera"
    ],
    [
        "Display a 3d molecular structure in a molecule viewer",
        "3Dmol.js"
    ],
    [
        "Open a molecule viewer for a protein ligand",
        "3Dmol.js"
    ],
    [
        "Search a PubChem compound lookup for ethanol",
        "PubChem API"
    ],
    [
        "Find a PubChem compound lookup for glucose",
        "PubChem API"
    ],
    [
        "Analyze a DNA sequence with bioinformatics",
        "Biopython"
    ],
    [
        "Translate a DNA sequence to a protein sequence",
        "Biopython"
    ],
    [
        "Compare a protein sequence using bioinformatics",
        "Biopython"
    ],
    [
        "Calculate microbiome sequence diversity",
        "scikit-bio"
    ],
    [
        "Analyze phylogenetic relationships with phylogenetic tools",
        "scikit-bio"
    ],
    [
        "Open a protein structure viewer macromolecule viewer",
        "Mol*"
    ],
    [
        "Display a macromolecule viewer for a molecular complex",
        "Mol*"
    ],
    [
        "Join a geospatial dataframe with population data",
        "GeoPandas"
    ],
    [
        "Analyze a spatial join between geographic layers",
        "GeoPandas"
    ],
    [
        "Choose a map projection for a world map",
        "Cartopy"
    ],
    [
        "Create a cartographic projection of Bangladesh",
        "Cartopy"
    ],
    [
        "Retrieve a weather forecast for Dhaka",
        "Open-Meteo API"
    ],
    [
        "Compare meteorological data for two cities",
        "Open-Meteo API"
    ],
    [
        "Create an interactive map with school locations",
        "Folium"
    ],
    [
        "Build a choropleth interactive map",
        "Folium"
    ],
    [
        "Display a web map with a tile layer",
        "Leaflet"
    ],
    [
        "Add markers to a web map",
        "Leaflet"
    ],
    [
        "Find a street map using OpenStreetMap",
        "OpenStreetMap"
    ],
    [
        "Read an OSM street map for a city",
        "OpenStreetMap"
    ],
    [
        "Convert astronomy units for a star",
        "Astropy"
    ],
    [
        "Calculate astronomical coordinates of a star",
        "Astropy"
    ],
    [
        "Read an astronomy FITS file",
        "Astropy"
    ],
    [
        "Calculate a planet position for a given date",
        "Skyfield"
    ],
    [
        "Predict a satellite pass using ephemeris data",
        "Skyfield"
    ],
    [
        "Explore the night sky in a planetarium",
        "Stellarium Web"
    ],
    [
        "Identify named entity mentions in a sentence",
        "spaCy"
    ],
    [
        "Run tokenization and dependency parsing on a sentence",
        "spaCy"
    ],
    [
        "Build a corpus and count word frequency",
        "NLTK"
    ],
    [
        "Apply stemming to words in a corpus",
        "NLTK"
    ],
    [
        "Run grammar correction on an English paragraph",
        "LanguageTool"
    ],
    [
        "Proofread a sentence with grammar correction",
        "LanguageTool"
    ],
    [
        "Find English pronunciation phonemes",
        "CMUdict"
    ],
    [
        "Look up a word's English pronunciation",
        "CMUdict"
    ],
    [
        "Run Bangla tokenize on a Bengali sentence",
        "BNLP"
    ],
    [
        "Perform Bangla stemming on Bengali words",
        "BNLP"
    ],
    [
        "Check a Bangla spelling standard",
        "Bangla Academy"
    ],
    [
        "Find the Bangla dictionary form of a word",
        "Bangla Academy"
    ],
    [
        "Perform Bangla OCR on a scanned Bengali page",
        "Tesseract ben"
    ],
    [
        "Extract Bengali OCR from an image",
        "Tesseract ben"
    ],
    [
        "Recognize multilingual OCR from a sign",
        "EasyOCR"
    ],
    [
        "Run image text recognition on a worksheet",
        "EasyOCR"
    ],
    [
        "Generate Bangla text to speech from a sentence",
        "MMS-TTS"
    ],
    [
        "Create multilingual TTS audio",
        "MMS-TTS"
    ],
    [
        "Transcribe speech transcription from an audio clip",
        "Whisper"
    ],
    [
        "Convert audio transcription into text",
        "Whisper"
    ],
    [
        "Load tabular data into a dataframe",
        "pandas"
    ],
    [
        "Clean a dataframe with missing values",
        "pandas"
    ],
    [
        "Fit a regression model to economic data",
        "statsmodels"
    ],
    [
        "Analyze a time series model for inflation",
        "statsmodels"
    ],
    [
        "Retrieve a World Bank indicator for population",
        "World Bank API"
    ],
    [
        "Compare a development indicator across countries",
        "World Bank API"
    ],
    [
        "Build a declarative chart for a data table",
        "Altair"
    ],
    [
        "Create a statistical visualization of categories",
        "Altair"
    ],
    [
        "Make a statistical plot of a distribution",
        "Seaborn"
    ],
    [
        "Compare a distribution plot across groups",
        "Seaborn"
    ],
    [
        "Train a classification model on labelled examples",
        "scikit-learn"
    ],
    [
        "Perform clustering with machine learning",
        "scikit-learn"
    ],
    [
        "Run Python in browser using Pyodide",
        "Pyodide"
    ],
    [
        "Execute a browser Python calculation",
        "Pyodide"
    ],
    [
        "Start a Jupyter notebook runtime",
        "JupyterLite"
    ],
    [
        "Use a notebook runtime for data exploration",
        "JupyterLite"
    ],
    [
        "Visualize code execution line by line",
        "Python Tutor"
    ],
    [
        "Show a program trace for a loop",
        "Python Tutor"
    ],
    [
        "Create a block programming exercise",
        "Blockly"
    ],
    [
        "Teach visual programming with Blockly blocks",
        "Blockly"
    ],
    [
        "Analyze a chord progression with music theory",
        "music21"
    ],
    [
        "Create a score analysis for a melody",
        "music21"
    ],
    [
        "Read and write a MIDI file",
        "pretty-midi"
    ],
    [
        "Analyze MIDI analysis for tempo and notes",
        "pretty-midi"
    ],
    [
        "Generate browser audio synthesis for a tone",
        "Tone.js"
    ],
    [
        "Build a web audio synthesizer",
        "Tone.js"
    ],
    [
        "Draw a flowchart for the water cycle",
        "Mermaid"
    ],
    [
        "Create a sequence diagram for a login flow",
        "Mermaid"
    ],
    [
        "Render a dependency graph for a software module",
        "Graphviz"
    ],
    [
        "Layout a directed graph of relationships",
        "Graphviz"
    ],
    [
        "Create a diagram showing the stages of mitosis",
        "SVG"
    ],
    [
        "Draw a geometry diagram of a right triangle",
        "SVG"
    ],
    [
        "Create a concept map of the carbon cycle",
        "SVG"
    ],
    [
        "Draw a circuit diagram showing series components",
        "SVG"
    ]
]

class GlobalToolkitBenchmark(unittest.TestCase):
    def test_128_topic_capability_selection(self):
        failures = []
        for index, (topic, expected_tool) in enumerate(TOPIC_CASES, 1):
            with self.subTest(topic_id=index, topic=topic):
                result = toolkit_context(topic)
                self.assertEqual(result["architecture"], "exactly_three_permitted_subject_engines_shared_capability_registry")
                self.assertEqual(result["selection_basis"], "requested_operation_and_capability_within_the_three_permitted_engines")
                selected = {item["name"] for item in result["selected_toolkits"]}
                self.assertIn(expected_tool, selected, f"topic {index}: {topic!r} expected {expected_tool}; got {sorted(selected)}")
        self.assertEqual(len(TOPIC_CASES), 128)

    def test_diagram_capabilities_are_global(self):
        result = toolkit_context("draw a concept map diagram")
        self.assertEqual(result["diagram_scope"], "global_all_topics")
        self.assertEqual(tuple(result["common_diagram_tools"]), COMMON_DIAGRAMS)

    def test_no_subject_engine_or_subject_tool_map(self):
        result = toolkit_context("solve a quadratic equation")
        self.assertNotIn("subject_engines", result)
        self.assertNotIn("subject_toolkits", result)
        self.assertEqual(result["architecture"], "exactly_three_permitted_subject_engines_shared_capability_registry")

    def test_unmatched_topic_still_uses_global_engine(self):
        result = toolkit_context("explain an unfamiliar interdisciplinary question")
        self.assertEqual(result["architecture"], "exactly_three_permitted_subject_engines_shared_capability_registry")
        self.assertEqual(result["selected_toolkits"], [])

    def test_catalogue_contains_no_subject_keyed_toolchain(self):
        from src.engines import tool_registry
        self.assertIsInstance(tool_registry.TOOLS, tuple)
        self.assertFalse(hasattr(tool_registry, "_SUBJECT_TOOLKITS"))
        self.assertFalse(hasattr(tool_registry, "_SUBJECT_ALIASES"))

    def test_sympy_real_symbolic_execution(self):
        try:
            import sympy as sp
        except ImportError:
            self.skipTest("SymPy is not installed in this environment")
        x = sp.symbols("x")
        self.assertEqual(sp.solve(sp.Eq(x**2 - 5*x + 6, 0), x), [2, 3])
        self.assertEqual(sp.diff(x**3, x), 3*x**2)

    def test_numpy_real_numeric_execution(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("NumPy is not installed in this environment")
        self.assertEqual(float(np.dot(np.array([1, 2, 3]), np.array([4, 5, 6]))), 32.0)
        self.assertAlmostEqual(float(np.mean(np.array([1, 2, 3, 4]))), 2.5)

if __name__ == "__main__":
    unittest.main(verbosity=2)
