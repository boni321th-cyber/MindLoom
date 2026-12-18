# MindLoom Learning Library Catalogue

This catalogue is the implementation plan and deployment boundary for libraries
that can improve how students learn across all 25 subject engines. It separates
Python packages, browser-side JavaScript tools, external data services, and
system executables. A name in this document is not proof that a package is
installed, licensed for every use, connected to an engine, or production-tested.

## Learning principles

Libraries are selected to support measurable learning outcomes, not to create
a large dependency list. MindLoom should use them to enable:

1. **Clear explanations:** accurate symbolic work, worked steps, diagrams,
   simulations, and visible assumptions.
2. **Active learning:** retrieval practice, question generation from a learner's
   own approved material, spaced review, and immediate explanatory feedback.
3. **Adaptive pacing:** use observed learner attempts and confidence carefully;
   never infer ability from one answer or silently label a learner.
4. **Multimodal access:** readable documents, accessible diagrams, captions,
   speech input/output, and Bengali/English support.
5. **Evidence and transparency:** every retrieved source retains its provenance;
   unreviewed content is never promoted to approved knowledge automatically.
6. **Safe experimentation:** execute student code and simulations in isolated,
   resource-limited environments, never inside the public API process.

## Current integration status (repository audit)

| Area | Current code evidence | Status |
|---|---|---|
| API runtime | FastAPI, Pydantic, Groq client, python-dotenv, Uvicorn | Base dependencies in `requirements.txt` |
| Subject routing | 25 lazy-loaded subject engines; shared Global AI for general/science | Registered and routed |
| Evidence retrieval | SQLite FTS5 with lexical fallback; source provenance and human review gate | Implemented; no semantic embedding retrieval yet |
| Mathematics | `SymbolicMathExecutor` uses SymPy for bounded polynomial solving | Adapter present; optional package |
| Physics | Selected kinematics/projectile/work-energy routines plus Pint-backed `unit_conversion` | Pint adapter is wired and CI-tested; Pymunk remains an unintegrated simulation candidate |
| Statistics | SciPy one-sample t-test with confidence interval, degrees of freedom and effect-size context | Adapter present; exercised in CI via optional science group |
| Chemistry | RDKit molecule descriptors, ChemPy reaction balancing with SymPy fallback, Cantera equilibrium, `periodictable` element validation | Lazy adapters present; periodic-table validation CI-tested; RDKit/Cantera need native worker checks |
| Biology | Biopython sequence validation, GC fraction, complement, reverse complement and transcription; bounded standard-library fallback | Lazy adapter present; Biopython is optional and exercised in CI on this branch |
| Documents | `RAGKnowledgeBase` extracts PDF via pypdf and DOCX via python-docx; TXT/Markdown use standard library | Lazy adapters present; optional packages |
| Voice | Edge TTS provider in `src/engines/voice_engine.py` | Provider code present; package/model availability must be checked per worker |
| 11 additional domains | 31 bounded deterministic capabilities registered from `cross_discipline_capabilities.py` across History, Business, Accounting, Psychology, Sociology, Political Science, Philosophy, Law, Engineering, Health & Sports Science and Arts & Design | Implemented calculators with explicit assumptions and limitations; narrow capabilities, not complete expert systems |
| Browser visual tools | Next.js/React teaching workspace | No full interactive scientific visualization suite wired yet |
| Semantic retrieval | Sentence embeddings/vector database/reranker | Not integrated |
| OCR | No end-to-end OCR adapter is claimed by this catalogue | Candidate integration |
| Adaptive learning | Supabase sessions, assessment, mastery and recommendations | Workflow exists; learning-science validation remains necessary |

Do not describe candidate libraries as integrated capabilities. Every adapter
must have a named capability, input validation, output schema, error behavior,
security review, tests, and runtime/quality measurements.


Package discovery from `library_readiness.py` is inventory only. It does not prove
that an adapter exists. The Biology sequence adapter is the first new library
wiring in this audit branch; other candidates remain explicitly unintegrated
until a named engine capability and real-library tests exist.

