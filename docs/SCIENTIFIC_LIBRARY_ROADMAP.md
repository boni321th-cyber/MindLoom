# Scientific library roadmap

Last reviewed: 2026-12-19

## Selection rule

A library is selected only when it supplies a concrete, maintained domain capability that MindLoom needs. A package name in a requirements file is not proof of engine integration, scientific correctness, deployment compatibility or teaching quality. Prefer lazy imports and isolated workers for native, GPU, graphics, GIS, ML and solver stacks. Keep the base FastAPI/Render API lightweight.

## Added in this branch

The aggregate `requirements-optional/visualization.txt` includes both the light and heavy profiles. Install `visualization-light.txt` alone for plotting/mesh interchange without VTK; install `visualization-heavy.txt` only in a worker that needs PyVista. The data-analytics profile now includes optional Dask Array and Zarr for chunked/out-of-core scientific data.

| Library | Role | Status | Boundary |
|---|---|---|---|
| PyVista | VTK-backed 3D surface/volume visualization, mesh filters and analysis | Declared in `requirements-optional/visualization-heavy.txt`; adapter/render pipeline not yet implemented | Isolated heavyweight visualization worker; headless EGL/VTK validation required |
| meshio | Read/write interchange for common simulation and finite-element mesh formats | Declared in `requirements-optional/visualization-light.txt`; no engine adapter yet | Validate formats, file sizes, mesh counts and untrusted file parsing |

PyVista is a good fit because it presents VTK datasets and filters through a NumPy-friendly API. meshio complements it by handling mesh interchange. Avoid installing PyVista's full optional extra set by default; add only the extras needed by a real workflow. The official PyVista installation guidance describes VTK and NumPy as core dependencies, meshio as optional mesh-format support, and EGL-based headless rendering with VTK 9.5+ when the EGL runtime is present.

## Lightweight versus heavyweight library tiers

These tiers describe typical installation/runtime footprint, not educational value. Exact cost depends on platform, optional extras, model files and the chosen worker image.

### Lightweight / moderate (preferred for common worker profiles)

| Library | Domain | Why it is useful | Current treatment |
|---|---|---|---|
| NumPy, SymPy, Pint | Mathematics / physical science | Arrays, exact symbolic algebra and units | Existing optional science-core worker |
| GeographicLib | Geography | Accurate ellipsoidal geodesics | Already wired to Geography |
| Periodictable, ChemPy | Chemistry | Element/formula data and chemical calculations | Existing optional chemistry worker |
| Biopython | Biology | Sequence and bioinformatics primitives | Already wired to Biology |
| NetworkX | Mathematics / CS / social science | Graph algorithms and network structure | Existing data-analytics worker |
| RapidFuzz | Language | Fast approximate string matching | Existing NLP worker |
| meshio | Engineering / visualization | Mesh format interchange without a full rendering stack | Visualization-light worker |
| trimesh | Engineering / geometry | Mesh I/O, geometric properties, slicing and transforms; NumPy is its only hard dependency | Visualization-light worker |
| Schemdraw | Electronics | Programmatic circuit diagrams | Existing visualization-light worker |
| xarray | Earth / climate / astronomy | Labelled N-dimensional scientific datasets | Existing geospatial worker |

### Medium / data-scale libraries

| Library | Domain | Why it is useful | Current treatment |
|---|---|---|---|
| Dask Array | Cross-science / data | Chunked, parallel and out-of-core array processing | Added to optional data-analytics worker |
| Zarr | Cross-science / data | Chunked, compressed N-dimensional array storage | Added to optional data-analytics worker |
| scikit-image | Biology / geography / materials | Image filtering, segmentation and morphology | Existing optional computer-vision worker |
| SciPy / pandas / statsmodels | Mathematics / statistics | Numerical algorithms, tabular analysis and statistical models | Existing optional workers |

### Heavyweight / isolated workers

