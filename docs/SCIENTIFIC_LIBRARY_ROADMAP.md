# Scientific library roadmap

Last reviewed: 2026-12-19

## Selection rule

A library is selected only when it supplies a concrete, maintained domain capability that MindLoom needs. A package name in a requirements file is not proof of engine integration, scientific correctness, deployment compatibility or teaching quality. Prefer lazy imports and isolated workers for native, GPU, graphics, GIS, ML and solver stacks. Keep the base FastAPI/Render API lightweight.

## Added in this branch

| Library | Role | Status | Boundary |
|---|---|---|---|
| PyVista | VTK-backed 3D surface/volume visualization, mesh filters and analysis | Declared in `requirements-optional/visualization.txt`; adapter/render pipeline not yet implemented | Isolated visualization worker; headless EGL/VTK validation required |
| meshio | Read/write interchange for common simulation and finite-element mesh formats | Declared alongside PyVista; no engine adapter yet | Validate formats, file sizes, mesh counts and untrusted file parsing |

PyVista is a good fit because it presents VTK datasets and filters through a NumPy-friendly API. meshio complements it by handling mesh interchange. Avoid installing PyVista's full optional extra set by default; add only the extras needed by a real workflow. The official PyVista installation guidance describes VTK and NumPy as core dependencies, meshio as optional mesh-format support, and EGL-based headless rendering with VTK 9.5+ when the EGL runtime is present.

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
