# MindLoom engine and library integration status

## Target architecture and current repository status

The required target is exactly three explicit subject engines—Mathematics, Physics, and Chemistry—plus one shared Global Learning Engine for all other subjects and languages. Other domains must use flat, shared capabilities; they must not have their own subject-engine classes or independent subject pipelines. Diagram generation and language handling are shared capabilities.

**Consolidation is in progress.** The runtime capability registry imports deterministic operations from neutral `src/capabilities/` modules for Physics, Chemistry, Biology, Geography, ICT, Statistics, Economics, Electronics, Astronomy, language processing, and music analysis. The `GlobalCore` compatibility facade no longer constructs or caches per-subject engine objects: it dispatches through the shared allowlisted operation registry and shared reviewed-document RAG store. Subject names are contextual metadata only. Older domain-engine class files remain in the repository and must be removed or converted to compatibility wrappers after all callers are migrated. Only Mathematics, Physics, and Chemistry remain explicit lesson-generation adapters around the same injected AI core.

Required next engineering work:
1. **Done for runtime registry:** deterministic operation implementations have been copied into neutral `src/capabilities/` modules and the allowlisted runtime registry now imports those modules.
2. **Partially done:** the lesson API uses the shared AI core and the runtime calculation registry is flat, but legacy `GlobalCore`/domain engine registrations remain.
3. Remove legacy subject-engine classes and obsolete registrations only after every `GlobalCore` caller and test has been migrated.
4. Extend architecture tests to cover the entire repository, not just the runtime capability registry.
5. Run full CI and validate every migrated adapter with representative and invalid input/output cases before marking consolidation complete.

A package being installed, a registry entry existing, or a prompt rubric being present is not proof that a library executed. Report execution only after a real adapter returns a validated result.

## User-requested library catalogue

| Domain | Libraries / services | Integration status |
|---|---|---|
| Mathematics | SymPy, mathjs, Z3, NumPy, SciPy, Matplotlib, Plotly, JSXGraph, GeoGebra, Manim | SymPy and NumPy are base dependencies; remaining tools are optional or external. Existing deterministic symbolic solver uses SymPy. |
| Physics | Pint, Pymunk, Matter.js, PhET, VPython | Pint is now installed and used by the Physics Engine for allowlisted, dimension-checked unit conversion. Pymunk/Matter.js/PhET/VPython simulation adapters remain to be implemented. |
| Electronics | PySpice, Schemdraw | Electronics Engine added with a deterministic ideal-series-circuit capability. PySpice/Schemdraw adapters remain to be implemented. |
| Chemistry | RDKit, ChemPy, Cantera, 3Dmol.js, PubChem API | Existing chemistry engine has lazy RDKit support and SymPy-based balancing; other integrations remain optional/external. |
| Biology | Biopython, scikit-bio, Mol* and Three.js | Biopython is installed and used by the Biology Engine for coding-sequence translation; existing DNA composition analysis remains available. scikit-bio and molecular visualization adapters remain to be implemented. |
| Geography / Environment | GeoPandas, Cartopy, Open-Meteo API, Folium, Leaflet, OpenStreetMap | Existing geography engine has deterministic spherical calculations; GIS/weather/map adapters remain optional. |
| Astronomy | Astropy, Skyfield, Stellarium Web | Astronomy Engine added with unit conversion and optional Astropy support; ephemeris/planetarium integrations remain to be implemented. |
| English | spaCy, NLTK, LanguageTool, CMUdict, espeak-ng | English Engine added with lazy spaCy/NLTK text analysis. Grammar, pronunciation and TTS adapters remain to be implemented. |
| Bangla | BNLP, Bangla Academy resources, Tesseract Bengali OCR, EasyOCR, MMS-TTS, Whisper | Bangla Engine added with lazy BNLP tokenization and safe fallback. Academy resources are data/licensing, not a Python package; OCR, speech and TTS adapters remain to be implemented. |
| Multilingual | Lingua, Whisper, MMS-TTS and shared language-aware AI routing | Lingua is now installed and used for broad-coverage language identification (not a guarantee of every language or dialect). Speech/OCR quality remains unverified. |
| Economics | pandas, statsmodels, World Bank API, Plotly, Vega-Lite | Existing Economics Engine has deterministic equilibrium/elasticity; statsmodels OLS is now available through the Statistics Engine. Economics-specific econometrics and external data adapters remain to be implemented. |
| Statistics | scipy.stats, scikit-learn, Altair, Seaborn | SciPy `pearsonr` is installed and used for Pearson correlation and p-value; statsmodels OLS is installed and used for linear regression diagnostics. scikit-learn and visualization adapters remain to be implemented. |
| Computer / ICT | Pyodide, JupyterLite, sandbox, Python Tutor, Blockly | Existing ICT Engine has base conversion and Boolean logic; secure browser execution and visual tracing remain to be implemented. |
| Music | music21, pretty-midi, Tone.js | Music Engine added with optional music21 chord analysis. MIDI and browser audio adapters remain to be implemented. |
| Shared diagrams | Mermaid, Graphviz, SVG | Existing frontend renders validated SVG diagrams; Mermaid/Graphviz execution adapters are not yet complete. |

## Important deployment and installation notes

- The base Python requirements intentionally stay small. Large scientific packages are not all installed by default.
- PySpice requires a compatible ngspice system installation; Cartopy/GeoPandas may require native geospatial libraries; Whisper/EasyOCR/MMS-TTS may require large ML runtimes and model downloads.
- Tesseract Bengali requires the Tesseract executable plus Bengali language data. pytesseract alone is not OCR.
- spaCy requires a separately installed language model. NLTK may require separately downloaded corpora/tokenizer data.
- PubChem, World Bank, Open-Meteo, OpenStreetMap, PhET, GeoGebra, and Stellarium are external services/resources; they are not pip packages.
- Bangla Academy dictionaries and reference texts require lawful access and source attribution.
- Do not enable arbitrary student code execution in the API process. Pyodide/JupyterLite should run in an isolated browser worker; server-side execution requires a separately hardened sandbox with quotas and network restrictions.
- Add a package to a dependency file only when its adapter, configuration, resource requirements, and tests are ready. Availability detection is not execution.

## New engine smoke tests

tests/test_additional_engines.py covers registration and safe smoke tests for Bangla, English, Electronics, Astronomy, and Music. Optional music21 behavior is tested at capability-registration level so CI does not require a large optional dependency.