## Optional Python dependency groups

The root `requirements.txt` intentionally remains small for Render's API
service. The following files are optional, separate install groups. They are
not included automatically by `render.yaml` and should be installed only in
the service/worker that needs them.

| Manifest | Main packages | Intended work |
|---|---|---|
| `requirements-optional/science-core.txt` | SymPy, NumPy, SciPy, Pint, Pymunk, Z3 Solver | Symbolic mathematics, numerical methods, units, mechanics |
| `requirements-optional/chemistry.txt` | ChemPy, Cantera, RDKit | Reaction balancing, thermochemistry, molecular descriptors |
| `requirements-optional/biology.txt` | Biopython, scikit-bio, Biotite | Sequence and biological data analysis |
| `requirements-optional/data-analytics.txt` | pandas, statsmodels, scikit-learn, NetworkX, Pingouin | Data analysis, statistical models, carefully evaluated adaptive analytics, knowledge graphs |
| `requirements-optional/language-nlp.txt` | spaCy, NLTK, RapidFuzz, LanguageTool | Language analysis, tokenization, fuzzy matching, grammar feedback |
| `requirements-optional/documents-ocr.txt` | pypdf, python-docx, python-pptx, openpyxl, Pillow, pytesseract | PDF/office documents, images and OCR adapter |
| `requirements-optional/visualization.txt` | Matplotlib, Plotly, Altair, Seaborn, Schemdraw | Charts, plots, circuit/technical diagrams |
| `requirements-optional/audio-worker.txt` | edge-tts, faster-whisper, soundfile, librosa | Speech synthesis, speech recognition, audio analysis |
| `requirements-optional/astronomy.txt` | Astropy, Skyfield | Astronomical units, coordinate/time and ephemeris calculations |
| `requirements-optional/music.txt` | music21, pretty_midi | Music theory, score and MIDI analysis |
| `requirements-optional/embedding-worker.txt` | sentence-transformers, qdrant-client, rank-bm25 | Semantic retrieval, vector storage and lexical ranking |
| `requirements-optional/engineering.txt` | PySpice, PyBullet | Circuit and physics/engineering simulation |
| `requirements-optional/geospatial.txt` | GeoPandas, Shapely, Rasterio, Cartopy, xarray | GIS, raster and Earth-science analysis |
| `requirements-optional/computer-vision.txt` | OpenCV, scikit-image, EasyOCR | Image processing and OCR worker |
| `requirements-optional/accessible-content.txt` | markdown-it-py, Bleach, Beautiful Soup | Structured lesson rendering and safe HTML processing |
| `requirements-optional/learning-science.txt` | pyBKT, River | Knowledge tracing and incremental learning analytics from real learner events |
| `requirements-optional/multimodal-models.txt` | Transformers, Datasets, Evaluate, Accelerate, timm, Safetensors, Hugging Face Hub | Isolated language/vision/audio model experimentation and evaluation |
| `requirements-optional/animation-rendering.txt` | Manim, CairoSVG, svgwrite | Programmatic mathematical/scientific animation and vector diagrams |
| `requirements-optional/notebook-sandbox.txt` | JupyterLab, ipykernel, nbformat, jupyter-client | Ephemeral interactive coding notebooks in an isolated sandbox |
| `requirements-optional/readability-accessibility.txt` | textstat, regex, python-bidi, Unidecode | Reading complexity heuristics and multilingual text rendering support |

Install an optional group from the repository root, for example:

```powershell
python -m pip install -r requirements-optional/science-core.txt
```

For the lightweight Render web service, install only `requirements.txt`.
Do not install all optional groups into one free-tier instance. Native packages
(RDKit, Cantera, PySpice, PyBullet, audio/ML stacks) require separate OS,
wheel, memory, CPU/GPU and licensing checks. PySpice also needs a compatible
ngspice system library; pytesseract needs the Tesseract executable and language
data; faster-whisper needs a selected model and model-file licensing review.