| Library | Domain | Main cost or deployment constraint | Recommendation |
|---|---|---|---|
| PyVista + VTK | 3D science / engineering | Large native VTK + graphics runtime; EGL/OpenGL for headless rendering | Added to visualization-heavy worker only |
| Open3D | 3D / robotics | Native optimized geometry stack; GPU/CPU wheel selection | Evaluate only for point-cloud and reconstruction needs |
| FEniCSx + PETSc/MPI | PDE / engineering | Native solver, MPI and scientific build stack | Dedicated solver image |
| Gmsh | Engineering | Native mesh-generation runtime | Dedicated mesh-generation worker |
| Cantera / RDKit | Chemistry | Native components and mechanism/chemistry runtime | Isolated chemistry worker |
| GeoPandas / Rasterio / Cartopy | Geography | GIS native libraries, projections and raster data | Isolated geospatial worker |
| OpenCV / EasyOCR / PyTorch | Vision / OCR | Native image stack and potentially large ML runtime | Dedicated CV/OCR worker |
| Manim | Mathematics / physics animation | FFmpeg, Cairo and render dependencies | Dedicated animation worker |
| PySpice / ngspice | Electronics | Requires compatible native ngspice library | Dedicated electronics worker |
| PyBullet | Physics / robotics | Native simulation runtime | Dedicated simulation worker |

**Install policy:** lightweight does not mean mandatory. Keep every domain group optional and lazy-loaded. The base API should not install any of these worker profiles. Heavy packages must not be pulled into a single monolithic Render API image.


## On-demand activation and cross-environment execution policy

MindLoom should behave as a capability-driven system, not a package-loading
system. A lesson request first selects a subject and a validated capability.
Only that capability's adapter should import and execute the libraries it
actually needs. A conceptual explanation should not initialize SciPy, RDKit,
PyVista, GIS stacks, model weights or audio models merely because the subject
could use them in another kind of lesson.

Apply these rules consistently across local Windows development, Linux/Render,
Vercel functions and isolated workers:

1. **Base path:** keep API startup and ordinary lesson generation independent
   of optional scientific/native packages. Do not import optional packages at
   module import time.
2. **Capability path:** use the already selected engine capability to decide
   which adapter runs. Adapter imports happen inside the operation, with a
   clear unavailable-dependency response rather than a silent generic result.
3. **Preflight path:** `/api/health/libraries` is inventory-only. It may report
   package discoverability but must not import packages, download models,
   allocate GPU/VTK contexts or run expensive self-tests.
4. **Worker path:** route native, GPU, large-memory, OCR/model, GIS, mesh and
   long-running solver work to a separately provisioned worker. The API sends
   a bounded, versioned request and receives a bounded result/artifact.
5. **Fallback path:** fall back only to an equivalent supported method with
   disclosed scope (for example, a pure-Python or NumPy implementation where
   appropriate). Never present a conceptual AI explanation as if a failed
   scientific calculation had executed successfully.
6. **Portability path:** define capability contracts independently of the
   operating system; select worker images by architecture and dependency
   profile. Test the exact Python version, OS libraries, memory/time limits and
   rendering backend in each target deployment before enabling a capability.
7. **Resource path:** enforce input-size, array-dimension, iteration, wall-time,
   memory, output-size and concurrency limits at the worker boundary. Use
   bounded queues and reject overload cleanly instead of exhausting the API.
8. **Cost path:** prefer CPU and browser-native SVG/Canvas/WebGL for common
   lessons. Start heavyweight workers only for a request that needs them; keep
   them independently scalable and allow them to remain stopped when unused.

The current branch already has lazy subject-engine construction and optional
dependency manifests/readiness inventory. This policy describes the required
runtime behavior; it does not claim that every roadmap candidate has an
implemented worker or adapter. Promote each package only after a real
capability uses it and its target deployment has passed runtime validation.

## High-value candidates to evaluate