These manifests provide reproducible dependency group boundaries, not a claim
that all packages have been installed or passed CI. Before production use,
resolve and commit a tested lock file per deployment image.

## Subject-to-library integration roadmap

### Mathematics
- Python: SymPy, NumPy, SciPy, Z3 Solver.
- Browser: math.js, JSXGraph, GeoGebra, Plotly.js.
- Visual explanation: Matplotlib, Manim.
- Student value: step-by-step symbolic derivations, numerical checking,
  interactive graph exploration, constraint solving, and visual proofs.
- Guardrail: symbolic output must be checked by substitution/independent numeric
  tests; plots must disclose domains, scales and assumptions.

### Physics
- Python: Pint, SciPy, Pymunk, PyBullet.
- Browser: Matter.js, VPython, PhET simulations.
- Student value: dimensional analysis, mechanics simulation and interactive
  experiments.
- Guardrail: simulations must state idealizations, units, boundary conditions
  and numerical limits; distinguish simulation from real measurements.

### Electronics
- Python: PySpice, Schemdraw, Pint.
- System dependency: ngspice for circuit simulation.
- Browser: circuit editors and SVG-based schematic rendering.
- Student value: readable circuit diagrams, DC/AC simulation and component
  behavior.
- Guardrail: simulation is not a substitute for electrical safety review.

### Chemistry
- Python: RDKit, ChemPy, Cantera, SymPy.
- Browser: 3Dmol.js, PubChem PUG REST.
- Student value: molecular structures, reaction stoichiometry, molecular
  descriptors, equilibrium and thermochemistry.
- Guardrail: validate structures/mechanisms and report temperature, pressure,
  phase and model assumptions. External database content must retain citations.

### Biology
- Python: Biopython, scikit-bio, Biotite.
- Browser: Mol*, Three.js.
- Student value: sequence analysis, molecular visualization and reproducible
  biological data workflows.
- Guardrail: no clinical diagnosis or unsupported interpretation of genetic
  results.

### Geography and Environmental Science
- Python: GeoPandas, Shapely, Rasterio, Cartopy, xarray.
- Browser: Leaflet, Folium, OpenStreetMap.
- External data: Open-Meteo and properly licensed geospatial datasets.
- Student value: map reading, spatial analysis, climate and environmental data.
- Guardrail: respect API terms, attribution, coordinate reference systems,
  resolution and uncertainty.

### Astronomy
- Python: Astropy, Skyfield.
- Browser: Stellarium Web, Three.js.
- Student value: coordinate systems, observation planning, ephemerides and
  celestial visualization.
- Guardrail: state epoch, coordinate frame, time scale and approximation.

### English and other languages
- Python: spaCy, NLTK, LanguageTool, RapidFuzz, CMUdict.
- Speech: Whisper/faster-whisper for recognition; approved TTS voices for
  pronunciation practice.
- Student value: grammar feedback, reading comprehension support, vocabulary
  practice, pronunciation and writing revision.
- Guardrail: grammar tools are suggestions, not absolute judgements; support
  dialect and learner intent.

### Bangla
- Candidates: BNLP toolkit, Bengali Tesseract language data, EasyOCR,
  multilingual Whisper models, MMS-TTS where a suitable model and licence exist.
- Student value: Bengali OCR, speech input/output, spelling and reading support.
- Guardrail: benchmark Bangla spelling, যুক্তাক্ষর, dialect, code-switching,
  pronunciation and Unicode normalization before enabling a model. Do not
  claim Bangla voice support until a real voice model is tested.

### Economics, Business and Accounting
- Python: pandas, SciPy, statsmodels, scikit-learn, openpyxl.
- Data: World Bank API and other authoritative, licensed public datasets.
- Browser: Plotly, Vega-Lite.
- Student value: time-series analysis, regression, economic indicators,
  financial statements, ratios and scenario modelling.
- Guardrail: separate historical data from forecasts; state units, currency,
  dates and model assumptions. No personalized investment advice.

### Statistics and Social Sciences
- Python: SciPy.stats, statsmodels, pandas, scikit-learn, NetworkX, Pingouin.
- Student value: distributions, inference, regression, survey analysis,
  correlation and social-network analysis.
- Guardrail: explain sampling, missing data, effect size, uncertainty,
  correlation-versus-causation and limitations; do not infer sensitive traits.

### Computer Science and ICT
- Browser: Pyodide, JupyterLite, Blockly, Monaco Editor, Python Tutor.
- Python: AST-based static analysis and isolated worker-based execution.
- Student value: executable experiments, visual algorithms, debugging and
  notebook-style exploration.
- Guardrail: never execute untrusted student code in the FastAPI process.
  Use a sandbox with no secrets, network disabled by default, strict CPU/memory/
  time limits, filesystem isolation and per-run cleanup. Pyodide is useful for
  browser-side exercises but is not a replacement for a server security model.

### Psychology, Health and Sports Science
- Python: pandas, SciPy, statsmodels, Pingouin, scikit-learn for research data.
- Browser: accessible interactive charts and anatomy/biomechanics visualizers.
- Student value: understand research methods, cognition, physiology and
  performance data.
- Guardrail: educational content only; no diagnosis, treatment recommendation,
  or inference of a learner's mental/medical condition.

### History, Politics, Law, Philosophy and Sociology
- Python: spaCy, NLTK, pandas, NetworkX, date/time and document-processing tools.
- External sources: archival catalogues, official legislation, court/public
  records and academic repositories, with jurisdiction/date/version metadata.
- Student value: source comparison, chronology, argument mapping, primary/
  secondary-source distinction and evidence evaluation.
- Guardrail: legal content must be jurisdiction- and date-specific and clearly
  educational, not legal advice. Political and historical claims need balanced
  sources and visible uncertainty.

### Arts, Design and Music
- Python: Pillow, OpenCV, librosa, music21, pretty_midi.
- Browser: Three.js, Tone.js, Web Audio API.
- Student value: visual composition, media analysis, audio waveforms, notation,
  rhythm and interactive creative experiments.
- Guardrail: respect copyright; do not generate or reproduce copyrighted music
  or artworks in a way that substitutes for the original.

## Global learning tools (shared by all subjects)

- **Semantic retrieval:** sentence-transformers + Qdrant or Supabase pgvector,
  combined with lexical/BM25 retrieval. Keep source review and provenance gates.
- **Reranking:** rank-bm25 or a separately evaluated cross-encoder; measure
  retrieval recall and citation precision before replacing lexical search.
- **Concept maps:** NetworkX for graph structure; browser SVG/Canvas/Three.js
  for interactive rendering. A diagram is a shared tool, not another subject.
- **Document understanding:** pypdf, python-docx, python-pptx, openpyxl,
  Pillow and OCR workers for scans.
- **Speech:** separate ASR and TTS providers, timestamped transcripts, captions,
  pronunciation feedback and selectable speed.
- **Accessibility:** semantic HTML, keyboard navigation, captions, screen-reader
  labels, color contrast checks and accessible math descriptions.
- **Assessment:** generate questions only from the student's lesson or approved
  source material; keep answer keys server-side and explain why an answer is
  correct or incorrect.
- **Learning analytics:** mastery estimates should be based on repeated,
  relevant observations and validated rules; learners must be able to see and
  correct their learning record.

## Deployment boundaries for Render

1. Keep `requirements.txt` small: FastAPI, Pydantic, Groq, python-dotenv and
   Uvicorn are the API runtime.
2. Keep subject engines lazy-loaded. Optional packages are imported only inside
   the capability that needs them.
3. Use separate Render background workers for audio, OCR, embeddings, native
   scientific computation and code execution once the job queue is implemented.
4. Use managed persistent storage (for example, Supabase/Postgres with pgvector
   or a managed vector service) for production knowledge. A local SQLite file on
   an ephemeral Render filesystem is not durable across restarts/redeploys and
   is not a multi-instance database.