| Area | Candidate | Potential MindLoom capability | Decision / caveat |
|---|---|---|---|
| 3D geometry | Open3D | Point-cloud processing, registration, reconstruction and 3D geometry | Strong candidate for robotics, spatial computing and 3D scans; native/large dependency, separate worker |
| 3D mesh processing | trimesh | Mesh validation, transforms, ray queries, mass properties and file I/O | Useful complement for geometry operations; overlaps with PyVista for some tasks, so assign clear responsibilities |
| Scientific visualization | vedo | Higher-level VTK visualization, volume and mesh workflows, animation | Alternative authoring layer over VTK; evaluate against PyVista rather than installing both by default |
| Mesh generation | Gmsh / pygmsh | Generate finite-element meshes from geometry | Candidate for engineering and PDE workflows; solver and mesh-generation jobs need resource limits |
| Finite-element analysis | FEniCSx (DOLFINx) | PDE and continuum mechanics teaching/solving | Powerful but native MPI/PETSc stack; dedicated worker/container, not API dependency |
| N-dimensional data | xarray + Dask | Labelled scientific arrays, lazy/chunked computation and large datasets | Useful for climate, ocean, astronomy and simulation data; enforce chunk and task budgets |
| Image/volume analysis | scikit-image | Segmentation, morphology, transforms and image measurements | Strong fit for biology, microscopy, materials and earth-science image lessons |
| Microscopy visualization | napari | Interactive multi-dimensional image and label-layer exploration | Primarily interactive desktop/viewer ecosystem; browser delivery needs a separate design |
| Neuro/brain science | MNE-Python | EEG/MEG processing and source-space visualization | Domain-specific optional worker; PyVista integration exists in its ecosystem |
| Geoscience modelling | GemPy | 3D geological structural modelling | Valuable for advanced geology; specialized dependency and domain workflow |
| Browser 3D | vtk.js / Three.js | Render server-produced geometry and interactive scientific scenes in students' browsers | Frontend packages, not Python requirements; establish a versioned scene schema |
| Remote visualization | trame | Serve interactive VTK/PyVista visualizations to web clients | Candidate bridge for interactive server-side rendering; assess session isolation, bandwidth and deployment cost |

## Subject-by-subject library opportunities

This map broadens evaluation beyond the science subjects. “Candidate” means useful to investigate, not automatically approved for installation or already wired to an engine.

| Subject engine | Lightweight / moderate candidates | Heavyweight candidates | Teaching value |
|---|---|---|---|
| Mathematics | SymPy, NumPy, SciPy, Pint, Z3 | JAX, SageMath | Exact algebra, numerical methods, constraints, units, automatic differentiation and advanced symbolic work |
| Physics | Pint, SciPy, Pymunk | PyBullet, FEniCSx, OpenFOAM worker | Mechanics, dimensional analysis, rigid-body dynamics, PDEs and fluid simulation |
| Chemistry | ChemPy, Periodictable | RDKit, Cantera, Open Babel | Stoichiometry, molecular structure, thermochemistry, kinetics and equilibrium |
| Biology | Biopython, scikit-bio | Biotite, MNE-Python, napari | Sequence analysis, phylogeny, molecular/structural data and microscopy |
| Geography / Earth science | GeographicLib, Shapely, xarray | GeoPandas, Rasterio, Cartopy, GemPy | Geodesy, spatial topology, raster analysis, climate and 3D geology |
| Astronomy | Skyfield | Astropy with astronomy data stacks | Coordinate systems, ephemerides, units, FITS data and observational analysis |
| Statistics | NumPy, SciPy, statsmodels, Pingouin | PyMC, ArviZ for Bayesian workflows | Distributions, inference, regression, uncertainty and Bayesian reasoning |
| Economics / Finance | statsmodels, pandas, NetworkX | QuantLib, CVXPY, linearmodels | Econometrics, optimization, time series, portfolio/derivative mathematics (not investment recommendations) |
| Computer science / ICT | NetworkX, SymPy, Tree-sitter | Jupyter kernels in isolated sandboxes, GPU model workers | Algorithms, graph theory, parsing, logic and safe executable demonstrations |
| Electronics / Engineering | Schemdraw, Pint, meshio, trimesh | PySpice + ngspice, Gmsh, FEniCSx, PyBullet | Circuit diagrams, dimensional checks, mesh workflows, simulation and finite-element methods |
| English / Bangla | RapidFuzz, NLTK | spaCy, Stanza, transformer-based language models | Tokenization, language patterns, learner feedback and multilingual NLP; Bangla models need separate evaluation |
| History / Law | dateparser, RapidFuzz, pypdf | OCR and document-layout models | Chronology, document extraction, source comparison and citation workflows; models must not invent legal advice |
| Psychology / Sociology / Political science | NetworkX, statsmodels, Pingouin | PyMC, MNE-Python | Social networks, survey statistics, experimental design and uncertainty |
| Music | pretty_midi, music21 | librosa, Essentia | MIDI, music theory, rhythm, audio features and signal analysis |
| Arts / Design | Pillow, svgwrite, Schemdraw | OpenCV, Blender rendering worker | Image composition, vector graphics, colour/accessibility and 3D design |
| Health / Sports science | Pint, SciPy, Biopython | MNE-Python, PyBullet, biorbd | Biomechanics, signals, movement modelling and physiological datasets; avoid diagnosis/treatment claims |