5. Store API keys in Render environment variables. Never expose service-role,
   model-provider or external API secrets to browser code.
6. Monitor p95 latency, memory, CPU, worker queue age, failure rate, cost per
   lesson and model download size before selecting instance plans.

## Acceptance gates before an adapter is called integrated

- Package/version and Python/OS compatibility checked in its target image.
- Licence and data/model provenance reviewed for the exact package, model and
  voice used.
- Capability has a bounded input schema and validated output schema.
- Positive, negative, boundary, timeout and dependency-missing tests exist.
- Results are reproducible or carry version/model metadata and assumptions.
- Subject-matter review checks educational correctness.
- Security review covers file parsing, network access, student code and secrets.
- CI tests the adapter in the same optional dependency group/image.
- README and this catalogue are updated with exact integration evidence.

The goal is not to install every library. It is to give each student a clear,
accurate, accessible explanation with the right visual, computational and
practice tool for the question—without turning optional packages into fragile
dependencies of the main API.


## Advanced learning and multimodal tooling (2026-12-16)

Five additional isolated dependency groups have been added:

- **Learning science:** pyBKT provides Bayesian Knowledge Tracing models for
  estimating latent skill mastery from ordered student response histories;
  River supports incremental/online machine learning. These tools require
  consented, correctly attributed learner events and must be evaluated for
  calibration, fairness, cold-start behavior and drift. They must not convert
  sparse activity into fixed labels about a student.
- **Multimodal models:** Hugging Face Transformers, Datasets, Evaluate,
  Accelerate, timm, Safetensors and Hub client support controlled model
  exploration, evaluation and multimodal pipelines. PyTorch is intentionally
  not pinned here: install a compatible CPU/GPU build separately in the
  isolated model worker, never the Render API by default. Review model cards,
  dataset terms, weight provenance and licenses before use.
- **Animation rendering:** Manim, CairoSVG and svgwrite support authored
  mathematical/scientific animations and vector assets. Manim needs a
  compatible system image and FFmpeg; use a resource-limited render worker.
- **Notebook sandbox:** JupyterLab, ipykernel, nbformat and jupyter-client
  support interactive programming lessons. A notebook kernel executes
  arbitrary code: isolate each session, disable access to secrets/metadata
  endpoints, enforce CPU/memory/time/disk/network limits, and destroy
  ephemeral workspaces after use.
- **Readability/accessibility:** textstat, regex, python-bidi and Unidecode
  help with readability estimates, Unicode-aware text handling and bidirectional
  display. Readability scores are heuristics and must not be used as a diagnosis
  or a measure of intelligence.

The API now exposes `GET /api/health/libraries` and accepts an optional
canonical `subject` query parameter, for example
`/api/health/libraries?subject=chemistry`. This reports module discoverability
only; it does not import packages or claim adapter integration. The existing
`/api/health` summary remains available.

No third-party learning data, pretrained model weights, curriculum topics or
dummy student histories are bundled.

## Expanded all-subject topic benchmark (2026-12-16)

The ephemeral topic fixture now contains 190 distinct prompts across all 25
registered subject engines: ten each for the ten original subject contexts and
six each for the other fifteen contexts. This raises the live lesson-generation
benchmark from 145 to 190 prompts. Every subject has at least six prompts and
the coverage test checks unique prompts, exact engine-set parity and minimum
coverage. Prompts are transient evaluation inputs, not stored curriculum,
knowledge-base content or student records.

Important scope: this benchmark calls the shared `AIEngine.generate_lesson`
for each subject label. It measures lesson-generation availability and
mechanical lesson structure, not execution or sector-wide correctness of each
dedicated engine. Deterministic engine execution remains separately covered by
`tests/test_subject_engine_capability_matrix.py`; 11 source-only engines
remain explicitly build-required for unimplemented capabilities. Human expert
review and student learning-gain measurement are still outstanding.