### Selection notes

- **Do not duplicate libraries** already present in another optional group. Share a single worker environment when dependencies and trust boundaries match.
- **Tree-sitter** is a promising lightweight parser for code structure and syntax-tree teaching; it does not execute code.
- **JAX** is valuable for differentiable scientific computation but should be evaluated separately from the base numerical stack because accelerator/runtime configuration matters.
- **PyMC + ArviZ** can support Bayesian teaching when priors, convergence diagnostics and uncertainty are taught explicitly; they are not required for ordinary statistics.
- **OpenFOAM** is a separate solver service/container, not a Python package to install in the API.
- **Stanza/spaCy/transformer models** need Bangla-specific corpus, model licence, latency and quality review before student-facing use.
- **QuantLib/CVXPY** require explicit model assumptions and careful output explanation; no generated result should be framed as personalized financial or legal advice.
- Every candidate must pass licence, security, Python-version, worker-image and actual subject-use review before being promoted from roadmap to dependency manifest.

## Integration sequence

1. **Runtime feasibility:** install PyVista/meshio in a clean optional worker image; record Python, VTK, NumPy, EGL/OpenGL versions and import/render outcomes. Do not infer Render support from local Windows success.
2. **Safe data contract:** accept only documented geometry arrays or supported file formats; cap bytes, points, cells, dimensions, scalar arrays, output pixels, wall time and memory. Reject malformed/non-finite coordinates and unsupported cell types.
3. **Visualization adapter:** add a capability only after a real request schema and browser output contract are designed. Keep the engine independent of PyVista imports until execution.
4. **Browser transport:** return a compact, versioned scene/artifact representation; use vtk.js or Three.js for client rendering. Keep large binary assets separate from lesson narration and bound their lifetime.
5. **Scientific review:** verify geometry/field calculations against independent reference values or a second implementation where practical. Rendering similarity alone does not validate scientific correctness.
6. **Expand by evidence:** evaluate Open3D, trimesh, Gmsh/FEniCSx, xarray/Dask and scikit-image against actual subject-engine gaps. Do not add every candidate to a single requirements file.

## Deployment and security notes

- PyVista depends on VTK and NumPy; headless Linux rendering needs a compatible graphics runtime. Current PyVista guidance states that VTK 9.5+ can use EGL for off-screen rendering when `libegl1` is available. Verify this in the exact Render image and architecture before production rollout.
- Never expose arbitrary Python, VTK filters, file paths or plugin imports to learner-controlled input.
- Parse uploaded mesh/image files in an isolated worker with CPU, memory, wall-clock and file-size limits.
- Do not assume a server-generated PyVista plot is automatically interactive in a browser.
- Native packages, MPI solvers and GPU stacks must remain out of base API startup.
